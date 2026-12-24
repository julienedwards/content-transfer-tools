import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from content_transfer import duplicates, inventory, to_csv, verify


class ContentTransferTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "a.txt").write_text("hello", encoding="utf-8")
        (self.root / "sub").mkdir()
        (self.root / "sub" / "b.txt").write_text("hello", encoding="utf-8")
        (self.root / "c.md").write_text("different", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_inventory_is_sorted_with_hashes(self):
        entries = inventory(self.root)
        self.assertEqual([e["path"] for e in entries], ["a.txt", "c.md", "sub/b.txt"])
        self.assertTrue(all(len(e["sha256"]) == 64 for e in entries))

    def test_verify_detects_change_missing_extra(self):
        entries = inventory(self.root)
        (self.root / "a.txt").write_text("changed", encoding="utf-8")
        (self.root / "c.md").unlink()
        (self.root / "new.txt").write_text("new", encoding="utf-8")
        result = verify(self.root, entries)
        self.assertEqual(result["changed"], ["a.txt"])
        self.assertEqual(result["missing"], ["c.md"])
        self.assertEqual(result["extra"], ["new.txt"])

    def test_duplicates_and_csv(self):
        entries = inventory(self.root)
        groups = list(duplicates(entries).values())
        self.assertEqual(groups, [["a.txt", "sub/b.txt"]])
        self.assertIn("path,size,sha256,extension", to_csv(entries))


if __name__ == "__main__":
    unittest.main()
