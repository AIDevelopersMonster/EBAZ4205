import unittest,binascii
from unittest.mock import Mock,patch
from test_boot_linux import DEFAULT_ENV
import ebaz_ddr as m
from ebaz_loader import Board,LoaderError
class DDR(unittest.TestCase):
    def setUp(self):
        self.b=b=Mock()
        self.net=dict(serverip='192.168.1.65',port=69,builtin=True,use_dhcp=False,board_ip='192.168.1.67')
        b.check_linux_boot_env.return_value=DEFAULT_ENV.copy()
        self.blob=m.d.binary(*m.d.load(m.d.SAMPLE)[0])
        b.upload_tftp.return_value=binascii.crc32(self.blob)
        b.command.return_value=b"f800700c: 5802100f\nDevice name: 7z010\nDevice Size: 2083740 bytes\nipaddr=192.168.0.115\nserverip=192.168.0.104\n5242880 bytes read: OK"
        b.wait.return_value=b'Starting kernel ...'
    def go(self,start=True):
        return m.run(self.b,self.blob,self.net,start)
    def test_video(self):
        n,r,c=m.tree(self.blob)
        n['/']['model']=b'Video 2\x00'.hex()
        self.blob=m.d.binary(n,r,c)
        self.b.upload_tftp.return_value=binascii.crc32(self.blob)
        self.assertTrue(self.go())
        self.assertEqual(self.blob,self.b.upload_tftp.call_args.args[0])
    def test_preserve(self):
        self.assertEqual(self.blob,m.prepare(self.blob))
        n,r,c=m.tree(self.blob)
        n[m.ETH][m.MAC]='020000000002'
        n['/']['model']=b'Original\x00'.hex()
        source=m.d.binary(n,r,c)
        out=m.prepare(self.blob,source,True)
        n,r,c=m.tree(self.blob)
        n[m.ETH][m.MAC]='020000000002'
        self.assertEqual(m.tree(out),(n,[],c))
    def test_bad_reference(self):
        n,r,c=m.tree(self.blob)
        n['/pmu']['interrupt-parent']='deadbeef'
        self.blob=m.d.binary(n,r,c)
        self.assertRaises(ValueError,self.go)
        self.b.probe.assert_not_called()
    def test_stage(self):
        self.assertFalse(self.go(False))
        self.b.port.write.assert_not_called()
        self.assertEqual(len(self.b.command.call_args_list),1)
    def test_start(self):
        self.assertTrue(self.go())
        self.assertEqual([c.args[0] for c in self.b.command.call_args_list[3:]],['setenv autostart no','run nandroot','nand read 0x02080000 0x300000 0x500000'])
        self.b.port.write.assert_called_once_with(b'bootm 0x02080000 - 0x02000000\r')
    def test_bad_crc(self):
        self.b.upload_tftp.return_value=0
        self.assertRaises(LoaderError,self.go)
        self.b.port.write.assert_not_called()
    def test_bad_env(self):
        self.b.check_linux_boot_env.return_value['kernel_size']='1'
        self.assertRaises(LoaderError,self.go)
        self.b.upload_tftp.assert_not_called()
    def test_address(self):
        self.b.command.return_value=b'==> d87f7e0c'
        Board.verify_ddr(self.b,b'test',dtb=True)
        self.b.command.assert_called_once_with('crc32 0x02000000 0x4')
    def test_read_only(self):
        self.assertIn('проверьте сеть',m.preflight(self.b,self.net))
        self.assertEqual([c.args[0] for c in self.b.command.call_args_list],['md.l 0xf800700c 1','fpga info 0','printenv ipaddr serverip'])
        self.b.check_linux_boot_env.assert_called_once()
        self.b.upload_tftp.assert_not_called()
    def test_no_done(self):
        self.b.command.return_value=self.b.command.return_value.replace(b'5802100f',b'5802100b')
        self.assertRaises(LoaderError,self.go)
        self.b.upload_tftp.assert_not_called()
    def test_ip_match(self):
        self.net.update(serverip='192.168.0.104',board_ip='192.168.0.115')
        self.assertIn('IP совпадают',m.preflight(self.b,self.net))

