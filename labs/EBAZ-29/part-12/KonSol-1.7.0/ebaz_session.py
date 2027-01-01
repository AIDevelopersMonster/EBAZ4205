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


class TerminalFilter:
    """Strip VT100/ANSI escape sequences for display/prompt detection and detect ESC[6n (resize)."""

    def __init__(self):
        self.pending = bytearray()

    def reset(self):
        self.pending.clear()

    def feed(self, chunk):
        data = bytes(self.pending) + chunk
        self.pending.clear()
        out = bytearray()
        cpr_queries = 0
        i = 0
        n = len(data)
        while i < n:
            b = data[i]
            if b != 0x1B:
                out.append(b)
                i += 1
                continue
            if i + 1 >= n:
                self.pending.extend(data[i:])
                break
            nxt = data[i + 1]
            # CSI: ESC [ params intermediate final (0x40..0x7E)
            if nxt == ord("["):
                j = i + 2
                while j < n and not (0x40 <= data[j] <= 0x7E):
                    if j - i > 32:
                        break
                    j += 1
                if j >= n:
                    if n - i <= 32:
                        self.pending.extend(data[i:])
                        break
                    # Malformed overly long sequence: drop ESC and continue
                    i += 1
                    continue
                if j - i > 32:
                    i += 1
                    continue
                seq = data[i : j + 1]
                if seq == b"\x1b[6n":
                    cpr_queries += 1
                i = j + 1
                continue
            # OSC: ESC ] ... (BEL or ST)
            if nxt == ord("]"):
                j = i + 2
                found_end = False
                while j < n and j - i <= 128:
                    if data[j] == 0x07:
                        j += 1
                        found_end = True
                        break
                    if data[j] == 0x1B and j + 1 < n and data[j + 1] == ord("\\"):
                        j += 2
                        found_end = True
                        break
                    j += 1
                if not found_end:
                    if n - i <= 128:
                        self.pending.extend(data[i:])
                        break
                    i += 1
                    continue
                i = j
                continue
            # 2-byte VT100 sequences (e.g. ESC 7 save cursor, ESC 8 restore cursor, ESC =, ESC >)
            if nxt in b"78DEHM=>c":
                i += 2
                continue
            # Unknown ESC sequence: skip ESC only to preserve printable text
            i += 1
        return bytes(out), cpr_queries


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
        rb"|(root@(?:zedboard-zynq7|konsol):[^\r\n]*?#[ \t]*)(?=[\r\n]|$)"
        rb"|((?:zedboard-zynq7|konsol) login:)[ \t]*(?=[\r\n]|$)"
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
        self.auto_resize = Event()
        self.term_rows = 30
        self.term_cols = 100
        self.term_filter = TerminalFilter()
        self.detector = AutoBootDetector()
        self.port = None
        self.prompt = PromptDetector()
        self.mode = "unknown"
        self.thread = Thread(target=self._run, daemon=True)
        self.thread.start()

    def set_terminal_size(self, rows, cols):
        self.term_rows = max(10, min(200, int(rows)))
        self.term_cols = max(40, min(300, int(cols)))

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
        self.term_filter.reset()
        self._set_mode("unknown")

    def _idle_read(self):
        n = self.port.in_waiting
        if n:
            chunk = self.port.read(min(n, 4096))
            clean, cpr_count = self.term_filter.feed(chunk)
            if clean:
                mode = self.prompt.feed(clean)
                if mode is not None:
                    self._set_mode(mode)
                self.emit("raw", clean)
            detected = self.detector.feed(chunk)
            if detected and self.auto_break.is_set():
                self._invalidate_prompt()
                self.port.write(b"d")
                self.port.flush()
                self._output("\n[AUTOBOOT] marker detected; sent d (once). Waiting for U-Boot prompt.")
            elif cpr_count and self.auto_resize.is_set():
                reply = f"\x1b[{self.term_rows};{self.term_cols}R".encode("ascii")
                for _ in range(cpr_count):
                    self.port.write(reply)
                self.port.flush()

    def _clock_capture(self, expected, hz):
        from ebaz_clock import read_uboot, read_linux, snapshot, reference_hz
        hz = reference_hz(hz)
        # Inspect pending output before trusting the last detected prompt.
        for _ in range(64):
            if not self.port.in_waiting:
                break
            self._idle_read()
        if self.port.in_waiting or self.mode != expected or expected not in ("uboot", "linux-root"):
            raise LoaderError("Clock Inspector: требуется подтверждённое приглашение U-Boot или Linux root")
        self._invalidate_prompt()
        self.emit("phase", "clock_capture")
        board = Board(self.port, self._output)
        if expected == "uboot":
            raw = read_uboot(board, lambda n,t:self.emit("clock_progress",(n,t)))
        else:
            raw = read_linux(board)
        snap = snapshot(raw, hz, "Live U-Boot" if expected == "uboot" else "Live Linux root")
        self._set_mode(expected)
        self._output("CLOCK_CAPTURE_PASS: 44/44 documented registers; read-only, nominal rates")
        self.emit("clock_snapshot", snap)
        self.emit("result", "Clock Inspector: 44/44 регистров прочитаны")

    def _reset_capture(self, expected):
        from ebaz_reset import read_uboot, read_linux, snapshot, N
        # Inspect pending output before trusting the last detected prompt.
        for _ in range(64):
            if not self.port.in_waiting:
                break
            self._idle_read()
        if self.port.in_waiting or self.mode != expected or expected not in ("uboot", "linux-root"):
            raise LoaderError("Reset Inspector: требуется подтверждённое приглашение U-Boot или Linux root")
        self._invalidate_prompt()
        self.emit("phase", "reset_capture")
        board = Board(self.port, self._output)
        if expected == "uboot":
            raw = read_uboot(board, lambda n,t:self.emit("reset_progress",(n,t)))
        else:
            raw = read_linux(board)
        snap = snapshot(raw, "Live U-Boot" if expected == "uboot" else "Live Linux root")
        self._set_mode(expected)
        self._output(f"RESET_CAPTURE_PASS: {N}/{N} documented registers; read-only")
        self.emit("reset_snapshot", snap)
        self.emit("result", f"Reset Inspector: {N}/{N} регистров прочитаны")

    def _mio_capture(self, expected):
        from ebaz_mio import read_uboot, read_linux, snapshot, N
        # Inspect pending output before trusting the last detected prompt.
        for _ in range(64):
            if not self.port.in_waiting:
                break
            self._idle_read()
        if self.port.in_waiting or self.mode != expected or expected not in ("uboot", "linux-root"):
            raise LoaderError("MIO / EMIO Inspector: требуется подтверждённое приглашение U-Boot или Linux root")
        self._invalidate_prompt()
        self.emit("phase", "mio_capture")
        board = Board(self.port, self._output)
        if expected == "uboot":
            raw = read_uboot(board, lambda n,t:self.emit("mio_progress",(n,t)))
        else:
            raw = read_linux(board)
        snap = snapshot(raw, "Live U-Boot" if expected == "uboot" else "Live Linux root")
        self._set_mode(expected)
        self._output(f"MIO_CAPTURE_PASS: {len(raw)} registers (58 SLCR + optional GPIO); read-only")
        self.emit("mio_snapshot", snap)
        self.emit("result", f"MIO / EMIO Inspector: {len(raw)} регистров прочитаны")

    def _axi_capture(self, expected):
        from ebaz_axi import read_uboot, read_linux, snapshot, PartialCapture
        # Inspect pending output before trusting the last detected prompt.
        for _ in range(64):
            if not self.port.in_waiting:
                break
            self._idle_read()
        if self.port.in_waiting or self.mode != expected or expected not in ("uboot", "linux-root"):
            raise LoaderError("AXI / Address Map Inspector: требуется подтверждённое приглашение U-Boot или Linux root")
        self._invalidate_prompt()
        self.emit("phase", "axi_capture")
        board = Board(self.port, self._output)
        if expected == "uboot":
            raw = read_uboot(board)
        else:
            try:
                raw = read_linux(board,on_chunk=lambda chunk:self.emit("raw",chunk))
            except PartialCapture as exc:
                snap = snapshot(exc.raw, "Live Linux root")
                snap["capture_note"] = str(exc)
                self.emit("axi_snapshot", snap)
                # Do not certify a prompt after a timeout.
                raise
        snap = snapshot(raw, "Live U-Boot" if expected == "uboot" else "Live Linux root")
        self._set_mode(expected)
        self._output("AXI_CAPTURE_PASS: address inventory captured; no MMIO, check section availability")
        self.emit("axi_snapshot", snap)
        self.emit("result", "AXI / Address Map Inspector: снимок получен")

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
        self.emit("milestone", {"kind":"reboot"})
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
                elif action == "ssh_probe":
                    from ebaz_ssh import probe
                    self.emit("phase","ssh_probe")
                    value=probe(*args)
                    self._output("[SSH] "+value)
                    self.emit("result","SSH: подключение подтверждено")
                elif action == "axi_ssh_capture":
                    from ebaz_ssh import capture
                    self.emit("phase","axi_ssh_capture")
                    snap=capture(*args)
                    self._output("[SSH] AXI: "+snap["capture_note"])
                    self.emit("axi_snapshot",snap)
                    self.emit("result","AXI / SSH: снимок получен")
                elif action == "dt_ssh_capture":
                    from ebaz_dt import capture
                    self.emit("phase","dt_ssh_capture")
                    snap=capture(*args)
                    self._output(f"[SSH] DT: {len(snap['nodes'])} nodes; {sum(map(len,snap['nodes'].values()))} properties; {len(snap['drivers'])} driver links; {snap['wire_bytes']} bytes\n")
                    self.emit("dt_snapshot",snap)
                    self.emit("result","Device Tree / SSH: снимок получен")
                elif action == "driver_ssh_capture":
                    from ebaz_driver import capture,counts
                    self.emit("phase","driver_ssh_capture")
                    snap=capture(*args);c=counts(snap)
                    self._output(f"[SSH] Driver: {c['devices']} devices; {c['bound']} bound; {c['unbound']} unbound; {c['registered']} registered; {snap['wire_bytes']} bytes\n")
                    self.emit("driver_snapshot",snap)
                    self.emit("result","Driver / SSH: снимок получен")
                elif self.port is None:
                    raise LoaderError("COM not connected")
                elif action == "mio_capture":
                    self._mio_capture(*args)
                elif action == "axi_capture":
                    self._axi_capture(*args)
                elif action == "reset_capture":
                    self._reset_capture(*args)
                elif action == "clock_capture":
                    self._clock_capture(*args)
                elif action == "reboot":
                    self._restart(*args)
                elif action == "send":
                    self._invalidate_prompt()
                    if args[0] == b"d":
                        self.detector.manual_break()
                    self.port.write(args[0])
                    self.port.flush()
                elif action in ("probe", "upload", "program", "verify", "boot_linux", "deploy", "net_check", "dtb_stage", "dtb_boot"):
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

    def _transfer_to_ddr(self, board, path, data, tftp_cfg=None):
        use_tftp = bool(tftp_cfg and tftp_cfg.get("transport") == "tftp")
        self.emit("phase", "upload_tftp" if use_tftp else "upload")
        begin = time.monotonic()
        last = -1
        def progress(n, total):
            nonlocal last
            percent = n * 100 // max(total, 1)
            if last != percent or n == total:
                last = percent
                self.emit("progress", (n, total, time.monotonic() - begin))
        if self.cancel.is_set():
            raise LoaderError("Transfer cancelled before upload")
        if use_tftp:
            return board.upload_tftp(
                data,
                Path(path).name,
                tftp_cfg.get("serverip", ""),
                port=int(tftp_cfg.get("port", 69)),
                builtin_server=bool(tftp_cfg.get("builtin", True)),
                use_dhcp=bool(tftp_cfg.get("use_dhcp", True)),
                board_ip=tftp_cfg.get("board_ip", ""),
                progress=progress,
                cancelled=self.cancel.is_set,
            )
        return board.upload(data, progress, cancelled=self.cancel.is_set)

    def _operation(self, action, *args):
        from ebaz_ddr import DiagnosticBoard
        board = (DiagnosticBoard if action in ("dtb_stage","dtb_boot") or (action=="probe" and args) else Board)(self.port, self._output)
        data = None
        path = None
        tftp_cfg = None
        if action in ("dtb_stage","dtb_boot"):
            from ebaz_ddr import run
            started=run(board,*args,start=action=="dtb_boot")
            if started:self.emit("milestone",{"kind":"linux_boot_started"})
            self.emit("result","Ядро стартовало. Проверьте model" if started else "DTB в DDR • CRC32 совпала")
            return started
        if action == "net_check":
            tftp_cfg, = args
        elif action not in ("probe", "boot_linux"):
            if len(args) == 1:
                path, = args
            else:
                path, tftp_cfg = args
            data = read_image(path)
            if action in ("program", "deploy"):
                if Path(path).suffix.lower() != ".bit":
                    raise LoaderError("Для PCAP необходим .bit")
                inspect_bit(data)
            self._output(f"LOCAL size={len(data)} CRC32={binascii.crc32(data)&0xffffffff:08x}")
        # Never send an empty command, which would repeat the last U-Boot command.
        if action in ("upload", "deploy", "net_check") and self.cancel.is_set():
            raise LoaderError("Transfer cancelled before start")
        board.probe()
        if action == "probe":
            self._output("UBOOT_PROBE_PASS")
            from ebaz_ddr import preflight
            self.emit("result",preflight(board,args[0]) if args else "U-Boot подтверждён")
            return False
        elif action == "net_check":
            self.emit("phase", "net_check")
            ip = board.check_network(
                tftp_cfg.get("serverip", ""),
                use_dhcp=bool(tftp_cfg.get("use_dhcp", True)),
                board_ip=tftp_cfg.get("board_ip", ""),
                cancelled=self.cancel.is_set,
            )
            self.emit("result", f"Сеть U-Boot PASS (ПК {ip} доступен)")
            return False
        elif action == "upload":
            crc = self._transfer_to_ddr(board, path, data, tftp_cfg)
            self._output(f"DDR_CRC_PASS address=0x{ADDRESS:08x} size={len(data)} CRC32={crc:08x}")
            via = "TFTP" if (tftp_cfg and tftp_cfg.get("transport") == "tftp") else "UART"
            self.emit("milestone", {"kind":"ddr_loaded","transport":via,"file":Path(path).name,"size":len(data),"crc32":f"{crc:08X}"})
            self.emit("result", f"DDR CRC PASS ({via}) — PL не изменена")
            return False
        elif action == "verify":
            crc = board.verify_ddr(data)
            self._output(f"DDR_CRC_PASS address=0x{ADDRESS:08x} size={len(data)} CRC32={crc:08x}")
            self.emit("result", "DDR CRC PASS")
            return False
        elif action == "program":
            self.emit("phase", "program")
            board.program(data)
            self.emit("milestone", {"kind":"pcap_done","file":Path(path).name,"size":len(data),"crc32":f"{binascii.crc32(data)&0xffffffff:08X}"})
            self.emit("result", "PCAP PASS — DONE=1; функциональный тест отдельно")
            return False
        elif action == "boot_linux":
            self.emit("phase", "boot_linux")
            board.boot_linux()
            self.emit("milestone", {"kind":"linux_boot_started"})
            self.emit("result", "Linux запускается с текущей PL — ждём login:")
            return True
        elif action == "deploy":
            crc = self._transfer_to_ddr(board, path, data, tftp_cfg)
            self._output(f"DDR_CRC_PASS address=0x{ADDRESS:08x} size={len(data)} CRC32={crc:08x}")
            via = "TFTP" if (tftp_cfg and tftp_cfg.get("transport") == "tftp") else "UART"
            self.emit("milestone", {"kind":"ddr_loaded","transport":via,"file":Path(path).name,"size":len(data),"crc32":f"{crc:08X}"})
            if self.cancel.is_set():
                raise LoaderError("Cancelled after DDR upload; PL not changed")
            self.emit("phase", "program")
            board.program(data)
            self.emit("milestone", {"kind":"pcap_done","file":Path(path).name,"size":len(data),"crc32":f"{binascii.crc32(data)&0xffffffff:08X}"})
            if self.cancel.is_set():
                raise LoaderError("Cancelled after PCAP; Linux boot not started")
            self.emit("phase", "boot_linux")
            board.boot_linux()
            self.emit("milestone", {"kind":"linux_boot_started"})
            self.emit("result", "FPGA прошита, Linux запускается — ждём login:")
            return True
        return False
