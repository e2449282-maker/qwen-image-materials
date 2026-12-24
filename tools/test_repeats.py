import unittest
from check_repeats import compare, validate_order


class VerificationTests(unittest.TestCase):
    def test_pair_median_not_ratio_of_medians(self):
        a = [dict(wall_s=x, board_mib=100) for x in (10, 30, 100)]
        b = [dict(wall_s=x, board_mib=90) for x in (5, 30, 25)]
        result = compare(list(zip(a, b)))
        self.assertEqual(result["median"], 2)
        self.assertEqual(result["wins"], 2)
        self.assertEqual(result["board_delta_mib"], -10)

    def test_empty_pairs_rejected(self):
        with self.assertRaises(ValueError):
            compare([])

    def test_overlap_rejected(self):
        row = dict(started_utc="2026-12-24T12:00:00+00:00", wall_s=5)
        with self.assertRaises(ValueError):
            validate_order([row, row])

    def test_degenerate_wall_time_rejected(self):
        for value in [0, -1, float("inf"), float("nan")]:
            with self.assertRaises(ValueError):
                validate_order([dict(started_utc="2026-12-24T12:00:00+00:00", wall_s=value)])


if __name__ == "__main__":
    unittest.main()
