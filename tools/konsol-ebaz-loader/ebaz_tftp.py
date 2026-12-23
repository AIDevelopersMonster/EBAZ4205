"""Read-only single-file TFTP server (RFC 1350 + blksize/tsize) for KonSol EBAZ Loader."""
import ipaddress
import re
import socket
import struct
import threading
import time

OP_RRQ = 1
OP_WRQ = 2
OP_DATA = 3
OP_ACK = 4
OP_ERROR = 5
OP_OACK = 6

ERR_NOT_FOUND = 1
ERR_ACCESS = 2
ERR_ILLEGAL = 4

DEFAULT_PORT = 69
DEFAULT_BLKSIZE = 512
MIN_BLKSIZE = 512
MAX_BLKSIZE = 1468


def is_valid_ipv4(value):
    try:
        ipaddress.IPv4Address(value.strip())
        return True
    except Exception:
        return False


def detect_local_ipv4s():
    """Return non-loopback local IPv4 addresses, preferring the primary LAN interface."""
    found = []

    def add(ip):
        if not ip or ip in found:
            return
        try:
            addr = ipaddress.IPv4Address(ip)
        except ValueError:
            return
        if addr.is_loopback or addr.is_link_local or addr.is_unspecified:
            return
        found.append(str(addr))

    # Determine outbound default-route IP without transmitting packets (UDP connect).
    for target in (("192.168.1.1", 80), ("10.0.0.1", 80), ("1.1.1.1", 80)):
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.connect(target)
            add(sock.getsockname()[0])
        except OSError:
            pass
        finally:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass

    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            add(info[4][0])
    except OSError:
        pass
    return found


def make_tftp_filename(name, external=False):
    """Return a U-Boot-safe ASCII TFTP filename (strict check for external servers)."""
    clean = str(name).strip()
    if external:
        if not clean or not re.fullmatch(r"[A-Za-z0-9._-]+", clean):
            raise ValueError(
                "Для внешнего TFTP-сервера имя файла должно быть ASCII без пробелов (A-Z, 0-9, ., _, -)"
            )
        return clean
    if clean and re.fullmatch(r"[A-Za-z0-9._-]+", clean):
        return clean
    return "ebaz_image.bit" if clean.lower().endswith(".bit") else "ebaz_image.bin"


def _error_packet(code, msg):
    return struct.pack("!HH", OP_ERROR, code) + msg.encode("ascii", "replace") + b"\x00"


def _parse_rrq(payload):
    parts = payload.split(b"\x00")
    if len(parts) < 3:
        return None, None, {}
    try:
        filename = parts[0].decode("ascii")
        mode = parts[1].decode("ascii").lower()
    except UnicodeDecodeError:
        return None, None, {}
    opts = {}
    rest = parts[2:]
    # Trailing empty string after final NUL
    if rest and rest[-1] == b"":
        rest = rest[:-1]
    for i in range(0, len(rest) - 1, 2):
        try:
            k = rest[i].decode("ascii").lower()
            v = rest[i + 1].decode("ascii")
        except UnicodeDecodeError:
            continue
        if k:
            opts[k] = v
    return filename, mode, opts


