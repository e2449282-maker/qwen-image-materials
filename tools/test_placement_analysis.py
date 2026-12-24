"""Check order, units and incomplete telemetry without model files."""
import tempfile
from pathlib import Path
import unittest

from check_placement import compare, read_samples


class PlacementAnalysisTests(unittest.TestCase):
    def test_pair_by_order_before_reducing(self):
        rows = [dict(mode=m, wall_s=t, sample_s=t - 1, working_mib=w, board_mib=10)
                for m, t, w in [("a", 2, 20), ("b", 6, 11), ("b", 10, 12), ("a", 5, 21)]]
        result = compare(rows)
        self.assertEqual(result["speedups"], [3, 2])
        self.assertEqual(result["median_speedup"], 2.5)
        self.assertEqual(result["working_delta_mib"], 9)

    def test_missing_pair_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "ABBA"):
            compare([])

    def test_missing_or_out_of_window_samples_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gpu.csv"
            path.write_text("elapsed_s,board_mib\n0.01,200\n0.22,230\n", encoding="ascii")
            self.assertEqual(len(read_samples(path, 2, 1)), 2)
            for count, duration in [(1, 1), (2, .1)]:
                with self.assertRaises(ValueError):
                    read_samples(path, count, duration)


if __name__ == "__main__":
    unittest.main()
