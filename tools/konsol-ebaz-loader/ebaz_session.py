"""One owner of the UART; terminal reads and Kermit never overlap."""
from pathlib import Path
from queue import Queue, Empty
from threading import Thread, Event
import binascii
import re
import time

from ebaz_loader import Board, BAUD, MAX_FILE, ADDRESS, LoaderError, inspect_bit


def open_serial(name):
    import serial
    port = serial.Serial(port=None, baudrate=BAUD, timeout=0.1, write_timeout=5,
                         xonxoff=False, rtscts=False, dsrdtr=False)
    port.dtr = False
    port.rts = False
    port.port = name
    port.open()
    return port


def read_image(path):
    p = Path(path)
    if not 0 < p.stat().st_size <= MAX_FILE:
        raise LoaderError("Размер файла должен быть от 1 байта до 3 МиБ")
    data = p.read_bytes()
    if not 0 < len(data) <= MAX_FILE:
        raise LoaderError("Размер файла изменился")
    return data


class AutoBootDetector:
    """Recognize the exact EBAZ prompt across fragmented idle UART reads."""
    PATTERN = re.compile(rb"(?:^|[\r\n])(?:U-Boot [0-9]|Hit 'd' to stop autoboot)")
    STOP = (b"zynq-uboot>", b"Starting kernel", b"Booting Linux")
    def __init__(self):
        self.tail = b""
        self.armed = True

    def feed(self, chunk):
        previous = len(self.tail)
        data = self.tail + chunk
        send = False
        for match in self.PATTERN.finditer(data):
            if match.end() <= previous:
                continue
            marker = match.group().lstrip(b"\r\n")
            if marker.startswith(b"U-Boot "):
                self.armed = True
                send = False
            elif self.armed:
                self.armed = False
                # If the prompt/next stage is already in this same UART read,
                # it is too late (or the operator has already interrupted).
                send = not any(x in data[match.end():] for x in self.STOP)
        self.tail = data[-128:]
        return send

    def manual_break(self):
        self.armed = False
        self.tail = b""


class PromptDetector:
    """Track only recognized prompts and boot transitions, across reads."""
    PATTERN = re.compile(
        rb"(?:^|[\r\n])(?:(zynq-uboot>)[ \t]*(?=[\r\n]|$)"
        rb"|(root@zedboard-zynq7:[^\r\n]*?#[ \t]*)(?=[\r\n]|$)"
        rb"|(zedboard-zynq7 login:)[ \t]*(?=[\r\n]|$)"
        rb"|(U-Boot [0-9]|Starting kernel|Booting Linux|reboot: Restarting system))"
    )
    def __init__(self):
        self.tail = b""

    def feed(self, chunk):
        previous = len(self.tail)
        data = self.tail + chunk
        mode = None
        for match in self.PATTERN.finditer(data):
            if match.end() > previous:
                mode = ("uboot", "linux-root", "linux-login", "unknown")[match.lastindex-1]
        self.tail = data[-512:]
        return mode


