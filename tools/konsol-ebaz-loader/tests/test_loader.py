import binascii
import unittest
from ebaz_loader import Board, Kermit, LoaderError, inspect_bit, packet

def check1(x):
    s=sum(x)
    return 32+((s+(s//64)%4)%64)

def parse(w):
    assert w[0]==1 and w[-1]==13 and w[-2]==check1(w[1:-2])
    s=w[2]-32
    kind=chr(w[3])
    if w[1]==32:
        assert w[6]==check1(w[1:6])
        assert (w[4]-32)*95+w[5]-32==len(w)-8
        data=w[7:-2]
    else:
        assert w[1]-32==len(w)-3
        data=w[4:-2]
    assert all(x>=32 for x in data)
    return s,kind,data

def decode(q):
    result=bytearray()
    it=iter(q)
    for x in it:
        if x==35:
            x=next(it)
            if x&0x60==0x40:
                x &= ~0x40
            elif x&127==63:
                x |= 64
        result.append(x)
    return result

def make_bit():
    b=bytes.fromhex("00090ff00ff00ff00ff0000001")
    for tag,val in zip(b"abcd",[b"test\0",b"7z010clg400\0",b"2026/12/20\0",b"12:00:00\0"]):
        b+=bytes([tag])+len(val).to_bytes(2,"big")+val
    return b+b"e"+(4).to_bytes(4,"big")+b"ABCD"

class Receiver:
    """Independent model of the relevant U-Boot receiver behavior."""
    def __init__(self, retry=True, corrupt=False, short=False, program_ok=True):
        self.rx=bytearray()
        self.image=bytearray()
        self.commands=[]
        self.receiving=False
        self.last_seq=None
        self.nak=retry
        self.corrupt=corrupt
        self.short=short
        self.program_ok=program_ok
        self.maxdata=0
        self.kinds=[]
    def read(self,n):
        result=self.rx[:n]
        del self.rx[:n]
        return bytes(result)
    def flush(self): pass
    def write(self,w):
        if self.receiving:
            seq,kind,content=parse(w)
            self.kinds.append(kind)
            if kind=="D":
                self.maxdata=max(self.maxdata,len(content))
                if self.nak:
                    self.nak=False
                    self.rx.extend(packet(seq,b"N"))
                    return len(w)
                if seq!=self.last_seq:
                    self.image.extend(decode(content))
            self.last_seq=seq
            if kind=="S":
                params=b"~! @-#N1N"+bytes([34,32,126,126])
                if self.short: params=params[:9]
                self.rx.extend(packet(seq,b"Y",params))
            else:
                self.rx.extend(packet(seq,b"Y"))
            if kind=="B":
                self.receiving=False
                self.rx.extend(f"\r\n## Total Size      = 0x{len(self.image):08x} = {len(self.image)} Bytes\r\n## Start Addr      = 0x00100000\r\nzynq-uboot> ".encode())
            return len(w)
        cmd=w.decode().strip()
        self.commands.append(cmd)
        if cmd.startswith("loadb"):
            self.receiving=True
            self.rx.extend(b"\r\n## Ready for binary (kermit) download to 0x00100000 at 115200 bps...\r\n")
        else:
            body=""
            if cmd=="version": body="U-Boot 2015.07"
            if cmd.startswith("crc32"):
                body=f"crc32 for 00100000 ... 002fcc25 ==> {(binascii.crc32(self.image) ^ int(self.corrupt)):08x}"
            if cmd=="echo $?": body="0" if self.program_ok else "1"
            if cmd.startswith("md.l"): body="f800700c: 50021004"
            self.rx.extend(f"{cmd}\r\n{body}\r\nzynq-uboot> ".encode())
        return len(w)

class Tests(unittest.TestCase):
    def test_long_all_bytes_and_wrap(self):
        r=Receiver()
        b=Board(r,lambda _:None)
        data=bytes(range(256))*300
        b.probe()
        self.assertEqual(b.upload(data),binascii.crc32(data))
        self.assertEqual(r.image,data)
        self.assertGreater(r.maxdata,91)
        self.assertEqual(r.kinds.count("S"),1)
        self.assertGreater(r.kinds.count("D"),64)
        self.assertFalse(any(c.startswith("fpga") for c in r.commands))

    def test_short_fallback(self):
        r=Receiver(short=True)
        data=bytes(range(256))*5
        Board(r,lambda _:None).upload(data)
        self.assertEqual(r.image,data)
        self.assertLessEqual(r.maxdata,91)

    def test_explicit_short(self):
        r=Receiver()
        data=bytes(range(256))*5
        Board(r,lambda _:None).upload(data,short=True)
        self.assertEqual(r.image,data)
        self.assertLessEqual(r.maxdata,91)

    def test_crc_failure(self):
        r=Receiver(corrupt=True)
        with self.assertRaisesRegex(LoaderError,"CRC mismatch"):
            Board(r,lambda _:None).upload(b"test")
        self.assertFalse(any(c.startswith("fpga") for c in r.commands))

    def test_bit_validation(self):
        data=make_bit()
        self.assertEqual(inspect_bit(data)["b"],"7z010clg400")
        for bad in (data[:-1], data.replace(b"7z010",b"7z020")):
            with self.assertRaises(LoaderError):
                inspect_bit(bad)

    def test_program_success(self):
        r=Receiver()
        b=Board(r,lambda _:None)
        data=make_bit()
        b.upload(data)
        b.program(data)
        self.assertIn("echo $?",r.commands)

    def test_program_failure(self):
        r=Receiver(program_ok=False)
        r.image.extend(make_bit())
        b=Board(r,lambda _:None)
        with self.assertRaisesRegex(LoaderError,"exit status"):
            b.program(make_bit())
        self.assertFalse(any(c.startswith("md.l") for c in r.commands))

    def test_oversize(self):
        r=Receiver()
        with self.assertRaises(LoaderError):
            Board(r,lambda _:None).upload(b"x"*(0x300000+1))
        self.assertEqual(r.commands,[])

if __name__=="__main__":
    unittest.main()
