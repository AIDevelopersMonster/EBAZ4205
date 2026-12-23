import binascii
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ebaz_loader import LoaderError, resolve_cli_image_path
from ebaz_session import (
    resolve_initial_dir,
    default_bit_storage_dir,
    is_in_local_bit_dirs,
    find_local_bits,
    copy_bit_to_dir,
)
from test_loader import make_bit


class LocalBitsTests(unittest.TestCase):
    def test_resolve_initial_dir_prefers_launch_dir_and_bit_subdir(self):
        with TemporaryDirectory() as td:
            launch = Path(td)
            # Empty launch_dir -> launch_dir
            self.assertEqual(resolve_initial_dir(None, launch), launch)
            # bit/ subdir exists, no .bit in launch root -> bit/
            bit_dir = launch / "bit"
            bit_dir.mkdir()
            self.assertEqual(resolve_initial_dir(None, launch), bit_dir)
            # .bit directly in launch_dir -> launch_dir
            (launch / "local.bit").write_bytes(make_bit())
            self.assertEqual(resolve_initial_dir(None, launch), launch)
            # Previously chosen file -> its parent folder
            other = launch / "external"
            other.mkdir()
            f = other / "x.bit"
            f.write_bytes(make_bit())
            self.assertEqual(resolve_initial_dir(f, launch), other)

    def test_find_local_bits_lists_root_and_bit_subdir_only(self):
        with TemporaryDirectory() as td:
            launch = Path(td)
            (launch / "b.bit").write_bytes(make_bit())
            (launch / "a.BIT").write_bytes(make_bit())
            (launch / "ignore.bin").write_bytes(b"1234")
            bit_dir = launch / "bit"
            bit_dir.mkdir()
            (bit_dir / "c.bit").write_bytes(make_bit())
            deep = bit_dir / "nested"
            deep.mkdir()
            (deep / "hidden.bit").write_bytes(make_bit())

            items = find_local_bits(launch)
            labels = [label for label, _ in items]
            self.assertEqual(labels, ["a.BIT", "b.bit", "bit/c.bit"])

    def test_is_in_local_bit_dirs_and_storage_dir(self):
        with TemporaryDirectory() as td:
            launch = Path(td)
            self.assertEqual(default_bit_storage_dir(launch), launch)
            p_root = launch / "eth.bit"
            p_root.write_bytes(make_bit())
            self.assertTrue(is_in_local_bit_dirs(p_root, launch))

            bit_dir = launch / "bit"
            bit_dir.mkdir()
            self.assertEqual(default_bit_storage_dir(launch), bit_dir)
            p_sub = bit_dir / "eth2.bit"
            p_sub.write_bytes(make_bit())
            self.assertTrue(is_in_local_bit_dirs(p_sub, launch))

            ext_dir = launch / "other"
            ext_dir.mkdir()
            p_ext = ext_dir / "ext.bit"
            p_ext.write_bytes(make_bit())
            self.assertFalse(is_in_local_bit_dirs(p_ext, launch))

    def test_copy_bit_to_dir_validates_copies_and_protects_conflicts(self):
        with TemporaryDirectory() as td:
            base = Path(td)
            src_dir = base / "vivado"
            dst_dir = base / "loader"
            src_dir.mkdir()
            dst_dir.mkdir()

            bit_data = make_bit()
            src = src_dir / "eth125.bit"
            src.write_bytes(bit_data)

            # Copy fresh
            dst, status, crc = copy_bit_to_dir(src, dst_dir)
            self.assertEqual(status, "copied")
            self.assertEqual(dst, dst_dir / "eth125.bit")
            self.assertEqual(crc, binascii.crc32(bit_data) & 0xFFFFFFFF)
            self.assertEqual(dst.read_bytes(), bit_data)

            # Identical copy -> no conflict
            dst2, status2, _ = copy_bit_to_dir(src, dst_dir)
            self.assertEqual(status2, "identical")
            self.assertEqual(dst2, dst)

            # Same path -> same
            dst3, status3, _ = copy_bit_to_dir(dst, dst_dir)
            self.assertEqual(status3, "same")
            self.assertEqual(dst3, dst)

            # Different content with same name -> FileExistsError unless overwrite=True
            bit_v2 = bit_data[:-4] + b"WXYZ"
            src.write_bytes(bit_v2)
            with self.assertRaises(FileExistsError):
                copy_bit_to_dir(src, dst_dir, overwrite=False)
            self.assertEqual(dst.read_bytes(), bit_data)

            dst4, status4, crc4 = copy_bit_to_dir(src, dst_dir, overwrite=True)
            self.assertEqual(status4, "copied")
            self.assertEqual(dst4.read_bytes(), bit_v2)
            self.assertEqual(crc4, binascii.crc32(bit_v2) & 0xFFFFFFFF)

    def test_copy_bit_rejects_invalid_and_non_bit(self):
        with TemporaryDirectory() as td:
            base = Path(td)
            bad = base / "bad.bit"
            bad.write_bytes(b"not a bit file")
            with self.assertRaises(LoaderError):
                copy_bit_to_dir(bad, base)

            non_bit = base / "test.bin"
            non_bit.write_bytes(b"1234")
            with self.assertRaises(LoaderError):
                copy_bit_to_dir(non_bit, base)

    def test_cli_resolve_bare_filename_in_bit_subdir(self):
        with TemporaryDirectory() as td:
            launch = Path(td)
            bit_dir = launch / "bit"
            bit_dir.mkdir()
            target = bit_dir / "eth125.bit"
            target.write_bytes(make_bit())
            resolved = resolve_cli_image_path(Path("eth125.bit"), launch_dir=launch)
            self.assertEqual(resolved, target)
            # Explicit relative subpath should NOT fall back
            explicit = Path("sub/eth125.bit")
            self.assertEqual(resolve_cli_image_path(explicit, launch_dir=launch), explicit)


if __name__ == "__main__":
    unittest.main()
