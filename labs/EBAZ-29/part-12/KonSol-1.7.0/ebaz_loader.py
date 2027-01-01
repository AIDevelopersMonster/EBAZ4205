"""KonSol EBAZ Loader v1.7.0: DDR upload (UART Kermit + TFTP), PCAP, and NAND Linux boot."""
import argparse
import binascii
import re
import sys
import time
from pathlib import Path

from ebaz_tftp import (
    DEFAULT_PORT as TFTP_DEFAULT_PORT,
    MiniTftpServer,
    detect_local_ipv4s,
    is_valid_ipv4,
    make_tftp_filename,
)

ADDRESS = 0x00100000
MAX_FILE = 0x300000
BAUD = 115200
PROMPT = b"zynq-uboot>"
START = b"\x01"
EOL = b"\r"
INIT = b"~% @-#N1N" + bytes((34, 32, 126, 126))
KERNEL_NAND_OFFSET = 0x300000
DTB_NAND_OFFSET = 0x800000
LINUX_BOOT_VARS = (
    "nandroot",
    "kernel_load_address",
    "kernel_size",
    "devicetree_load_address",
    "devicetree_size",
)

class LoaderError(Exception):
    pass

def chk1(data):
    n = sum(data)
    return 32 + ((n + ((n >> 6) & 3)) & 63)

def quote_byte(b):
    if b == 35:
        return b"##"
    if (b & 127) < 32 or (b & 127) == 127:
        return bytes((35, b ^ 64))
    return bytes((b,))

def packet(seq, kind, data=b""):
    if not 0 <= seq < 64 or len(kind) != 1:
        raise ValueError("Invalid packet header")
    if len(data) <= 91:
        header = bytes((len(data) + 35, seq + 32)) + kind
    else:
        hi, lo = divmod(len(data) + 1, 95)
        if hi > 94:
            raise ValueError("Packet too large")
        header = bytes((32, seq + 32)) + kind + bytes((hi+32, lo+32))
        header += bytes((chk1(header),))
    body = header + data
    return START + body + bytes((chk1(body),)) + EOL

def chunks(data, limit):
    buf = bytearray()
    count = 0
    for b in data:
        q = quote_byte(b)
        if len(buf) + len(q) > limit:
            yield bytes(buf), count
            buf.clear()
            count = 0
        buf.extend(q)
        count += 1
    if buf:
        yield bytes(buf), count

class Kermit:
    def __init__(self, port, timeout=3.0, retries=5, cancelled=lambda: False):
        self.port = port
        self.timeout = timeout
        self.retries = retries
        self.seq = 0
        self.cancelled = cancelled

    def _read_exact(self, n, deadline):
        out = bytearray()
        while len(out) < n and time.monotonic() < deadline:
            out.extend(self.port.read(n-len(out)))
        if len(out) != n:
            raise TimeoutError("Incomplete Kermit ACK")
        return bytes(out)

    def ack(self):
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            if self.port.read(1) != START:
                continue
            length = self._read_exact(1, deadline)
            n = length[0]-32
            if not 3 <= n <= 94:
                continue
            body = self._read_exact(n+1, deadline)
            if body[-1:] != EOL or body[-2] != chk1(length + body[:-2]):
                continue
            if body[0] != self.seq+32:
                continue
            if body[1:2] == b"Y":
                return body[2:-2]
            if body[1:2] == b"N":
                raise LoaderError("NAK")
        raise TimeoutError("No matching Kermit ACK")

    def exchange(self, kind, data=b""):
        wire = packet(self.seq, kind, data)
        # Retrying B after the receiver has exited could inject bytes into its shell.
        attempts = 1 if kind == b"B" else self.retries+1
        for attempt in range(attempts):
            if self.cancelled():
                raise LoaderError("Transfer cancelled; recover U-Boot manually")
            self.port.write(wire)
            self.port.flush()
            try:
                reply = self.ack()
            except (TimeoutError, LoaderError) as exc:
                if attempt+1 == attempts:
                    raise LoaderError(f"Kermit {kind!r} sequence {self.seq}: {exc}") from exc
                continue
            self.seq = (self.seq+1) % 64
            return reply
        raise AssertionError("unreachable")

    def send(self, data, progress=lambda n, total: None, short=False):
        params = self.exchange(b"S", INIT)
        if len(params) < 9 or params[2:3] != b" " or params[4:9] != b"-#N1N":
            raise LoaderError(f"Unexpected receiver negotiation: {params!r}")
        limit = min(91, params[0]-32-3)
        if not short and len(params) >= 13 and ((params[9]-32) & 2):
            limit = min(1024, (params[11]-32)*95 + params[12]-32-1)
        if limit < 2:
            raise LoaderError("Receiver packet size too small")
        self.exchange(b"F", b"EBAZ_IMAGE")
        sent = 0
        for encoded, n in chunks(data, limit):
            self.exchange(b"D", encoded)
            sent += n
            progress(sent, len(data))
        self.exchange(b"Z")
        self.exchange(b"B")

