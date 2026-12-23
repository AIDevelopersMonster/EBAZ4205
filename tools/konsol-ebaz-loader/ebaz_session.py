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


def _has_bit_files(directory):
    try:
        return any(p.is_file() and p.suffix.lower() == ".bit" for p in directory.iterdir())
    except OSError:
        return False


def resolve_initial_dir(current_path=None, launch_dir=None, app_dir=None):
    """Choose starting directory for file dialogs: last folder, else launch folder (or launch/bit)."""
    if current_path is not None:
        parent = Path(current_path).parent
        if parent.is_dir():
            return parent
    launch = Path.cwd() if launch_dir is None else Path(launch_dir)
    if launch.is_dir():
        bit_sub = launch / "bit"
        if bit_sub.is_dir() and not _has_bit_files(launch):
            return bit_sub
        return launch
    fallback = Path(__file__).resolve().parent if app_dir is None else Path(app_dir)
    if fallback.is_dir():
        return fallback
    return Path.home()


def default_bit_storage_dir(launch_dir=None):
    """Target directory inside launch_dir where ready .bit files are stored."""
    launch = Path.cwd() if launch_dir is None else Path(launch_dir)
    bit_sub = launch / "bit"
    if bit_sub.is_dir():
        return bit_sub
    return launch


def is_in_local_bit_dirs(path, launch_dir=None):
    """Return True if path already resides directly in launch_dir or launch_dir/bit."""
    if path is None:
        return False
    launch = (Path.cwd() if launch_dir is None else Path(launch_dir)).resolve()
    parent = Path(path).resolve().parent
    return parent == launch or parent == (launch / "bit")


def find_local_bits(launch_dir=None):
    """Find .bit files directly in launch_dir and launch_dir/bit without recursion."""
    launch = Path.cwd() if launch_dir is None else Path(launch_dir)
    found = []
    seen = set()
    for prefix, folder in (("", launch), ("bit/", launch / "bit")):
        if not folder.is_dir():
            continue
        try:
            entries = sorted(
                (p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".bit"),
                key=lambda p: p.name.lower(),
            )
        except OSError:
            continue
        for p in entries:
            key = p.resolve()
            if key in seen:
                continue
            seen.add(key)
            found.append((prefix + p.name, p))
    return found


def copy_bit_to_dir(src_path, target_dir, overwrite=False):
    """Validate a .bit image, copy it into target_dir, and verify CRC32."""
    src = Path(src_path)
    if src.suffix.lower() != ".bit":
        raise LoaderError("Копирование поддерживается только для файлов .bit")
    data = read_image(src)
    inspect_bit(data)
    src_crc = binascii.crc32(data) & 0xFFFFFFFF
    dst_dir = Path(target_dir)
    if not dst_dir.is_dir():
        raise LoaderError(f"Целевой каталог недоступен: {dst_dir}")
    dst = dst_dir / src.name
    if src.resolve() == dst.resolve():
        return dst, "same", src_crc
    if dst.exists():
        try:
            existing = dst.read_bytes()
        except OSError:
            existing = None
        if existing == data:
            return dst, "identical", src_crc
        if not overwrite:
            raise FileExistsError(str(dst))
    dst.write_bytes(data)
    written = dst.read_bytes()
    dst_crc = binascii.crc32(written) & 0xFFFFFFFF
    if len(written) != len(data) or dst_crc != src_crc:
        raise LoaderError("Ошибка проверки CRC32 после копирования .bit")
    return dst, "copied", dst_crc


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
                elif action in ("probe", "upload", "program", "verify", "boot_linux", "deploy"):
                    self.detector.tail = b""
                    self._invalidate_prompt()
                    leaves_uboot = self._operation(action, *args)
                    if leaves_uboot:
                        self.detector.armed = False
                        self.detector.tail = b""
                    else:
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
        if action not in ("probe", "boot_linux"):
            path, = args
            data = read_image(path)
            if action in ("program", "deploy"):
                if Path(path).suffix.lower() != ".bit":
                    raise LoaderError("Для PCAP необходим .bit")
                inspect_bit(data)
            self._output(f"LOCAL size={len(data)} CRC32={binascii.crc32(data)&0xffffffff:08x}")
        # Never send an empty command, which would repeat the last U-Boot command.
        if action in ("upload", "deploy") and self.cancel.is_set():
            raise LoaderError("Transfer cancelled before upload")
        board.probe()
        if action == "probe":
            self._output("UBOOT_PROBE_PASS")
            self.emit("result", "U-Boot подтверждён")
            return False
        elif action == "upload":
            self.emit("phase", "upload")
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
            return False
        elif action == "verify":
            crc = board.verify_ddr(data)
            self._output(f"DDR_CRC_PASS address=0x{ADDRESS:08x} size={len(data)} CRC32={crc:08x}")
            self.emit("result", "DDR CRC PASS")
            return False
        elif action == "program":
            self.emit("phase", "program")
            board.program(data)
            self.emit("result", "PCAP PASS — DONE=1; функциональный тест отдельно")
            return False
        elif action == "boot_linux":
            self.emit("phase", "boot_linux")
            board.boot_linux()
            self.emit("result", "Linux запускается с текущей PL — ждём login:")
            return True
        elif action == "deploy":
            self.emit("phase", "upload")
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
            if self.cancel.is_set():
                raise LoaderError("Cancelled after DDR upload; PL not changed")
            self.emit("phase", "program")
            board.program(data)
            if self.cancel.is_set():
                raise LoaderError("Cancelled after PCAP; Linux boot not started")
            self.emit("phase", "boot_linux")
            board.boot_linux()
            self.emit("result", "FPGA прошита, Linux запускается — ждём login:")
            return True
        return False
