import binascii
import socket
import struct
import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
from unittest.mock import patch

from ebaz_loader import Board, LoaderError, main
from ebaz_session import PromptDetector, Session, TerminalFilter
from ebaz_tftp import (
    MiniTftpServer,
    OP_ACK,
    OP_DATA,
    OP_ERROR,
    OP_OACK,
    OP_RRQ,
    OP_WRQ,
    is_valid_ipv4,
    make_tftp_filename,
)
from test_boot_linux import LinuxBootReceiver
from test_loader import make_bit


def tftp_client_download(port, filename, *, blksize=None, tsize=False, drop_first_data=False):
    """Independent minimal RFC 1350 / RFC 2347-2349 UDP client for loopback tests."""
    cli = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    cli.settimeout(3.0)
    try:
        rrq = bytearray(struct.pack("!H", OP_RRQ))
        rrq.extend(filename.encode("ascii") + b"\x00octet\x00")
        if blksize is not None:
            rrq.extend(b"blksize\x00" + str(blksize).encode("ascii") + b"\x00")
        if tsize:
            rrq.extend(b"tsize\x000\x00")
        cli.sendto(bytes(rrq), ("127.0.0.1", port))

        out = bytearray()
        expected_blk = 1
        negotiated_blksize = 512
        negotiated_tsize = None
        server_tid = None
        dropped_once = False

        while True:
            pkt, peer = cli.recvfrom(2048)
            if server_tid is None:
                server_tid = peer
            op = struct.unpack("!H", pkt[:2])[0]
            if op == OP_OACK:
                parts = pkt[2:].split(b"\x00")
                if parts and parts[-1] == b"":
                    parts = parts[:-1]
                opts = {parts[i].decode().lower(): parts[i + 1].decode() for i in range(0, len(parts) - 1, 2)}
                if "blksize" in opts:
                    negotiated_blksize = int(opts["blksize"])
                if "tsize" in opts:
                    negotiated_tsize = int(opts["tsize"])
                cli.sendto(struct.pack("!HH", OP_ACK, 0), server_tid)
                continue
            if op == OP_DATA:
                blk = struct.unpack("!H", pkt[2:4])[0]
                payload = pkt[4:]
                if drop_first_data and not dropped_once and blk == 1:
                    dropped_once = True
                    # Simulate lost DATA(1) packet; server must retransmit
                    continue
                if blk == expected_blk:
                    out.extend(payload)
                    cli.sendto(struct.pack("!HH", OP_ACK, blk), server_tid)
                    expected_blk = (expected_blk + 1) & 0xFFFF
                    if len(payload) < negotiated_blksize:
                        break
                else:
                    cli.sendto(struct.pack("!HH", OP_ACK, blk), server_tid)
            elif op == OP_ERROR:
                code = struct.unpack("!H", pkt[2:4])[0]
                msg = pkt[4:].split(b"\x00", 1)[0].decode("ascii", "replace")
                raise RuntimeError(f"TFTP ERROR {code}: {msg}")
            else:
                raise RuntimeError(f"Unexpected opcode {op}")
        return bytes(out), negotiated_blksize, negotiated_tsize
    finally:
        cli.close()