def inspect_bit(data):
    """Read Xilinx .bit header and reject unexpected part or truncated payload."""
    try:
        pos = 0
        def take(n):
            nonlocal pos
            if pos+n > len(data):
                raise ValueError("truncated")
            result = data[pos:pos+n]
            pos += n
            return result
        def u16():
            return int.from_bytes(take(2), "big")
        if take(u16()) != bytes.fromhex("0ff00ff00ff00ff000") or u16() != 1:
            raise ValueError("bad header")
        fields = {}
        for key in b"abcd":
            if take(1) != bytes((key,)):
                raise ValueError("bad header tag")
            fields[chr(key)] = take(u16()).rstrip(b"\0").decode("ascii")
        if take(1) != b"e":
            raise ValueError("no payload tag")
        length = int.from_bytes(take(4), "big")
        if not length or length != len(data)-pos:
            raise ValueError("bad payload length")
        if fields["b"].lower() != "7z010clg400":
            raise ValueError(f"unexpected FPGA: {fields['b']}")
        return fields
    except (ValueError, UnicodeError) as exc:
        raise LoaderError(f"Invalid .bit: {exc}") from exc

class Board:
    def __init__(self, port, output=print):
        self.port = port
        self.output = output

    def wait(self, pattern, timeout=10):
        deadline = time.monotonic()+timeout
        data = bytearray()
        while time.monotonic() < deadline:
            data.extend(self.port.read(1))
            if len(data) > 65536:
                raise LoaderError("Excessive console output")
            if re.search(pattern, data):
                self.output(data.decode("ascii", "replace"))
                return bytes(data)
        self.output(data.decode("ascii", "replace"))
        raise LoaderError(f"Timeout waiting for {pattern!r}")

    def wait_buffered(self, pattern, timeout=60, on_chunk=None):
        """AXI Linux text only: drain RX using the same buffered strategy as idle UART.
        Never use for binary Kermit or other protocols needing exact byte boundaries.
        """
        deadline = time.monotonic() + timeout
        data = bytearray()
        regex = re.compile(pattern)
        while time.monotonic() < deadline:
            n = self.port.in_waiting
            if not n:
                time.sleep(0.01)
                continue
            chunk = self.port.read(min(n, 4096))
            if not chunk:
                time.sleep(0.01)
                continue
            data.extend(chunk)
            if on_chunk is not None:
                on_chunk(chunk)
            if len(data) > 65536:
                if on_chunk is None:self.output(data.decode("ascii", "replace"))
                raise LoaderError("Excessive console output")
            if regex.search(data):
                if on_chunk is None:self.output(data.decode("ascii", "replace"))
                return bytes(data)
        if on_chunk is None:self.output(data.decode("ascii", "replace"))
        raise LoaderError(f"Timeout waiting for {pattern!r}")

    def command(self, cmd, timeout=10):
        self.port.write(cmd.encode("ascii")+b"\r")
        self.port.flush()
        pattern = (rb"(?:^|[\r\n])(?:zynq-uboot>)?[ \t]*" +
                   re.escape(cmd.encode("ascii")) + rb"[ \t]*[\r\n]+[\s\S]*?"
                   rb"(?<=[\r\n])zynq-uboot>")
        result = self.wait(pattern, timeout)
        return re.search(pattern, result).group(0)

    def _check_exit_zero(self, step):
        result = self.command("echo $?")
        if not re.search(rb"(?:^|[\r\n])0\s*[\r\n]", result):
            raise LoaderError(f"{step} exit status not zero or unavailable")

    def check_pl_done(self):
        result = self.command("md.l 0xf800700c 1")
        match = re.search(rb"f800700c:\s*([0-9a-fA-F]{8})", result, re.I)
        if not match or not int(match[1], 16) & 4:
            raise LoaderError("PCFG_DONE status bit not observed")
        return int(match[1], 16)

    def check_linux_boot_env(self):
        cmd = "printenv " + " ".join(LINUX_BOOT_VARS)
        result = self.command(cmd)
        self._check_exit_zero("printenv")
        if re.search(rb"not defined", result, re.I):
            raise LoaderError("Required U-Boot Linux boot variable is not defined")
        parsed = {}
        for var in LINUX_BOOT_VARS:
            m = re.search(
                rb"(?:^|[\r\n])" + re.escape(var.encode("ascii")) + rb"=([^\r\n]+)",
                result,
            )
            if not m:
                raise LoaderError(f"Missing U-Boot env variable: {var}")
            val = m.group(1).decode("ascii", "replace").strip()
            if var != "nandroot":
                if not re.fullmatch(r"(?:0x)?[0-9a-fA-F]+", val) or int(val, 16) == 0:
                    raise LoaderError(f"Invalid U-Boot env value {var}={val!r}")
            elif not val:
                raise LoaderError("Empty U-Boot env variable: nandroot")
            parsed[var] = val
        return parsed

    def probe(self):
        text = self.command("version")
        if b"U-Boot" not in text:
            raise LoaderError("U-Boot version not identified")

    def upload(self, data, progress=lambda n,t: None, short=False, cancelled=lambda: False):
        if not 0 < len(data) <= MAX_FILE:
            raise LoaderError("Only 1 byte to 3 MiB in tested staging region allowed")
        self.port.write(b"loadb 0x00100000 115200\r")
        self.port.flush()
        ready = self.wait(rb"Ready for binary \(kermit\) download[^\r\n]*\.\.\.", 10)
        if not re.search(rb"0x0*100000 at 115200 bps", ready, re.I):
            raise LoaderError("Unexpected address or baud rate in receiver readiness")
        Kermit(self.port, cancelled=cancelled).send(data, progress, short)
        result = self.wait(rb"(?:^|[\r\n])zynq-uboot>", 15)
        size = re.search(rb"Total Size\s*=\s*0x([0-9a-fA-F]+)", result)
        start = re.search(rb"Start Addr\s*=\s*0x([0-9a-fA-F]+)", result)
        if not size or int(size[1],16)!=len(data) or not start or int(start[1],16)!=ADDRESS:
            raise LoaderError("U-Boot size/start address differs from expected")
        return self.verify_ddr(data)

    def _wait_cancellable(self, pattern, timeout=30, cancelled=lambda: False):
        deadline = time.monotonic() + timeout
        data = bytearray()
        while time.monotonic() < deadline:
            if cancelled():
                self.port.write(b"\x03")
                self.port.flush()
                raise LoaderError("Операция остановлена пользователем (отправлен Ctrl+C)")
            chunk = self.port.read(1)
            if not chunk:
                continue
            data.extend(chunk)
            if len(data) > 65536:
                raise LoaderError("Excessive console output")
            if re.search(pattern, data):
                self.output(data.decode("ascii", "replace"))
                return bytes(data)
        self.output(data.decode("ascii", "replace"))
        raise LoaderError(f"Timeout waiting for {pattern!r}")

    def _command_cancellable(self, cmd, timeout=30, cancelled=lambda: False):
        self.port.write(cmd.encode("ascii") + b"\r")
        self.port.flush()
        pattern = (
            rb"(?:^|[\r\n])(?:zynq-uboot>)?[ \t]*"
            + re.escape(cmd.encode("ascii"))
            + rb"[ \t]*[\r\n]+[\s\S]*?(?<=[\r\n])zynq-uboot>"
        )
        result = self._wait_cancellable(pattern, timeout, cancelled=cancelled)
        return re.search(pattern, result).group(0)

    def _require_pl_for_ethernet(self):
        result = self.command("md.l 0xf800700c 1")
        match = re.search(rb"f800700c:\s*([0-9a-fA-F]{8})", result, re.I)
        if not match or not (int(match[1], 16) & 4):
            raise LoaderError(
                "PL не сконфигурирована (PCFG_DONE=0): Ethernet на EBAZ4205 проходит через FPGA. "
                "После холодного включения используйте канал UART (Kermit) или предварительно загрузите PL с Ethernet."
            )
        return int(match[1], 16)

    def _configure_uboot_network(self, serverip, use_dhcp=True, board_ip="", cancelled=lambda: False):
        if not is_valid_ipv4(serverip):
            raise LoaderError(f"Некорректный IP TFTP-сервера: {serverip!r}")
        serverip = serverip.strip()
        board_ip = (board_ip or "").strip()
        if board_ip and not is_valid_ipv4(board_ip):
            raise LoaderError(f"Некорректный статический IP платы: {board_ip!r}")
        self._require_pl_for_ethernet()
        if use_dhcp:
            self.command("setenv autoload no", 10)
            self._check_exit_zero("setenv autoload")
            dhcp_out = self._command_cancellable("dhcp", timeout=35, cancelled=cancelled)
            self._check_exit_zero("dhcp")
            if re.search(rb"Retry count exceeded|No link|BOOTP broadcast.*fail", dhcp_out, re.I):
                raise LoaderError("DHCP в U-Boot не получил адрес; проверьте кабель Ethernet и совместимость PL")
        elif board_ip:
            self.command(f"setenv ipaddr {board_ip}", 10)
            self._check_exit_zero("setenv ipaddr")
        # Always set serverip AFTER dhcp so router siaddr/next-server cannot override PC IP.
        self.command(f"setenv serverip {serverip}", 10)
        self._check_exit_zero("setenv serverip")
        return serverip

    def check_network(self, serverip, use_dhcp=True, board_ip="", cancelled=lambda: False):
        """Verify PL DONE, U-Boot IP configuration, and ICMP ping to serverip (RAM-only env)."""
        ip = self._configure_uboot_network(serverip, use_dhcp=use_dhcp, board_ip=board_ip, cancelled=cancelled)
        ping_out = self._command_cancellable(f"ping {ip}", timeout=20, cancelled=cancelled)
        if not re.search(rb"host\s+" + re.escape(ip.encode("ascii")) + rb"\s+is\s+alive", ping_out, re.I):
            raise LoaderError(
                f"Плата не видит ПК {ip} по ping (проверьте брандмауэр Windows/ICMP и кабель Ethernet)"
            )
        self.output(f"UBOOT_NET_PASS serverip={ip}")
        return ip

    def upload_tftp(
        self,
        data,
        filename,
        serverip,
        *,
        port=TFTP_DEFAULT_PORT,
        builtin_server=True,
        use_dhcp=True,
        board_ip="",
        progress=lambda n, t: None,
        cancelled=lambda: False, dtb=False,
    ):
        """Transfer image to DDR 0x00100000 via U-Boot tftpboot and verify CRC32."""
        addr=0x02000000 if dtb else ADDRESS
        if not 0 < len(data) <= (0x20000 if dtb else MAX_FILE):
            raise LoaderError("Only 1 byte to 3 MiB in tested staging region allowed")
        try:
            safe_name = make_tftp_filename(filename, external=not builtin_server)
        except ValueError as exc:
            raise LoaderError(str(exc)) from exc
        if builtin_server and int(port) != TFTP_DEFAULT_PORT:
            raise LoaderError(
                "Штатный U-Boot tftpboot обращается к UDP-порту 69; для встроенного сервера укажите порт 69"
            )
        ip = self._configure_uboot_network(serverip, use_dhcp=use_dhcp, board_ip=board_ip, cancelled=cancelled)
        server = None
        try:
            if builtin_server:
                try:
                    server = MiniTftpServer(
                        safe_name,
                        data,
                        bind_ip=ip,
                        port=int(port),
                        progress=progress,
                        log=self.output,
                        cancelled=cancelled,
                    ).start()
                except OSError as exc:
                    raise LoaderError(str(exc)) from exc
            out = self._command_cancellable(
                f"tftpboot 0x{addr:08x} {safe_name}",
                timeout=60,
                cancelled=cancelled,
            )
            self._check_exit_zero("tftpboot")
            if re.search(rb"TFTP error:|Retry count exceeded|Abort|ARP Retry count exceeded", out, re.I):
                extra = ""
                if server is not None and server.transfers_completed == 0:
                    extra = " (проверьте разрешение входящего UDP 69 в брандмауэре Windows)"
                raise LoaderError("Ошибка передачи TFTP в U-Boot" + extra)
            m = re.search(rb"Bytes transferred\s*=\s*(\d+)", out, re.I)
            if not m or int(m.group(1)) != len(data):
                raise LoaderError("U-Boot TFTP размер переданного файла отличается от ожидаемого")
            if not builtin_server:
                progress(len(data), len(data))
        finally:
            if server is not None:
                server.stop()
        return self.verify_ddr(data,dtb=True) if dtb else self.verify_ddr(data)

    def verify_ddr(self, data, *, dtb=False):
        addr=0x02000000 if dtb else ADDRESS
        if not 0 < len(data) <= (0x20000 if dtb else MAX_FILE):
            raise LoaderError("File must be 1 byte to 3 MiB")
        crc = binascii.crc32(data)&0xffffffff
        response = self.command(f"crc32 0x{addr:08x} 0x{len(data):x}")
        match = re.search(rb"==>\s*([0-9a-fA-F]{8})\b", response)
        if not match or int(match[1],16)!=crc:
            raise LoaderError(f"CRC mismatch; expected {crc:08x}. NO PROGRAMMING.")
        return crc

    def program(self, data):
        inspect_bit(data)
        self.verify_ddr(data)
        self.command(f"fpga loadb 0 0x{ADDRESS:08x} 0x{len(data):x}", 60)
        self._check_exit_zero("FPGA load")
        self.check_pl_done()
        self.output("FPGA_LOAD_COMMAND_PASS; DONE bit set. Functional tests remain required.")

    def wait_linux_login(self, timeout=90):
        deadline = time.monotonic() + timeout
        line = bytearray()
        tail = b""
        pattern = re.compile(
            rb"(?:^|[\r\n])(?:(?:zedboard-zynq7|konsol) login:|root@(?:zedboard-zynq7|konsol):[^\r\n]*?#)"
        )
        while time.monotonic() < deadline:
            chunk = self.port.read(1)
            if not chunk:
                continue
            line.extend(chunk)
            tail = (tail + chunk)[-256:]
            if chunk == b"\n" or len(line) >= 512:
                self.output(line.decode("ascii", "replace").rstrip("\r\n"))
                line.clear()
            if pattern.search(tail):
                if line:
                    self.output(line.decode("ascii", "replace").rstrip("\r\n"))
                self.output("LINUX_LOGIN_PROMPT_DETECTED")
                return
        if line:
            self.output(line.decode("ascii", "replace").rstrip("\r\n"))
        raise LoaderError("Timeout waiting for Linux login prompt")

    def boot_linux(self, wait_login=False, login_timeout=90):
        """Boot stock NAND Linux kernel + DTB without overwriting current PL."""
        self.check_pl_done()
        self.check_linux_boot_env()
        self.command("run nandroot", 10)
        self._check_exit_zero("run nandroot")
        kern = self.command(
            f"nand read ${{kernel_load_address}} 0x{KERNEL_NAND_OFFSET:x} ${{kernel_size}}",
            30,
        )
        self._check_exit_zero("nand read kernel")
        if not re.search(rb"bytes read:\s*OK", kern):
            raise LoaderError("Kernel NAND read did not report OK")
        dtb = self.command(
            f"nand read ${{devicetree_load_address}} 0x{DTB_NAND_OFFSET:x} ${{devicetree_size}}",
            15,
        )
        self._check_exit_zero("nand read devicetree")
        if not re.search(rb"bytes read:\s*OK", dtb):
            raise LoaderError("Devicetree NAND read did not report OK")
        cmd = "bootm ${kernel_load_address} - ${devicetree_load_address}"
        self.port.write(cmd.encode("ascii") + b"\r")
        self.port.flush()
        result = self.wait(
            rb"Starting kernel\s*\.\.\.|(?<=[\r\n])zynq-uboot>",
            20,
        )
        if not re.search(rb"Starting kernel\s*\.\.\.", result):
            raise LoaderError("bootm returned to U-Boot; Linux kernel did not start")
        self.output(
            "LINUX_BOOT_STARTED; NAND Linux booting with current PL (factory bitstream skipped)."
        )
        if wait_login:
            self.wait_linux_login(login_timeout)

