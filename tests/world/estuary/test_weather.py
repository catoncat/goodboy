"""Check the public input contract without loading or running the town."""

from pathlib import Path
from runpy import run_path
import unittest


def load_cases():
    return run_path(str(Path(__file__).with_name("weather.py")))["cases"]


class WeatherTest(unittest.TestCase):
    def test_repeatable_and_independent(self):
        cases = load_cases()
        original = cases()
        copy = cases()
        self.assertTrue(copy == original == load_cases()())
        self.assertEqual(len({id(row[2]) for row in copy}), len(copy))
        for _, _, edits in copy:
            edits.clear()
        copy.clear()
        self.assertTrue(original == cases() == load_cases()())

    def test_contract(self):
        rows = load_cases()()
        self.assertIs(type(rows), list)
        self.assertEqual(len(rows), 32)
        labels, seeds, seen, menus = set(), set(), set(), set()
        for index, row in enumerate(rows):
            with self.subTest(index=index):
                self.assertIs(type(row), tuple)
                label, seed, edits = row
                self.assertIs(type(label), str)
                self.assertRegex(label, r"\A[a-zA-Z0-9_-]{1,16}\Z")
                self.assertNotIn(label, labels)
                labels.add(label)
                self.assertIs(type(seed), int)
                self.assertTrue(0 <= seed < 2**32 and seed not in seeds)
                seeds.add(seed)
                self.assertIs(type(edits), list)
                previous = 0
                reopen = {}
                slots = set()
                for edit in edits:
                    self.assertIs(type(edit), tuple)
                    self.assertTrue(all(type(v) is int for v in edit))
                    tick, kind, target, value = edit
                    self.assertTrue(previous <= tick and 1 <= tick <= 224)
                    previous = tick
                    self.assertTrue(edit not in seen)
                    seen.add(edit)
                    self.assertTrue(edit[:3] not in slots)
                    slots.add(edit[:3])
                    self.assertIn(kind, (0, 2, 3))
                    if kind == 0:
                        self.assertIn(target, range(9))
                        self.assertTrue(value > 0 and tick + value - 1 <= 224)
                        self.assertGreaterEqual(tick, reopen.get(target, 1))
                        reopen[target] = tick + value
                    else:
                        self.assertIn(target, range(40))
                        if kind == 2:
                            self.assertIn(value, range(9))
                        else:
                            self.assertEqual(value, 0)
                menus.add(frozenset(edit[1] for edit in edits))
        self.assertIn(frozenset(), menus)
        self.assertTrue(any(menu and 0 not in menu for menu in menus))
        self.assertTrue(any(0 in menu and len(menu) > 1 for menu in menus))
        self.assertEqual(set().union(*menus), {0, 2, 3})


if __name__ == "__main__":
    unittest.main()