class TftpUbootReceiver(LinuxBootReceiver):
    """U-Boot receiver model supporting dhcp, setenv, ping, and tftpboot."""

    def __init__(
        self,
        *,
        tftp_payload=b"",
        dhcp_ok=True,
        ping_ok=True,
        tftp_ok=True,
        tftp_reported_size=None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.tftp_payload = bytes(tftp_payload)
        self.dhcp_ok = dhcp_ok
        self.ping_ok = ping_ok
        self.tftp_ok = tftp_ok
        self.tftp_reported_size = tftp_reported_size
        self.vars = {}

    def write(self, w):
        if self.receiving:
            return super().write(w)
        cmd = w.decode("ascii", "replace").strip()
        if cmd.startswith("setenv "):
            self.commands.append(cmd)
            parts = cmd.split(None, 2)
            if len(parts) == 3:
                self.vars[parts[1]] = parts[2]
            self.last_exit = 0
            self.rx.extend(f"{cmd}\r\nzynq-uboot> ".encode())
            return len(w)
        if cmd == "dhcp":
            self.commands.append(cmd)
            # Simulate router DHCP setting a different serverip to verify setenv serverip runs AFTER dhcp
            self.vars["serverip"] = "192.168.1.1"
            self.vars["ipaddr"] = "192.168.1.77"
            if self.dhcp_ok:
                body = "DHCP client bound to address 192.168.1.77 (120 ms)"
                self.last_exit = 0
            else:
                body = "Retry count exceeded; starting again"
                self.last_exit = 1
            self.rx.extend(f"{cmd}\r\n{body}\r\nzynq-uboot> ".encode())
            return len(w)
        if cmd.startswith("ping "):
            self.commands.append(cmd)
            target = cmd.split()[1]
            if self.ping_ok:
                body = f"Using Gem.e000b000 device\r\nhost {target} is alive"
                self.last_exit = 0
            else:
                body = f"ping failed; host {target} is not alive"
                self.last_exit = 1
            self.rx.extend(f"{cmd}\r\n{body}\r\nzynq-uboot> ".encode())
            return len(w)
        if cmd.startswith("tftpboot "):
            self.commands.append(cmd)
            if self.tftp_ok:
                self.image = bytearray(self.tftp_payload)
                rep_len = len(self.tftp_payload) if self.tftp_reported_size is None else self.tftp_reported_size
                body = (
                    "Using Gem.e000b000 device\r\n"
                    f"TFTP from server {self.vars.get('serverip', '?')}; our IP address is {self.vars.get('ipaddr', '?')}\r\n"
                    "Loading: ####\r\n"
                    "done\r\n"
                    f"Bytes transferred = {rep_len} ({rep_len:x} hex)"
                )
                self.last_exit = 0
            else:
                body = "T T T T\r\nRetry count exceeded; starting again"
                self.last_exit = 1
            self.rx.extend(f"{cmd}\r\n{body}\r\nzynq-uboot> ".encode())
            return len(w)
        return super().write(w)


def _wait_completed(srv, expected=1, timeout=1.0):
    deadline = monotonic() + timeout
    while srv.transfers_completed < expected and monotonic() < deadline:
        sleep(0.01)
    return srv.transfers_completed


class MiniTftpServerTests(unittest.TestCase):
    def test_classic_512b_exact_multiple_and_progress(self):
        payload = bytes(range(256)) * 6  # 1536 bytes = 3 * 512 (requires trailing 0-byte DATA packet)
        ticks = []
        with MiniTftpServer("eth125.bit", payload, bind_ip="127.0.0.1", port=0, progress=lambda n, t: ticks.append((n, t))) as srv:
            got, bs, ts = tftp_client_download(srv.actual_port, "eth125.bit")
            self.assertEqual(got, payload)
            self.assertEqual(bs, 512)
            self.assertIsNone(ts)
            self.assertEqual(_wait_completed(srv, 1), 1)
            self.assertEqual(ticks[-1], (len(payload), len(payload)))

    def test_oack_blksize_1468_tsize_and_retransmit_on_drop(self):
        payload = (bytes(range(256)) * 20) + b"TAIL"
        with MiniTftpServer("eth125.bit", payload, bind_ip="127.0.0.1", port=0, timeout=0.25) as srv:
            got, bs, ts = tftp_client_download(
                srv.actual_port,
                "eth125.bit",
                blksize=1468,
                tsize=True,
                drop_first_data=True,
            )
            self.assertEqual(got, payload)
            self.assertEqual(bs, 1468)
            self.assertEqual(ts, len(payload))
            self.assertEqual(_wait_completed(srv, 1), 1)

    def test_rejects_wrq_and_unknown_or_traversal_filenames(self):
        with MiniTftpServer("eth125.bit", b"ABCD", bind_ip="127.0.0.1", port=0) as srv:
            cli = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            cli.settimeout(2.0)
            try:
                # WRQ -> ERR_ACCESS (2)
                cli.sendto(struct.pack("!H", OP_WRQ) + b"eth125.bit\x00octet\x00", ("127.0.0.1", srv.actual_port))
                resp, _ = cli.recvfrom(512)
                self.assertEqual(struct.unpack("!HH", resp[:4]), (OP_ERROR, 2))

                # Wrong / traversal filename -> ERR_NOT_FOUND (1)
                for bad in (b"other.bit", b"../eth125.bit", b"sub/eth125.bit"):
                    cli.sendto(struct.pack("!H", OP_RRQ) + bad + b"\x00octet\x00", ("127.0.0.1", srv.actual_port))
                    resp, _ = cli.recvfrom(512)
                    self.assertEqual(struct.unpack("!HH", resp[:4]), (OP_ERROR, 1))
            finally:
                cli.close()

    def test_helpers_validation(self):
        self.assertTrue(is_valid_ipv4("192.168.1.79"))
        self.assertFalse(is_valid_ipv4("999.1.1.1"))
        self.assertFalse(is_valid_ipv4(""))
        self.assertEqual(make_tftp_filename("eth125.bit", external=True), "eth125.bit")
        self.assertEqual(make_tftp_filename("мой файл.bit", external=False), "ebaz_image.bit")
        with self.assertRaises(ValueError):
            make_tftp_filename("has space.bit", external=True)


class BoardAndSessionTftpTests(unittest.TestCase):
    def test_tftp_sets_serverip_after_dhcp_and_verifies_crc(self):
        bit = make_bit()
        r = TftpUbootReceiver(tftp_payload=bit)
        b = Board(r, lambda _: None)
        b.probe()
        crc = b.upload_tftp(bit, "eth125.bit", "192.168.1.79", builtin_server=False)
        self.assertEqual(crc, binascii.crc32(bit) & 0xFFFFFFFF)
        # Critical U-Boot safety invariant: serverip MUST be set AFTER dhcp
        self.assertLess(r.commands.index("dhcp"), r.commands.index("setenv serverip 192.168.1.79"))
        self.assertEqual(r.vars["serverip"], "192.168.1.79")
        self.assertIn("tftpboot 0x00100000 eth125.bit", r.commands)
        # Never writes NAND or saves env
        for forbidden in ("saveenv", "nand write", "nand erase", "loadb"):
            self.assertFalse(any(forbidden in c for c in r.commands), (forbidden, r.commands))

    def test_tftp_refuses_when_pl_not_configured(self):
        bit = make_bit()
        r = TftpUbootReceiver(tftp_payload=bit, done_bit=False)
        with self.assertRaisesRegex(LoaderError, "PCFG_DONE=0"):
            Board(r, lambda _: None).upload_tftp(bit, "eth125.bit", "192.168.1.79", builtin_server=False)
        self.assertFalse(any(c.startswith(("dhcp", "tftpboot", "setenv")) for c in r.commands))

    def test_tftp_aborts_on_size_mismatch_or_crc_mismatch(self):
        bit = make_bit()
        r_bad_sz = TftpUbootReceiver(tftp_payload=bit, tftp_reported_size=len(bit) - 1)
        with self.assertRaisesRegex(LoaderError, "размер"):
            Board(r_bad_sz, lambda _: None).upload_tftp(bit, "eth125.bit", "192.168.1.79", builtin_server=False)

        r_bad_crc = TftpUbootReceiver(tftp_payload=bit, corrupt=True)
        with self.assertRaisesRegex(LoaderError, "CRC mismatch"):
            Board(r_bad_crc, lambda _: None).upload_tftp(bit, "eth125.bit", "192.168.1.79", builtin_server=False)

    def test_check_network_happy_and_ping_fail(self):
        r = TftpUbootReceiver(ping_ok=True)
        b = Board(r, lambda _: None)
        self.assertEqual(b.check_network("192.168.1.79", use_dhcp=True), "192.168.1.79")
        self.assertIn("ping 192.168.1.79", r.commands)

        r_fail = TftpUbootReceiver(ping_ok=False)
        with self.assertRaisesRegex(LoaderError, "ping"):
            Board(r_fail, lambda _: None).check_network("192.168.1.79", use_dhcp=False, board_ip="192.168.1.77")
        self.assertIn("setenv ipaddr 192.168.1.77", r_fail.commands)

    def test_session_deploy_over_tftp_with_mocked_builtin_server(self):
        bit = make_bit()
        r = TftpUbootReceiver(
            tftp_payload=bit,
            post_boot_bytes=b"\r\nzedboard-zynq7 login: ",
        )
        started = []

        class DummyServer:
            def __init__(self, filename, data, **kwargs):
                self.filename = filename
                self.data = data
                self.transfers_completed = 1
                self.progress = kwargs.get("progress")
            def start(self):
                started.append(self.filename)
                if self.progress:
                    self.progress(len(self.data), len(self.data))
                return self
            def stop(self):
                pass

        s = Session(opener=lambda _: r)
        try:
            with patch("ebaz_loader.MiniTftpServer", DummyServer):
                with TemporaryDirectory() as td:
                    p = Path(td) / "eth125.bit"
                    p.write_bytes(bit)
                    s.submit("connect", "COM4")
                    while s.events.get(timeout=3) != ("done", "connect"):
                        pass
                    cfg = {
                        "transport": "tftp",
                        "serverip": "192.168.1.79",
                        "port": 69,
                        "builtin": True,
                        "use_dhcp": True,
                        "board_ip": "",
                    }
                    s.submit("deploy", p, cfg)
                    phases = []
                    modes = []
                    done = False
                    deadline = monotonic() + 5
                    while monotonic() < deadline:
                        k, v = s.events.get(timeout=2)
                        if k == "error":
                            self.fail(f"Unexpected error: {v}")
                        if k == "phase":
                            phases.append(v)
                        if k == "mode":
                            modes.append(v)
                        if (k, v) == ("done", "deploy"):
                            done = True
                        if done and "linux-login" in modes:
                            break
                    self.assertTrue(done)
                    self.assertEqual(started, ["eth125.bit"])
                    self.assertEqual(phases, ["upload_tftp", "program", "boot_linux"])
                    self.assertIn("linux-login", modes)
                    self.assertIn("tftpboot 0x00100000 eth125.bit", r.commands)
                    self.assertIn("bootm ${kernel_load_address} - ${devicetree_load_address}", r.commands)
        finally:
            s.submit("shutdown")
            s.thread.join(3)

    def test_cli_tftp_upload_program_boot_linux(self):
        bit = make_bit()
        receiver = TftpUbootReceiver(
            tftp_payload=bit,
            post_boot_bytes=b"\r\nzedboard-zynq7 login: ",
        )

        class FakeSerial:
            def __init__(self, *args, **kwargs):
                self.rts = False
                self.dtr = False
                self.port = None
            def __enter__(self):
                return self
            def __exit__(self, *exc):
                receiver.close()
            def read(self, n):
                return receiver.read(n)
            def write(self, w):
                return receiver.write(w)
            def flush(self):
                return receiver.flush()

        fake_serial_mod = types.ModuleType("serial")
        fake_serial_mod.Serial = FakeSerial
        fake_serial_mod.SerialException = RuntimeError
        fake_tools_mod = types.ModuleType("serial.tools")
        fake_lp_mod = types.ModuleType("serial.tools.list_ports")
        fake_lp_mod.comports = lambda: []
        fake_tools_mod.list_ports = fake_lp_mod

        saved = {
            name: sys.modules.get(name)
            for name in ("serial", "serial.tools", "serial.tools.list_ports")
        }
        sys.modules["serial"] = fake_serial_mod
        sys.modules["serial.tools"] = fake_tools_mod
        sys.modules["serial.tools.list_ports"] = fake_lp_mod
        try:
            with TemporaryDirectory() as td:
                p = Path(td) / "eth125.bit"
                p.write_bytes(bit)
                rc = main([
                    "upload", "--port", "COM4", "--at-uboot",
                    "--transport", "tftp", "--serverip", "192.168.1.79", "--external-tftp",
                    "--program", "--boot-linux", "--wait-login", str(p),
                ])
                self.assertEqual(rc, 0)
                self.assertIn("tftpboot 0x00100000 eth125.bit", receiver.commands)
                self.assertIn("bootm ${kernel_load_address} - ${devicetree_load_address}", receiver.commands)
        finally:
            for name, orig in saved.items():
                if orig is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = orig


class Vt100ResizeTests(unittest.TestCase):
    REAL_PROBE = b"\x1b7\x1b[r\x1b[999;999H\x1b[6nroot@zedboard-zynq7:~# "

    def test_terminal_filter_at_every_fragment_offset(self):
        for i in range(len(self.REAL_PROBE) + 1):
            tf = TerminalFilter()
            c1, q1 = tf.feed(self.REAL_PROBE[:i])
            c2, q2 = tf.feed(self.REAL_PROBE[i:])
            self.assertEqual(c1 + c2, b"root@zedboard-zynq7:~# ", i)
            self.assertEqual(q1 + q2, 1, i)
            # PromptDetector immediately recognizes root prompt after stripping ESC sequences
            pd = PromptDetector()
            modes = [pd.feed(c1), pd.feed(c2)]
            self.assertIn("linux-root", modes, i)

    def test_terminal_filter_strips_restore_cursor_and_colors(self):
        tf = TerminalFilter()
        clean, q = tf.feed(b"\x1b8\x1b[0;32mOK\x1b[0m\r\n")
        self.assertEqual(clean, b"OK\r\n")
        self.assertEqual(q, 0)

    def test_session_auto_resize_replies_and_detects_root_prompt(self):
        class FakePort:
            def __init__(self):
                self.rx = bytearray()
                self.writes = []
                self.replied = Event()
            @property
            def in_waiting(self):
                return len(self.rx)
            def read(self, n):
                b = bytes(self.rx[:n])
                del self.rx[:n]
                return b
            def write(self, data):
                self.writes.append(data)
                self.replied.set()
                return len(data)
            def flush(self):
                pass
            def close(self):
                pass

        p = FakePort()
        s = Session(opener=lambda _: p)
        try:
            s.auto_resize.set()
            s.set_terminal_size(34, 112)
            s.submit("connect", "COM4")
            while s.events.get(timeout=2) != ("done", "connect"):
                pass
            p.rx.extend(self.REAL_PROBE)
            self.assertTrue(p.replied.wait(2))
            self.assertEqual(p.writes, [b"\x1b[34;112R"])
            seen_mode = None
            seen_raw = bytearray()
            deadline = monotonic() + 2
            while monotonic() < deadline:
                k, v = s.events.get(timeout=1)
                if k == "raw":
                    seen_raw.extend(v)
                elif k == "mode":
                    seen_mode = v
                if seen_mode == "linux-root" and seen_raw:
                    break
            self.assertEqual(seen_mode, "linux-root")
            self.assertNotIn(b"\x1b", seen_raw)
            self.assertIn(b"root@zedboard-zynq7:~#", seen_raw)
        finally:
            s.submit("shutdown")
            s.thread.join(2)

    def test_session_auto_resize_disabled_sends_nothing(self):
        class FakePort:
            def __init__(self):
                self.rx = bytearray()
                self.writes = []
            @property
            def in_waiting(self):
                return len(self.rx)
            def read(self, n):
                b = bytes(self.rx[:n])
                del self.rx[:n]
                return b
            def write(self, data):
                self.writes.append(data)
                return len(data)
            def flush(self):
                pass
            def close(self):
                pass

        p = FakePort()
        s = Session(opener=lambda _: p)
        try:
            s.auto_resize.clear()
            s.submit("connect", "COM4")
            while s.events.get(timeout=2) != ("done", "connect"):
                pass
            p.rx.extend(self.REAL_PROBE)
            while True:
                k, v = s.events.get(timeout=2)
                if k == "mode" and v == "linux-root":
                    break
            self.assertEqual(p.writes, [])
        finally:
            s.submit("shutdown")
            s.thread.join(2)


if __name__ == "__main__":
    unittest.main()
