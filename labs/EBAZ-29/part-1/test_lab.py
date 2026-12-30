import subprocess, sys, tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
from capture import capture
from repeat import parse, sha

class Lab(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            script=Path(__file__).resolve().with_name('repeat.py')
            subprocess.run([sys.executable,str(script)],cwd=d,check=True)
            out=next(Path(d).glob('e29-*'))
            r=json.loads((out/'result.json').read_text())
            self.assertEqual((r['nodes'],r['properties']),(60,358))
            data=(out/'sample.dtb').read_bytes()
            with self.assertRaises(ValueError):
                parse(data[:-1])
            dest=out/'local.dtb'
            for payload,exception in [(data+b'junk',ValueError),(data,None),(data,FileExistsError)]:
                with patch('capture.subprocess.check_output',side_effect=[sha(data).encode(),payload]):
                    if exception:
                        with self.assertRaises(exception):
                            capture('board',dest)
                    else:
                        capture('board',dest)
            self.assertEqual(dest.read_bytes(),data)
            bad=out/'bad.json'
            bad.write_text('{"nodes":{}}')
            self.assertNotEqual(subprocess.run([sys.executable,str(script),'--snapshot',str(bad)],
                                cwd=d,stderr=subprocess.PIPE).returncode,0)

if __name__=='__main__':
    unittest.main()
