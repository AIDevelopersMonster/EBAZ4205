import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from ebaz_loader import Board, LoaderError, main
from ebaz_session import Session
from test_loader import Receiver, make_bit


DEFAULT_ENV = {
    "nandroot": "setenv bootargs 'console=ttyPS0,115200 root=/dev/mtdblock6 rootfstype=jffs2 noinitrd rw rootwait'",
    "kernel_load_address": "0x2080000",
    "kernel_size": "0x500000",
    "devicetree_load_address": "0x2000000",
    "devicetree_size": "0x20000",
}


class LinuxBootReceiver(Receiver):
    """U-Boot + NAND Linux handoff receiver model."""

    def __init__(
        self,
        *,
        done_bit=True,
        env=None,
        env_exit_ok=True,
        nandroot_ok=True,
        kernel_ok=True,
        kernel_exit_ok=True,
        dtb_ok=True,
        dtb_exit_ok=True,
        bootm_starts=True,
        post_boot_bytes=b"",
        retry=False,
        corrupt=False,
        program_ok=True,
    ):
        super().__init__(retry=retry, corrupt=corrupt, program_ok=program_ok)
        self.done_bit = done_bit
        self.env = dict(DEFAULT_ENV if env is None else env)
        self.env_exit_ok = env_exit_ok
        self.nandroot_ok = nandroot_ok
        self.kernel_ok = kernel_ok
        self.kernel_exit_ok = kernel_exit_ok
        self.dtb_ok = dtb_ok
        self.dtb_exit_ok = dtb_exit_ok
        self.bootm_starts = bootm_starts
        self.post_boot_bytes = post_boot_bytes
        self.last_exit = 0
        self.closed = False

    @property
    def in_waiting(self):
        return len(self.rx)

    def close(self):
        self.closed = True

    def write(self, w):
        if self.receiving:
            return super().write(w)
        cmd = w.decode().strip()
        self.commands.append(cmd)
        if cmd.startswith("loadb"):
            self.receiving = True
            self.rx.extend(
                b"\r\n## Ready for binary (kermit) download to 0x00100000 at 115200 bps...\r\n"
            )
            return len(w)
        if cmd == "bootm ${kernel_load_address} - ${devicetree_load_address}":
            if self.bootm_starts:
                self.rx.extend(
                    (
                        f"{cmd}\r\n"
                        "## Booting kernel from Legacy Image at 02080000 ...\r\n"
                        "   Image Name:   Linux-4.6.0-xilinx\r\n"
                        "   Verifying Checksum ... OK\r\n"
                        "## Flattened Device Tree blob at 02000000\r\n"
                        "   Loading Kernel Image ... OK\r\n"
                        "   Loading Device Tree to 0f2fe000, end 0f303b90 ... OK\r\n"
                        "Starting kernel ...\r\n"
                    ).encode()
                )
                self.rx.extend(self.post_boot_bytes)
            else:
                self.rx.extend(
                    f"{cmd}\r\nWrong Image Format for bootm command\r\nzynq-uboot> ".encode()
                )
            return len(w)

        body = ""
        if cmd == "version":
            body = "U-Boot 2015.07"
            self.last_exit = 0
        elif cmd.startswith("crc32"):
            import binascii
            body = f"crc32 for 00100000 ... 002fcc25 ==> {(binascii.crc32(self.image) ^ int(self.corrupt)):08x}"
            self.last_exit = 0
        elif cmd.startswith("fpga loadb"):
            self.last_exit = 0 if self.program_ok else 1
        elif cmd.startswith("md.l 0xf800700c"):
            body = "f800700c: 50021004" if self.done_bit else "f800700c: 50021000"
            self.last_exit = 0
        elif cmd.startswith("printenv "):
            lines = []
            missing = False
            for name in cmd.split()[1:]:
                if name in self.env:
                    lines.append(f"{name}={self.env[name]}")
                else:
                    lines.append(f'## Error: "{name}" not defined')
                    missing = True
            body = "\r\n".join(lines)
            self.last_exit = 0 if (self.env_exit_ok and not missing) else 1
        elif cmd == "run nandroot":
            self.last_exit = 0 if self.nandroot_ok else 1
        elif cmd == "nand read ${kernel_load_address} 0x300000 ${kernel_size}":
            body = "5242880 bytes read: OK" if self.kernel_ok else "0 bytes read: ERROR"
            self.last_exit = 0 if self.kernel_exit_ok else 1
        elif cmd == "nand read ${devicetree_load_address} 0x800000 ${devicetree_size}":
            body = "131072 bytes read: OK" if self.dtb_ok else "0 bytes read: ERROR"
            self.last_exit = 0 if self.dtb_exit_ok else 1
        elif cmd == "echo $?":
            body = str(self.last_exit)
        self.rx.extend(f"{cmd}\r\n{body}\r\nzynq-uboot> ".encode())
        return len(w)