class UART(unittest.TestCase):
    def test_real_format(self):
        class Port:
            rx=b''
            in_waiting=7
            def write(self,data):
                cmd=data[:-1].decode()
                replies={'version':'U-Boot 2015.07','md.l 0xf800700c 1':'f800700c: 5802100f   ...X','fpga info 0':'Device Size:    2083740 bytes\r\nDevice name:    7z010','printenv ipaddr serverip':'ipaddr=192.168.0.115\r\nserverip=192.168.0.104','echo $?':'0'}
                replies.update({'printenv '+k:k+'='+v for k,v in DEFAULT_ENV.items()})
                self.rx=b' zynq-uboot> '+data+b'\n'+replies[cmd].encode()+b'\r\nzynq-uboot> '
                return len(data)
            def read(self,n):
                b,self.rx=self.rx[:n],self.rx[n:]
                return b
        b=m.DiagnosticBoard(Port(),lambda x:None)
        b.probe()
        self.assertIn('проверьте сеть',m.preflight(b,dict(use_dhcp=False,board_ip='192.168.1.67',serverip='192.168.1.65'),True))
    def test_silent(self):
        port=Mock(in_waiting=0)
        port.write.return_value=8
        port.read.return_value=b''
        with patch.object(m.time,'monotonic',side_effect=[0,1,5]):
            self.assertRaisesRegex(LoaderError,'0 байт',m.DiagnosticBoard(port,lambda x:None).probe)
        port.write.assert_called_once_with(b'version\r')

class Direct(unittest.TestCase):
    def test_direct(self):
        data=m.d.binary(*m.d.load(m.d.SAMPLE)[0])
        net=dict(builtin=True,port=69,use_dhcp=False,serverip='192.168.1.65',board_ip='192.168.1.67')
        board=Mock()
        board.upload_tftp.return_value=binascii.crc32(data)
        self.assertFalse(m.run(board,data,net,False))
        self.assertEqual(board.upload_tftp.call_args.args[0],data)
        board.check_linux_boot_env.assert_not_called()
        board.port.write.assert_not_called()
        self.assertRaises(LoaderError,m.run,board,data,dict(net,port=70),True)
    def test_bad_blob(self):
        self.assertRaises(Exception,m.validate_direct,bytes(100))
        self.assertRaises(LoaderError,m.validate_direct,bytes(131073))

class AutoMac(unittest.TestCase):
    def setUp(self):
        self.n,self.r,self.c=m.d.load(m.d.SAMPLE)[0]
        self.b=Mock()
        self.b.command.return_value=b'printenv ethaddr\r\nethaddr=02:01:02:03:04:05\r\nzynq-uboot>'
    def check_patch(self):
        blob=m.d.binary(self.n,self.r,self.c)
        result=m.auto_mac(self.b,blob)
        self.n[m.ETH][m.MAC]='020102030405'
        self.assertEqual(m.tree(result),(self.n,self.r,self.c))
        self.b.command.assert_called_once_with('printenv ethaddr')
    def test_placeholder(self):self.check_patch()
    def test_missing(self):
        del self.n[m.ETH][m.MAC]
        self.check_patch()
    def test_user_mac(self):
        self.n[m.ETH][m.MAC]='020102030407'
        data=m.d.binary(self.n,self.r,self.c)
        self.assertEqual(m.auto_mac(self.b,data),data)
        self.b.command.assert_not_called()
    def test_invalid(self):
        for value in (b'',b'00:00:00:00:00:00',b'ff:ff:ff:ff:ff:ff'):
            self.b.command.return_value=b'ethaddr='+value
            self.assertRaises(LoaderError,m.auto_mac,self.b,m.d.binary(self.n,self.r,self.c))
