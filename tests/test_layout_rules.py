"""Small deterministic regressions for PDF pagination and grid annotations."""
import unittest
from SpeleoMapGenerator.smg_layout_rules import (
    table_batches, table_page_count, grid_precision, grade_or_unknown,
)


class LayoutRulesTests(unittest.TestCase):
    def test_table_page_boundaries(self):
        for count in (0, 1, 31, 32, 33, 64, 65, 101):
            rows = list(range(count))
            pages = table_batches(rows)
            self.assertEqual(len(pages), table_page_count(count))
            self.assertEqual([r for batch in pages for r in batch], rows)
            self.assertTrue(all(len(batch) <= 32 for batch in pages))

    def test_decimal_grid(self):
        self.assertEqual([grid_precision(v) for v in (1, 2, 0.5, 0.25, 0.125)], [0, 0, 1, 2, 3])
        for invalid in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                grid_precision(invalid)

    def test_unknown_grade(self):
        for v in (None, "", "  "):
            self.assertEqual(grade_or_unknown(v), "n.d.")
        self.assertEqual(grade_or_unknown(" UISv1 5-4-E "), "UISv1 5-4-E")
