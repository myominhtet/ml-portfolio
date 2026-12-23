"""Offline checks for the pairwise judge."""

import math
import unittest

from judge import Pair, clip, encode_pair, from_row, probability_a


def characters(text):
    return list(map(ord, text))


class JudgeTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(prompt="6 / 2?", response_a="3", response_b="4")

    def test_swapping_keeps_the_preferred_answer(self):
        pair = from_row({**self.row, "winner": "model_b"})
        self.assertEqual(pair.p_a, 0)
        self.assertEqual(pair.swapped(), Pair("6 / 2?", "4", "3", 1))
        self.assertEqual(pair.swapped().swapped(), pair)
        self.assertIsNone(from_row(self.row).swapped().p_a)

    def test_smoothing_only_changes_votes(self):
        human = from_row({**self.row, "winner": "model_a"}, smooth=0.05)
        teacher = from_row({**self.row, "p_a": 0.81}, smooth=0.05)
        self.assertAlmostEqual(human.swapped().p_a, 0.05)
        self.assertAlmostEqual(teacher.swapped().p_a, 0.19)

    def test_invalid_targets(self):
        for bad in [{"winner": "tie"}, {"p_a": 1.1}, {"winner": "model_a", "p_a": 0.5}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                from_row({**self.row, **bad})

    def test_both_ends_survive_for_all_three_fields(self):
        pair = Pair("¿" + "x" * 250 + "?", "a" * 250 + "1", "b" * 250 + "2")
        ids = encode_pair(pair, characters, 220)
        self.assertEqual(len(ids), 220)
        text = "".join(map(chr, ids))
        self.assertEqual(text.count(" … "), 3)
        for part in ["¿x", "x?", "aa", "a1", "bb", "b2", "Choose A or B."]:
            self.assertIn(part, text)

    def test_short_inputs_and_impossible_budget(self):
        self.assertEqual(clip([1, 2, 3], 3, [0]), [1, 2, 3])
        self.assertEqual(clip([1, 2, 3, 4], 3, [0]), [1, 0, 4])
        with self.assertRaises(ValueError):
            encode_pair(from_row(self.row), characters, 10)

    def test_stable_two_token_softmax(self):
        self.assertEqual(probability_a(1000.0, 1000.0), 0.5)
        self.assertAlmostEqual(probability_a(1001.0, 1000.0), math.e / (1 + math.e))
        self.assertEqual(probability_a(-9000.0, 9000.0), 0.0)
        with self.assertRaises(ValueError):
            probability_a(float("nan"), 1.0)


if __name__ == "__main__":
    unittest.main()