class Session:
    def __init__(self, opener=open_serial):
        self.opener = opener
        self.actions = Queue()
        self.events = Queue()
        self.cancel = Event()
        self.auto_break = Event()
        self.detector = AutoBootDetector()
        self.port = None
        self.prompt = PromptDetector()
        self.mode = "unknown"
        self.thread = Thread(target=self._run, daemon=True)
        self.thread.start()

    def emit(self, kind, value=None):
        self.events.put((kind, value))

    def submit(self, action, *args):
        self.actions.put((action, args))

    def _output(self, value):
        self.emit("log", value)

    def _set_mode(self, mode):
        if mode != self.mode:
            self.mode = mode
            self.emit("mode", mode)

    def _invalidate_prompt(self):
        self.prompt = PromptDetector()
        self._set_mode("unknown")

    def _idle_read(self):
        n = self.port.in_waiting
        if n:
            chunk = self.port.read(min(n, 4096))
            mode = self.prompt.feed(chunk)
            if mode is not None:
                self._set_mode(mode)
            detected = self.detector.feed(chunk)
            self.emit("raw", chunk)
            if detected and self.auto_break.is_set():
                self._invalidate_prompt()
                self.port.write(b"d")
                self.port.flush()
                self._output("\n[AUTOBOOT] marker detected; sent d (once). Waiting for U-Boot prompt.")

    def _restart(self, expected):
        # Consume bytes already waiting before trusting the last prompt.
        for _ in range(64):
            if not self.port.in_waiting:
                break
            self._idle_read()
        if self.port.in_waiting:
            raise LoaderError("UART занят выводом; дождитесь приглашения")
        commands = {"uboot": b"reset\r", "linux-root": b"reboot\r"}
        if self.mode != expected or self.mode not in commands:
            raise LoaderError("Текущее приглашение не подтверждено; перезапуск не отправлен")
        command = commands[self.mode]
        self._invalidate_prompt()
        self.detector = AutoBootDetector()
        self.port.write(command)
        self.port.flush()
        self._output("[REBOOT] sent " + command.decode().strip() + "; waiting for boot.")
        self.emit("result", "Перезапуск отправлен — ждём приглашение")

    def _close(self):
        if self.port is not None:
            try:
                self.port.close()
            finally:
                self.port = None
        self._invalidate_prompt()
        self.emit("connection", False)

    def _run(self):
        while True:
            try:
                action, args = self.actions.get(timeout=0.01)
            except Empty:
                if self.port is not None:
                    try:
                        self._idle_read()
                    except Exception as exc:
                        self.emit("error", str(exc))
                        try:
                            self._close()
                        except Exception:
                            pass
                continue
            try:
                if action == "shutdown":
                    self._close()
                    return
                if action == "connect":
                    if self.port is not None:
                        raise LoaderError("COM already connected")
                    self.port = self.opener(args[0])
                    self.detector = AutoBootDetector()
                    self._invalidate_prompt()
                    self.emit("connection", True)
                    self._output(f"[COM] {args[0]} / {BAUD} / 8N1")
                elif action == "disconnect":
                    self._close()
                elif self.port is None:
                    raise LoaderError("COM not connected")
                elif action == "reboot":
                    self._restart(*args)
                elif action == "send":
                    self._invalidate_prompt()
                    if args[0] == b"d":
                        self.detector.manual_break()
                    self.port.write(args[0])
                    self.port.flush()
                elif action in ("probe", "upload", "program", "verify"):
                    self.detector.tail = b""
                    self._invalidate_prompt()
                    self._operation(action, *args)
                    self._set_mode("uboot")
                    self.detector.tail = b""
                else:
                    raise LoaderError("Unknown action")
            except Exception as exc:
                self.emit("error", str(exc))
                self._output("[STOP] " + str(exc))
            finally:
                self.emit("done", action)

    def _operation(self, action, *args):
        board = Board(self.port, self._output)
        data = None
        if action != "probe":
            path, = args
            data = read_image(path)
            if action == "program":
                if Path(path).suffix.lower() != ".bit":
                    raise LoaderError("Для PCAP необходим .bit")
                inspect_bit(data)
            self._output(f"LOCAL size={len(data)} CRC32={binascii.crc32(data):08x}")
        # Never send an empty command, which would repeat the last U-Boot command.
        if action == "upload" and self.cancel.is_set():
            raise LoaderError("Transfer cancelled before upload")
        board.probe()
        if action == "probe":
            self._output("UBOOT_PROBE_PASS")
            self.emit("result", "U-Boot подтверждён")
        elif action == "upload":
            begin = time.monotonic()
            last = -1
            def progress(n, total):
                nonlocal last
                percent = n*100//total
                if last != percent or n == total:
                    last = percent
                    self.emit("progress", (n, total, time.monotonic()-begin))
            if self.cancel.is_set():
                raise LoaderError("Transfer cancelled before loadb")
            crc = board.upload(data, progress, cancelled=self.cancel.is_set)
            self._output(f"DDR_CRC_PASS address=0x{ADDRESS:08x} size={len(data)} CRC32={crc:08x}")
            self.emit("result", "DDR CRC PASS — PL не изменена")
        elif action == "verify":
            crc = board.verify_ddr(data)
            self._output(f"DDR_CRC_PASS address=0x{ADDRESS:08x} size={len(data)} CRC32={crc:08x}")
            self.emit("result", "DDR CRC PASS")
        elif action == "program":
            board.program(data)
            self.emit("result", "PCAP PASS — DONE=1; функциональный тест отдельно")
