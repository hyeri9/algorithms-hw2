import unittest

from src.hash_table import HashTable
from src.linear_probing import LinearProbing


class SharedHashTableContractTests(unittest.TestCase):
    def table_types(self):
        return (HashTable, LinearProbing)

    def test_hash_values_follow_the_same_horner_calculation(self):
        for table_type in self.table_types():
            with self.subTest(table_type=table_type.__name__):
                table = table_type(max_load=None)

                self.assertEqual(table.hash_index("a"), 1)
                self.assertEqual(table.hash_index("ab"), 1)
                self.assertEqual(table.hash_index("abc"), 2)
                self.assertEqual(table.hash_index("ba"), 7)
                steps = table.hash_steps("abc")
                self.assertEqual(steps[-1].result, table.hash_index("abc"))

    def test_colliding_keys_are_distinctly_retrievable(self):
        for table_type in self.table_types():
            with self.subTest(table_type=table_type.__name__):
                table = table_type(max_load=None)
                table.put("a", "first")
                table.put("i", "second")

                self.assertEqual(table.hash_index("a"), table.hash_index("i"))
                self.assertEqual(table.get("a"), "first")
                self.assertEqual(table.get("i"), "second")

    def test_update_does_not_increase_size(self):
        for table_type in self.table_types():
            with self.subTest(table_type=table_type.__name__):
                table = table_type(max_load=None)
                table.put("key", "old")
                table.put("key", "new")

                self.assertEqual(len(table), 1)
                self.assertEqual(table.get("key"), "new")

    def test_default_growth_preserves_all_inserted_values(self):
        for table_type in self.table_types():
            with self.subTest(table_type=table_type.__name__):
                table = table_type()
                self.assertEqual(table.capacity, 8)
                for index in range(7):
                    table.put(f"key-{index}", index)

                self.assertEqual(table.capacity, 16)
                self.assertEqual(len(table), 7)
                self.assertAlmostEqual(table.load_factor, 7 / 16)
                for index in range(7):
                    self.assertEqual(table.get(f"key-{index}"), index)

    def test_disabled_growth_preserves_values_below_capacity(self):
        for table_type in self.table_types():
            with self.subTest(table_type=table_type.__name__):
                table = table_type(max_load=None)
                for index in range(7):
                    table.put(f"key-{index}", index)

                self.assertEqual(table.capacity, 8)
                self.assertEqual(len(table), 7)
                for index in range(7):
                    self.assertEqual(table.get(f"key-{index}"), index)

    def test_missing_lookup_counts_strategy_specific_probes(self):
        for table_type in self.table_types():
            with self.subTest(table_type=table_type.__name__):
                table = table_type(max_load=None)

                self.assertIsNone(table.get("missing"))
                expected_checks = 0 if table_type is HashTable else 1
                self.assertEqual(table.last_comparisons, expected_checks)


if __name__ == "__main__":
    unittest.main()
