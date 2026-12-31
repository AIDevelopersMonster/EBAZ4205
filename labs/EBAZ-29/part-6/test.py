import unittest,check
class LogTest(unittest.TestCase):
    def setUp(self):
        lines=["MODE affinity","CHECK mask 0 allowed 0-1","CHECK mask 1 allowed 0","CHECK mask 2 allowed 1","N 230000"]
        for name,cpus in zip("idle seq auto same split".split(),["","0-1 0-1","0-1 0-1","0 0","1 0"]):
            lines.append("BEGIN "+name)
            lines.extend("OK "+cpu+" 11385000" for cpu in cpus.split())
            lines.append("ROW "+name+" 0 0 0 0 0 1 50 100 50 100")
        self.raw="\n".join(lines+["COMPLETE"])
    def test_synthetic(self): check.validate(self.raw)
    def test_reject(self):
        for s in ("COMPLETE","CHECK mask 1 allowed 0","OK 1 11385000","ROW auto"):
            with self.assertRaises(ValueError): check.validate(self.raw.replace(s,""))
if __name__=="__main__": unittest.main()
