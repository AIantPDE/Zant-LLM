import unittest
from engine import cpu_compute, compare, synthetic_input, validate, AuditError if False else cpu_compute

class DualEngineTests(unittest.TestCase):
    def test_cpu_reference_known_case(self):
        costs = [[5, 2, 7], [4, 4, 9]]
        result = cpu_compute(costs, [0, 2], [6, 8])
        self.assertEqual(result["selected_cost"], [5.0, 9.0])
        self.assertEqual(result["minimum_cost"], [2.0, 4.0])
        self.assertEqual(result["regret"], [3.0, 5.0])
        self.assertEqual(result["within_budget"], [True, False])

    def test_synthetic_repeatability(self):
        a = synthetic_input(100, 8)
        b = synthetic_input(100, 8)
        self.assertEqual(a, b)

    def test_invalid_rectangular_matrix_rejected(self):
        with self.assertRaises(ValueError):
            cpu_compute([[1, 2], [3]], [0, 1], [2, 2])

    def test_invalid_action_rejected(self):
        with self.assertRaises(ValueError):
            cpu_compute([[1, 2]], [2], [2])

    def test_parity_comparator(self):
        result = cpu_compute([[3, 1], [4, 2]], [0, 1], [5, 5])
        self.assertTrue(compare(result, result)["match"])

if __name__ == "__main__":
    unittest.main()
