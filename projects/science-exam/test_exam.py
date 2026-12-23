import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from exam import SOURCES, predict, query, rank, reciprocal_rank, retrieve


class ExamTests(unittest.TestCase):
    def setUp(self):
        self.question = dict(id="02", prompt="mineral hardness", A="salt", B="ice",
                             C="talc", D="sulfur", E="diamond")

    def test_query_weighting(self):
        text = query(self.question)
        self.assertEqual(text.count("mineral hardness"), 3)
        self.assertEqual(text.count("diamond"), 1)

    def test_chunking_and_order(self):
        docs = [("oceans", "x")] * 15 + [("hardness", "second"),
                                        ("mineral hardness", "first")]
        for block in (1, 3, 10, 100):
            self.assertEqual(retrieve([self.question], docs, 2, block), ["second\nfirst"])

    def test_context_limit(self):
        docs = [("mineral", "a" * 8000)]
        self.assertEqual(len(retrieve([self.question], docs, 4)[0]), 5120)

    def test_probabilities_before_averaging(self):
        # A single extreme score should not dominate the five other readers.
        logits = [[1000, 0, 0, 0, 0]] + [[0, 4, 2, 0, 0]] * 5
        choices, probabilities = rank(logits)
        self.assertEqual(choices, "B A C")
        self.assertAlmostEqual(probabilities.sum(), 1)
        self.assertEqual(rank(np.zeros((6, 5)))[0], "A B C")

    def test_invalid_inputs(self):
        for bad in [np.zeros((5, 5)), np.full((6, 5), np.inf)]:
            with self.assertRaises(ValueError):
                rank(bad)

    def test_reciprocal_rank(self):
        for letter, expected in zip("ABCDE", [1, 0.5, 1/3, 0, 0]):
            self.assertEqual(reciprocal_rank(letter, "A B C D"), expected)

    def test_three_indexes_two_readers(self):
        calls = []

        def reader(q, context):
            calls.append(context)
            return [0, 0, 0, 0, 2]

        with tempfile.TemporaryDirectory() as d:
            for name, _ in SOURCES:
                text = json.dumps({"text": name, "title": "hardness"})
                Path(d, name + ".jsonl").write_text(text, encoding="utf-8")
            output = list(predict([self.question], Path(d), [reader, reader]))
            self.assertEqual(output, [("02", "E A B")])
            self.assertEqual(calls, ["stem", "sections", "science"] * 2)


if __name__ == "__main__":
    unittest.main()