class BootLinuxTests(unittest.TestCase):
    def test_boot_linux_happy_path_skips_factory_pl_and_never_writes_nand(self):
        r = LinuxBootReceiver()
        logs = []
        b = Board(r, logs.append)
        b.probe()
        b.boot_linux()
        self.assertIn("run nandroot", r.commands)
        self.assertIn("nand read ${kernel_load_address} 0x300000 ${kernel_size}", r.commands)
        self.assertIn("nand read ${devicetree_load_address} 0x800000 ${devicetree_size}", r.commands)
        self.assertIn("bootm ${kernel_load_address} - ${devicetree_load_address}", r.commands)
        # Never calls stock nandboot, fpga loadb, or any NAND write/erase/saveenv
        for forbidden in ("nandboot", "fpga loadb", "nand write", "nand erase", "saveenv"):
            self.assertFalse(any(forbidden in c for c in r.commands), (forbidden, r.commands))
        self.assertTrue(any("LINUX_BOOT_STARTED" in line for line in logs))

    def test_boot_linux_refuses_when_done_bit_not_set(self):
        r = LinuxBootReceiver(done_bit=False)
        with self.assertRaisesRegex(LoaderError, "PCFG_DONE"):
            Board(r, lambda _: None).boot_linux()
        self.assertFalse(any(c.startswith(("printenv", "nand ", "bootm")) for c in r.commands))

    def test_boot_linux_refuses_missing_env_var(self):
        env = dict(DEFAULT_ENV)
        del env["devicetree_load_address"]
        r = LinuxBootReceiver(env=env)
        with self.assertRaises(LoaderError):
            Board(r, lambda _: None).boot_linux()
        self.assertFalse(any(c.startswith(("run ", "nand ", "bootm")) for c in r.commands))

    def test_boot_linux_refuses_bad_env_value(self):
        env = dict(DEFAULT_ENV)
        env["kernel_size"] = "0x0"
        r = LinuxBootReceiver(env=env)
        with self.assertRaisesRegex(LoaderError, "Invalid U-Boot env value"):
            Board(r, lambda _: None).boot_linux()
        self.assertFalse(any(c.startswith(("run ", "nand ", "bootm")) for c in r.commands))

    def test_boot_linux_aborts_on_kernel_nand_read_error(self):
        r = LinuxBootReceiver(kernel_ok=False)
        with self.assertRaisesRegex(LoaderError, "Kernel NAND read"):
            Board(r, lambda _: None).boot_linux()
        self.assertFalse(any(c.startswith("bootm") for c in r.commands))

    def test_boot_linux_aborts_on_dtb_nand_read_exit_nonzero(self):
        r = LinuxBootReceiver(dtb_exit_ok=False)
        with self.assertRaisesRegex(LoaderError, "nand read devicetree"):
            Board(r, lambda _: None).boot_linux()
        self.assertFalse(any(c.startswith("bootm") for c in r.commands))

    def test_boot_linux_detects_bootm_returning_to_uboot(self):
        r = LinuxBootReceiver(bootm_starts=False)
        with self.assertRaisesRegex(LoaderError, "bootm returned to U-Boot"):
            Board(r, lambda _: None).boot_linux()

    def test_wait_linux_login_streams_large_kernel_log(self):
        big_log = (b"[    1.234567] kernel boot message line padding 0123456789abcdef\r\n" * 1200)
        r = LinuxBootReceiver(post_boot_bytes=big_log + b"\r\nzedboard-zynq7 login: ")
        logs = []
        b = Board(r, logs.append)
        b.boot_linux(wait_login=True, login_timeout=10)
        self.assertTrue(any("LINUX_LOGIN_PROMPT_DETECTED" in x for x in logs))

    def test_session_boot_linux_leaves_uboot_and_detects_login(self):
        r = LinuxBootReceiver(
            post_boot_bytes=b"[    0.000000] Booting Linux on physical CPU 0x0\r\nzedboard-zynq7 login: "
        )
        s = Session(opener=lambda _: r)
        s.auto_break.set()
        try:
            s.submit("connect", "COM4")
            while s.events.get(timeout=3) != ("done", "connect"):
                pass
            s.submit("boot_linux")
            seen_modes = []
            seen_done = False
            deadline = monotonic() + 5
            while monotonic() < deadline:
                k, v = s.events.get(timeout=2)
                if k == "error":
                    self.fail(f"Unexpected error: {v}")
                if k == "mode":
                    seen_modes.append(v)
                if (k, v) == ("done", "boot_linux"):
                    seen_done = True
                if seen_done and "linux-login" in seen_modes:
                    break
            self.assertTrue(seen_done)
            self.assertIn("linux-login", seen_modes)
            self.assertNotIn("uboot", seen_modes)
            # AutoBootDetector must be disarmed during Linux boot
            self.assertFalse(s.detector.armed)
        finally:
            s.submit("shutdown")
            s.thread.join(3)

    def test_session_deploy_full_one_click_workflow(self):
        r = LinuxBootReceiver(
            post_boot_bytes=b"[    0.000000] Booting Linux on physical CPU 0x0\r\nzedboard-zynq7 login: "
        )
        s = Session(opener=lambda _: r)
        try:
            with TemporaryDirectory() as td:
                p = Path(td) / "eth125.bit"
                p.write_bytes(make_bit())
                s.submit("connect", "COM4")
                while s.events.get(timeout=3) != ("done", "connect"):
                    pass
                s.submit("deploy", p)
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
                self.assertEqual(phases, ["upload", "program", "boot_linux"])
                self.assertIn("linux-login", modes)
                self.assertNotIn("uboot", modes)
                self.assertEqual(r.image, make_bit())
                self.assertTrue(any(c.startswith("loadb") for c in r.commands))
                self.assertTrue(any(c.startswith("fpga loadb") for c in r.commands))
                self.assertIn("bootm ${kernel_load_address} - ${devicetree_load_address}", r.commands)
        finally:
            s.submit("shutdown")
            s.thread.join(3)

    def test_session_deploy_stops_on_crc_failure_before_fpga_or_linux(self):
        r = LinuxBootReceiver(corrupt=True)
        s = Session(opener=lambda _: r)
        try:
            with TemporaryDirectory() as td:
                p = Path(td) / "eth125.bit"
                p.write_bytes(make_bit())
                s.submit("connect", "COM4")
                while s.events.get(timeout=3) != ("done", "connect"):
                    pass
                s.submit("deploy", p)
                errors = []
                while True:
                    k, v = s.events.get(timeout=3)
                    if k == "error":
                        errors.append(v)
                    if (k, v) == ("done", "deploy"):
                        break
                self.assertTrue(any("CRC mismatch" in e for e in errors))
                self.assertFalse(any(c.startswith(("fpga", "nand ", "bootm")) for c in r.commands))
        finally:
            s.submit("shutdown")
            s.thread.join(3)

    def test_session_deploy_stops_on_pcap_failure_before_linux(self):
        r = LinuxBootReceiver(program_ok=False)
        s = Session(opener=lambda _: r)
        try:
            with TemporaryDirectory() as td:
                p = Path(td) / "eth125.bit"
                p.write_bytes(make_bit())
                s.submit("connect", "COM4")
                while s.events.get(timeout=3) != ("done", "connect"):
                    pass
                s.submit("deploy", p)
                errors = []
                while True:
                    k, v = s.events.get(timeout=3)
                    if k == "error":
                        errors.append(v)
                    if (k, v) == ("done", "deploy"):
                        break
                self.assertTrue(any("exit status" in e for e in errors))
                self.assertFalse(any(c.startswith(("run ", "nand ", "bootm")) for c in r.commands))
        finally:
            s.submit("shutdown")
            s.thread.join(3)

    def test_session_deploy_rejects_non_bit_before_uart(self):
        r = LinuxBootReceiver()
        s = Session(opener=lambda _: r)
        try:
            with TemporaryDirectory() as td:
                p = Path(td) / "test.bin"
                p.write_bytes(b"1234")
                s.submit("connect", "COM4")
                while s.events.get(timeout=3) != ("done", "connect"):
                    pass
                s.submit("deploy", p)
                errors = []
                while True:
                    k, v = s.events.get(timeout=3)
                    if k == "error":
                        errors.append(v)
                    if (k, v) == ("done", "deploy"):
                        break
                self.assertTrue(any(".bit" in e for e in errors))
                self.assertEqual(r.commands, [])
        finally:
            s.submit("shutdown")
            s.thread.join(3)

    def test_cli_upload_program_boot_linux_and_validation(self):
        receiver = LinuxBootReceiver(
            post_boot_bytes=b"\r\nzedboard-zynq7 login: "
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
                p.write_bytes(make_bit())
                # Invalid: --boot-linux without --program on upload
                rc_bad = main(["upload", "--port", "COM4", "--at-uboot", "--boot-linux", str(p)])
                self.assertEqual(rc_bad, 1)
                self.assertEqual(receiver.commands, [])
                # Valid full pipeline via CLI
                rc_ok = main([
                    "upload", "--port", "COM4", "--at-uboot",
                    "--program", "--boot-linux", "--wait-login", str(p),
                ])
                self.assertEqual(rc_ok, 0)
                self.assertIn("bootm ${kernel_load_address} - ${devicetree_load_address}", receiver.commands)
                # Standalone boot-linux subcommand
                receiver.commands.clear()
                rc_boot = main(["boot-linux", "--port", "COM4", "--at-uboot"])
                self.assertEqual(rc_boot, 0)
                self.assertIn("bootm ${kernel_load_address} - ${devicetree_load_address}", receiver.commands)
        finally:
            for name, orig in saved.items():
                if orig is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = orig


    def test_session_deploy_cancel_before_upload_aborts_all(self):
        r = LinuxBootReceiver()
        s = Session(opener=lambda _: r)
        try:
            with TemporaryDirectory() as td:
                p = Path(td) / "eth125.bit"
                p.write_bytes(make_bit())
                s.submit("connect", "COM4")
                while s.events.get(timeout=3) != ("done", "connect"):
                    pass
                s.cancel.set()
                s.submit("deploy", p)
                errors = []
                while True:
                    k, v = s.events.get(timeout=3)
                    if k == "error":
                        errors.append(v)
                    if (k, v) == ("done", "deploy"):
                        break
                self.assertTrue(any("cancelled" in e.lower() for e in errors))
                self.assertEqual(r.commands, [])
        finally:
            s.submit("shutdown")
            s.thread.join(3)

if __name__ == "__main__":
    unittest.main()
