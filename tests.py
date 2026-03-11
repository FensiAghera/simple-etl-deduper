import unittest

from pathlib import Path
import importlib.util
import sys

def _load_local_main():
    here = Path(__file__).resolve().parent
    spec = importlib.util.spec_from_file_location("simple_etl_deduper_main", here / "main.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod

M = _load_local_main()
dedupe = M.dedupe
jaccard = M.jaccard
tokens = M.tokens
Row = M.Row


class TestDedupe(unittest.TestCase):
    def test_jaccard(self) -> None:
        self.assertAlmostEqual(jaccard(tokens("Alice Zhang"), tokens("alice zhang")), 1.0)
        self.assertLess(jaccard(tokens("Alice Zhang"), tokens("Bob Stone")), 0.5)

    def test_dedupe_exact_and_near(self) -> None:
        rows = [
            Row(name="Alice Zhang", email="alice@example.com", phone="5551234567", city="New York"),
            Row(name="alice zhang", email="alice@example.com", phone="5551234567", city="New York"),
            Row(name="Bob Stone", email="bob@example.com", phone="5552345678", city="Boston"),
            Row(name="Robert Stone", email="bob@example.com", phone="5552345678", city="Boston"),
        ]
        kept, stats = dedupe(rows, name_sim_threshold=0.8)
        self.assertEqual(len(kept), 2)
        self.assertEqual(stats["input"], 4)
        self.assertEqual(stats["kept"], 2)


if __name__ == "__main__":
    unittest.main()