def resolve_cli_image_path(path, launch_dir=None):
    """Resolve CLI image path: exact/cwd first, then launch_dir/bit for bare filenames."""
    p = Path(path)
    if p.exists() or len(p.parts) != 1:
        return p
    base = Path.cwd() if launch_dir is None else Path(launch_dir)
    candidate = base / "bit" / p.name
    if candidate.is_file():
        return candidate
    return p

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action",required=True)
    sub.add_parser("ports")
    for action in ("probe","upload","program","boot-linux"):
        p = sub.add_parser(action)
        p.add_argument("--port",required=True)
        p.add_argument("--at-uboot",action="store_true",required=True,
                       help="Confirm board is already idle at zynq-uboot> and other terminals closed")
        p.add_argument("--log",type=Path)
        if action in ("upload","program"):
            p.add_argument("file",type=Path)
            p.add_argument("--boot-linux",action="store_true",
                           help="Boot stock NAND Linux keeping programmed PL (skips factory bitstream)")
            p.add_argument("--wait-login",action="store_true",
                           help="Wait for Linux login prompt after bootm")
        if action=="upload":
            p.add_argument("--short",action="store_true",help="Disable long packets (UART Kermit)")
            p.add_argument("--program",action="store_true",help="Explicitly configure PL after CRC check")
            p.add_argument("--transport",choices=("uart","tftp"),default="uart",
                           help="DDR upload transport: uart (Kermit) or tftp (Ethernet)")
            p.add_argument("--serverip",help="PC IPv4 address for TFTP server (auto-detected if omitted)")
            p.add_argument("--external-tftp",action="store_true",
                           help="Use external TFTP server instead of built-in read-only server")
            p.add_argument("--no-dhcp",action="store_true",help="Skip U-Boot dhcp before tftpboot")
            p.add_argument("--ipaddr",default="",help="Optional static U-Boot ipaddr when --no-dhcp is used")
        if action=="boot-linux":
            p.add_argument("--wait-login",action="store_true",
                           help="Wait for Linux login prompt after bootm")
    args = parser.parse_args(argv)
    try:
        import serial
        from serial.tools import list_ports
    except ImportError:
        parser.exit(2,"Install pyserial: py -m pip install -r requirements.txt\n")
    if args.action=="ports":
        for p in list_ports.comports():
            print(p.device,p.description)
        return 0
    log = None
    def output(message):
        print(message,flush=True)
        if log:
            log.write(message+"\n")
            log.flush()
    try:
        if args.action=="upload" and args.boot_linux and not args.program:
            raise LoaderError("--boot-linux with upload requires --program")
        if args.action in ("upload","program") and args.wait_login and not args.boot_linux:
            raise LoaderError("--wait-login requires --boot-linux")
        if args.action in ("upload","program"):
            img_path = resolve_cli_image_path(args.file)
            if not 0 < img_path.stat().st_size <= MAX_FILE:
                raise LoaderError("File must be 1 byte to 3 MiB")
            data = img_path.read_bytes()
            if args.action=="program" or args.program:
                if img_path.suffix.lower()!=".bit":
                    raise LoaderError("--program accepts .bit only")
                inspect_bit(data)
            output(f"LOCAL path={img_path} size={len(data)} CRC32={binascii.crc32(data)&0xffffffff:08x}")
        if args.log:
            log = args.log.open("x",encoding="utf-8")
        port = serial.Serial(port=None,baudrate=BAUD,timeout=0.1,write_timeout=5,
                             xonxoff=False,rtscts=False,dsrdtr=False)
        port.rts = False
        port.dtr = False
        port.port = args.port
        with port:
            board=Board(port,output)
            board.probe()
            if args.action=="upload":
                last = -1
                def progress(n,total):
                    nonlocal last
                    percent=n*100//total
                    if percent>=last+5 or n==total:
                        output(f"DDR upload: {n}/{total} ({percent}%)")
                        last=percent
                if args.transport=="tftp":
                    srv_ip = args.serverip
                    if not srv_ip:
                        detected = detect_local_ipv4s()
                        if not detected:
                            raise LoaderError("Не удалось определить локальный IPv4; укажите --serverip")
                        srv_ip = detected[0]
                    crc=board.upload_tftp(
                        data,
                        img_path.name,
                        srv_ip,
                        builtin_server=not args.external_tftp,
                        use_dhcp=not args.no_dhcp,
                        board_ip=args.ipaddr,
                        progress=progress,
                    )
                else:
                    crc=board.upload(data,progress,args.short)
                output(f"DDR_CRC_PASS address=0x{ADDRESS:08x} size={len(data)} CRC32={crc:08x}")
                if args.program:
                    board.program(data)
                    if args.boot_linux:
                        board.boot_linux(wait_login=args.wait_login)
                else:
                    output("DDR only; PL not changed. No NAND write commands sent.")
            elif args.action=="program":
                board.program(data)
                if args.boot_linux:
                    board.boot_linux(wait_login=args.wait_login)
            elif args.action=="boot-linux":
                board.boot_linux(wait_login=args.wait_login)
            else:
                output("UBOOT_PROBE_PASS")
        return 0
    except (OSError,ValueError,LoaderError,serial.SerialException,KeyboardInterrupt) as exc:
        output(f"STOP: {exc}. No further commands sent. Reopen UART and verify state; if still in loadb, Ctrl+C. Do not program partial data.")
        return 1
    finally:
        if log:
            log.close()

if __name__=="__main__":
    sys.exit(main())