class MiniTftpServer:
    """In-memory read-only TFTP server exposing exactly one selected image."""

    def __init__(
        self,
        filename,
        data,
        bind_ip="0.0.0.0",
        port=DEFAULT_PORT,
        progress=None,
        log=None,
        cancelled=None,
        timeout=2.0,
        retries=6,
    ):
        self.filename = filename
        self.data = bytes(data)
        self.bind_ip = bind_ip or "0.0.0.0"
        self.port = int(port)
        self.progress = progress or (lambda n, total: None)
        self.log = log or (lambda _msg: None)
        self.cancelled = cancelled or (lambda: False)
        self.timeout = float(timeout)
        self.retries = int(retries)
        self._sock = None
        self._stop = threading.Event()
        self._thread = None
        self.actual_port = None
        self.transfers_completed = 0
        self.last_error = None
        self.client_addrs = []

    def start(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((self.bind_ip, self.port))
            sock.settimeout(0.2)
        except OSError as exc:
            sock.close()
            raise OSError(
                f"Не удалось запустить встроенный TFTP на {self.bind_ip}:{self.port}: {exc}"
            ) from exc
        self._sock = sock
        self.actual_port = sock.getsockname()[1]
        self._stop.clear()
        self._thread = threading.Thread(target=self._serve_loop, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()

    def _serve_loop(self):
        while not self._stop.is_set() and not self.cancelled():
            sock = self._sock
            if sock is None:
                break
            try:
                pkt, client = sock.recvfrom(2048)
            except socket.timeout:
                continue
            except OSError:
                break
            if len(pkt) < 2:
                continue
            opcode = struct.unpack("!H", pkt[:2])[0]
            if opcode == OP_WRQ:
                self._send_once(sock, client, _error_packet(ERR_ACCESS, "Read-only TFTP server"))
                continue
            if opcode != OP_RRQ:
                self._send_once(sock, client, _error_packet(ERR_ILLEGAL, "Unsupported opcode"))
                continue
            req_name, mode, opts = _parse_rrq(pkt[2:])
            if req_name is None or mode != "octet":
                self._send_once(sock, client, _error_packet(ERR_ILLEGAL, "Only octet mode supported"))
                continue
            normalized = req_name.lstrip("/")
            if "/" in normalized or "\\" in normalized or ".." in normalized or normalized.lower() != self.filename.lower():
                self._send_once(sock, client, _error_packet(ERR_NOT_FOUND, "File not found"))
                self.log(f"[TFTP] Отклонён запрос неизвестного файла: {req_name!r}")
                continue
            self.client_addrs.append(client)
            self._handle_rrq(client, opts)

    def _send_once(self, sock, addr, payload):
        try:
            sock.sendto(payload, addr)
        except OSError:
            pass

    def _handle_rrq(self, client, opts):
        tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            tx.bind((self.bind_ip, 0))
            blksize = DEFAULT_BLKSIZE
            xfer_timeout = self.timeout
            oack_pairs = []

            if "blksize" in opts:
                try:
                    req_bs = int(opts["blksize"])
                    if MIN_BLKSIZE <= req_bs <= MAX_BLKSIZE:
                        blksize = req_bs
                        oack_pairs.append(("blksize", str(blksize)))
                    elif req_bs > MAX_BLKSIZE:
                        blksize = MAX_BLKSIZE
                        oack_pairs.append(("blksize", str(blksize)))
                except ValueError:
                    pass

            if "tsize" in opts:
                oack_pairs.append(("tsize", str(len(self.data))))

            if "timeout" in opts:
                try:
                    req_to = int(opts["timeout"])
                    if 1 <= req_to <= 10:
                        xfer_timeout = float(req_to)
                        oack_pairs.append(("timeout", str(req_to)))
                except ValueError:
                    pass

            tx.settimeout(0.25)
            self.log(
                f"[TFTP] Клиент {client[0]}:{client[1]} запросил {self.filename} "
                f"({len(self.data)} B, blksize={blksize})"
            )

            if oack_pairs:
                oack = bytearray(struct.pack("!H", OP_OACK))
                for k, v in oack_pairs:
                    oack.extend(k.encode("ascii") + b"\x00" + v.encode("ascii") + b"\x00")
                if not self._send_and_wait_ack(tx, client, bytes(oack), 0, xfer_timeout):
                    return

            total = len(self.data)
            offset = 0
            block = 1
            while True:
                chunk = self.data[offset : offset + blksize]
                pkt = struct.pack("!HH", OP_DATA, block & 0xFFFF) + chunk
                if not self._send_and_wait_ack(tx, client, pkt, block & 0xFFFF, xfer_timeout):
                    return
                offset += len(chunk)
                self.progress(offset, total)
                if len(chunk) < blksize:
                    break
                block = (block + 1) & 0xFFFF
            self.transfers_completed += 1
            self.log(f"[TFTP] Передача завершена: {total} байт")
        except OSError as exc:
            self.last_error = str(exc)
            self.log(f"[TFTP] Сетевая ошибка: {exc}")
        finally:
            try:
                tx.close()
            except OSError:
                pass

    def _send_and_wait_ack(self, tx, client, packet_bytes, expected_block, xfer_timeout):
        for _attempt in range(self.retries + 1):
            if self._stop.is_set() or self.cancelled():
                self.last_error = "TFTP cancelled"
                return False
            tx.sendto(packet_bytes, client)
            deadline = time.monotonic() + xfer_timeout
            while time.monotonic() < deadline:
                if self._stop.is_set() or self.cancelled():
                    self.last_error = "TFTP cancelled"
                    return False
                try:
                    resp, peer = tx.recvfrom(512)
                except socket.timeout:
                    continue
                if peer != client or len(resp) < 4:
                    continue
                op, arg = struct.unpack("!HH", resp[:4])
                if op == OP_ACK and arg == expected_block:
                    return True
                if op == OP_ERROR:
                    msg = resp[4:].split(b"\x00", 1)[0].decode("ascii", "replace")
                    self.last_error = f"Client TFTP ERROR {arg}: {msg}"
                    self.log(f"[TFTP] {self.last_error}")
                    return False
                # Ignore duplicate ACKs for earlier blocks (Sorcerer's Apprentice protection).
        self.last_error = f"Timeout waiting for TFTP ACK block {expected_block}"
        self.log(f"[TFTP] {self.last_error}")
        return False
