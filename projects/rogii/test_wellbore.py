"""Small input fixtures for the public implementation."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

import wellbore as wb


def write_pair(directory, index):
    well, label = wb.synthetic(index)
    inputs = np.full_like(label, np.nan)
    inputs[:well.cut] = well.prefix
    horizontal = directory / f"{index}__horizontal_well.csv"
    reference = directory / f"{index}__typewell.csv"
    np.savetxt(horizontal, np.column_stack((well.md, well.xy, well.z, well.gamma, inputs, label)),
               header="MD,X,Y,Z,GR,TVT_input,TVT", comments="", delimiter=",")
    np.savetxt(reference, np.column_stack((well.ref_depth, well.ref_gamma))[::-1],
               header="TVT,GR", comments="", delimiter=",")
    return horizontal


class WellTests(unittest.TestCase):
    def test_self_exclusion_and_arbitrary_donor_reference(self):
        query, own_labels = wb.synthetic(0)
        donor, labels = wb.synthetic(1)
        baseline = wb.structure(query, [(donor, labels)])
        shifted = wb.structure(query, [(query, own_labels), (donor, labels + 600)])
        np.testing.assert_allclose(shifted, baseline, atol=1e-10)
        with self.assertRaises(ValueError):
            wb.structure(query, [(query, own_labels)])

    def test_whole_well_holdout(self):
        well, labels = wb.synthetic(2)
        with self.assertRaises(ValueError):
            wb.predict([(well, labels)], [well])

    def test_masking_and_recent_error_weight(self):
        well, _ = wb.synthetic(3)

        def fake(model, masked, donors, scale):
            self.assertEqual(masked.cut, 60)
            np.testing.assert_equal(masked.prefix, well.prefix[:60])
            tree = np.zeros(len(masked.md) - masked.cut)
            tree[:40] = well.prefix[60:] + np.linspace(-1, 1, 40)
            return tree, None

        with patch.object(wb, "estimate", fake):
            weighted, flat = wb.replay(None, well, [])
            self.assertGreater(weighted, 0)
            self.assertAlmostEqual(flat, 0)
        with patch.object(wb, "estimate", return_value=(np.full(180, 4000), None)):
            np.testing.assert_equal(wb.replay(None, well, []), [8, 8])

    def test_bias_normalization(self):
        np.testing.assert_allclose(wb.normalized_bias([[3, 0], [4, 10]]), [6, 8])
        np.testing.assert_equal(wb.normalized_bias([[0, 0]]), [0])

    def test_horizon_gate_and_band_boundary(self):
        distance = np.array([499, 500, 500])
        result = wb.adjust_horizon(np.full(3, 10.0), distance, 0, 20,
                                   np.array([2, 2, 0.1]), 1.0)
        np.testing.assert_allclose(result, [11, 11.6, 11.6 + 0.4 * (20 - 11.6)])

    def test_smoothing_preserves_start(self):
        delta = np.cos(np.arange(80))
        result = wb.smooth(delta, np.zeros(80), np.arange(1, 81) * 10)
        np.testing.assert_equal(result[:10], delta[:10])
        self.assertLess(result[-20:].std(), delta[-20:].std())

    def test_csv_training_and_prediction(self):
        with tempfile.TemporaryDirectory() as temp:
            pairs = [wb.read_pair(write_pair(Path(temp), i)) for i in range(5)]
        train = pairs[:3]
        test = [well for well, _ in pairs[3:]]
        self.assertTrue(np.all(np.diff(test[0].ref_depth) > 0))
        prediction = wb.predict(train, test)
        self.assertEqual(np.shape(prediction), (2, 140, 3))
        self.assertTrue(np.isfinite(prediction).all())
        np.testing.assert_allclose(prediction, wb.predict(train, test))


if __name__ == "__main__":
    unittest.main()
