"""Offline regression on the published DTS excerpt, never run real devmem."""
import subprocess as sp
import tempfile, struct, unittest
from pathlib import Path
from check import check, parse, ref, expected

class Replay(unittest.TestCase):
    def test_collector(self):
        node=Path("boot.dts").read_text().split("cache-controller@f8f02000 {")[1].split("};")[0]
        with tempfile.TemporaryDirectory() as td:
            for prop in node.strip().split(";"):
                if not prop.strip():
                    continue
                key,_,v=prop.strip().partition(" = ")
                if not v:
                    raw=b""
                elif v.startswith('"'):
                    raw=v.strip('"').encode()+b"\0"
                else:
                    raw=b"".join(struct.pack(">I",int(n,0)) for n in v[1:-1].split())
                (Path(td)/key).write_bytes(raw)
            script=Path("collect.sh").read_text().replace("/sys/firmware/devicetree/base/amba/cache-controller@f8f02000",td)
            self.assertNotIn("/sys/",script)
            mock='devmem() { test "$#" = 2 && test "$2" = 32 || return 3\ncase "$1" in\n'
            for k,v in ref["mmio32"].items():
                mock+=k+") echo "+v+" ;;\n"
            mock+='*) return 4 ;; esac\n}\n'
            def run(prefix,*args):
                return sp.run(["sh","-c",prefix+script,"mock",*args],capture_output=True,text=True)
            plain=run(mock)
            self.assertEqual(parse(plain.stdout.splitlines()),ref["dt_hex"])
            full=run(mock,"--registers")
            self.assertEqual(full.returncode,0)
            self.assertEqual(parse(full.stdout.splitlines()),expected)
            fail=run("devmem() { return 9; }\n","--registers")
            self.assertNotEqual(fail.returncode,0)
            self.assertEqual(fail.stdout,plain.stdout)
            (Path(td)/"reg").write_bytes(b"")
            self.assertNotEqual(run(mock,"--registers").returncode,0)

    def test_diff(self):
        self.assertEqual(check(expected),[])
        self.assertIn("data latency mismatch",check({**expected,"0xF8F0210C":"0x00000111"}))
        self.assertIn("cache-unified",check({k:v for k,v in expected.items() if k!="cache-unified"}))
        with self.assertRaises(ValueError):
            parse(["reg=00","reg=00"])

    def test_sets(self):
        rows=sp.check_output(["sh","addresses.sh"],text=True).splitlines()
        self.assertEqual(len(rows),10)
        for i,row in enumerate(rows):
            self.assertEqual(row,f"ADDR=0x{0x01234560+65536*i:08X} TAG=0x{291+i:04X} SET=555 OFFSET=0")

if __name__=="__main__":
    unittest.main()
