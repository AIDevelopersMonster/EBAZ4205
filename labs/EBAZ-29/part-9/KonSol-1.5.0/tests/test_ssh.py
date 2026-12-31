import unittest,subprocess,tempfile
from pathlib import Path
from unittest.mock import patch
from ebaz_loader import LoaderError
import ebaz_ssh as s
import ebaz_axi as a

TOKEN="KS123"
DATA={"iomem":b"00000000-0fffffff : System RAM\n","dt":b"N|/\n","drivers":b"D|foo|UNBOUND\n"}
def framed(mode="RAM:/tmp"):
    chunks=[f"{TOKEN}|MODE|{mode}\n".encode()]
    for k,v in DATA.items():
        info=f"{s.posix_cksum(v)}|{len(v)}" if mode.startswith("RAM") else "-|-"
        chunks.extend([f"{TOKEN}|{k}|BEGIN|{info}\n".encode(),v,f"\n{TOKEN}|{k}|END\n".encode()])
    return b"".join(chunks)+f"{TOKEN}|DONE\n".encode()

class SSHTests(unittest.TestCase):
    def test_cksum(self):
        self.assertEqual(s.posix_cksum(b"abc"),1219131554)
        self.assertEqual(s.posix_cksum(b""),4294967295)
    def test_ram(self):
        snap=s.parse_capture(framed(),TOKEN)
        self.assertEqual(snap["ssh_transport"]["mode"],"RAM:/tmp")
        self.assertEqual(a.iomem(snap)[0][1],0x0fffffff)
        self.assertEqual(a.drivers(snap),[("foo","UNBOUND")])
    def test_direct(self):
        snap=s.parse_capture(framed("DIRECT"),TOKEN)
        self.assertEqual(snap["ssh_transport"]["mode"],"DIRECT")
        self.assertNotIn("posix_cksum",snap["ssh_transport"]["sections"]["dt"])
    def test_corrupt(self):
        with self.assertRaises(LoaderError):s.parse_capture(framed().replace(b"foo",b"bar"),TOKEN)
    def test_truncated(self):
        with self.assertRaises(LoaderError):s.parse_capture(framed()[:-5],TOKEN)
    def test_command_syntax(self):
        script=s.capture_script(TOKEN)
        self.assertEqual(subprocess.run(["sh","-n"],input=script.encode()).returncode,0)
        self.assertIn("/proc/mounts",script)
        self.assertIn("mktemp -d",script)
        self.assertNotIn("devmem",script)
        self.assertNotIn("nand write",script)
    def test_ssh_args(self):
        with tempfile.TemporaryDirectory() as d,patch.object(s.shutil,"which",return_value="ssh"):
            p=Path(d)/"key with spaces";p.touch()
            args=s.ssh_args("192.0.2.67","root",str(p))
            self.assertIn("StrictHostKeyChecking=yes",args)
            self.assertIn("IdentitiesOnly=yes",args)
            self.assertIn("PasswordAuthentication=no",args)
            self.assertIn(str(p),args)
            self.assertEqual(args[-1],"root@192.0.2.67")
            with self.assertRaises(LoaderError):s.ssh_args("-oProxyCommand=evil","root",str(p))
            with self.assertRaises(LoaderError):s.ssh_args("192.0.2.67","-bad",str(p))
    def test_argv_and_no_shell(self):
        with patch.object(s,"ssh_args",return_value=["ssh","root@192.0.2.67"]),patch.object(s.subprocess,"run",return_value=subprocess.CompletedProcess([],0,b"OK",b"")) as run:
            self.assertEqual(s.run("host","root","key","uname -a\n"),b"OK")
            self.assertEqual(run.call_args.args[0],["ssh","root@192.0.2.67","sh -s"])
            self.assertEqual(run.call_args.kwargs["input"],b"uname -a\n")
            self.assertNotIn("shell",run.call_args.kwargs)
