import unittest

from netsync_log_diff import compare, parse

A = """v10 match 1 starts (waited 5 ms for the other PC, 20 ms ping, direct)
v50 bar 4 mine state 0 timing 0 result 0x6 score 100/0 check 1/0/1/0
v52 got step bar 4 state 0 timing 0 result 0x6
v90 bar 8 mine state 0 timing 0 result 0x6 score 200/0 check 2/0/2/0
v127 bar 8: no step from the other PC, scored as a miss
v130 bar 8 OUT OF SYNC: here cool 2/0 right 2/0, other PC cool 2/1 right 2/1
""".splitlines()
B = """v900 match 7 starts (ignored older match)
v100 match 1 starts (waited 5 ms for the other PC, 20 ms ping, direct)
v141 bar 4 mine state 0 timing 0 result 0x6 score 100/0 check 1/0/1/0
v140 got step bar 4 state 0 timing 0 result 0x6
v184 bar 8 mine state 0 timing 0 result 0x6 score 200/50 check 2/1/2/1
""".splitlines()


class NetsyncLogDiffTest(unittest.TestCase):
    def test_offsets_lateness_and_divergence(self):
        rep = compare(parse(A), parse(B))
        bars = {r["bar"]: r for r in rep["bars"]}
        self.assertEqual(bars[4]["close_a"], 40)
        self.assertEqual(bars[4]["offset"], -1)
        self.assertEqual(bars[4]["late_a"], 2)
        self.assertEqual(bars[4]["late_b"], -1)
        self.assertEqual(bars[8]["offset"], -4)
        self.assertEqual(rep["max_abs_offset"], 4)
        self.assertEqual(rep["misses_a"], 1)
        self.assertEqual(rep["desync_bars"], [8])
        self.assertEqual(rep["first_divergence"], 8)
        self.assertEqual(rep["final_score_b"], (200, 50))

    def test_uses_last_match_only(self):
        side = parse(B)
        self.assertEqual(side.match, 1)
        self.assertEqual(side.start, 100)

    def test_lines_before_start_are_ignored(self):
        side = parse(["v5 bar 4 mine state 0 timing 0 result 0x6 score 1/1 check 0/0/0/0"])
        self.assertEqual(side.bars, {})
        self.assertIsNone(side.match)


if __name__ == "__main__":
    unittest.main()
