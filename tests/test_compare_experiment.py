import unittest

from experiments.compare_experiment import (
    FAILURE_SEARCHES,
    TABLE_CAPACITY,
    run_experiment,
)


class CompareExperimentTests(unittest.TestCase):
    def test_experiment_compares_same_sizes_and_has_all_theory_series(self):
        results = run_experiment()

        self.assertEqual(len(results), 9)
        for result in results:
            with self.subTest(load_factor=result["target_load_factor"]):
                self.assertEqual(result["chaining_capacity"], TABLE_CAPACITY)
                self.assertEqual(result["linear_capacity"], TABLE_CAPACITY)
                self.assertEqual(result["failure_searches"], FAILURE_SEARCHES)
                self.assertAlmostEqual(
                    result["chaining_success_theory"],
                    1 + result["actual_load_factor"] / 2,
                )
                self.assertAlmostEqual(
                    result["chaining_failure_theory"],
                    result["actual_load_factor"],
                )
                alpha = result["actual_load_factor"]
                self.assertAlmostEqual(
                    result["linear_success_theory"],
                    (1 + 1 / (1 - alpha)) / 2,
                )
                self.assertAlmostEqual(
                    result["linear_failure_theory"],
                    (1 + 1 / (1 - alpha) ** 2) / 2,
                )


if __name__ == "__main__":
    unittest.main()
