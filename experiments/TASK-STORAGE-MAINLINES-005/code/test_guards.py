import unittest,tempfile
from pathlib import Path
from plan_cleanup import record
from apply_cleanup import validate_source,alias

class CleanupGuards(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.p=self.root/'duplicate.bin';self.p.write_bytes(b'preserve scientific bytes')
        self.row=record(self.p,'test')
    def tearDown(self):self.tmp.cleanup()
    def test_protected_source_cannot_change(self):
        with self.assertRaises(AssertionError):validate_source(self.row,{str(self.p)})
        self.assertEqual(self.p.read_bytes(),b'preserve scientific bytes')
    def test_modified_source_cannot_change(self):
        self.p.write_bytes(b'new user modification')
        with self.assertRaises(AssertionError):validate_source(self.row,set())
        self.assertEqual(self.p.read_bytes(),b'new user modification')
    def test_alias_keeps_exact_content_and_cannot_repeat(self):
        q=self.root/'keeper.bin';q.write_bytes(self.p.read_bytes())
        row=dict(self.row,retained_at=str(q),retained_ino=q.stat().st_ino)
        validate_source(row,set());alias(row)
        self.assertTrue(self.p.is_symlink());self.assertEqual(self.p.read_bytes(),q.read_bytes())
        with self.assertRaises(AssertionError):validate_source(row,set())
    def test_wrong_keeper_prevents_replacement(self):
        q=self.root/'keeper.bin';q.write_bytes(b'wrong')
        with self.assertRaises(AssertionError):alias(dict(self.row,retained_at=str(q),retained_ino=q.stat().st_ino))
        self.assertFalse(self.p.is_symlink());self.assertEqual(self.p.read_bytes(),b'preserve scientific bytes')

if __name__=='__main__':unittest.main()
