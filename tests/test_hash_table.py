import unittest

from src.hash_table import HashTable


class HashTableTests(unittest.TestCase):
    def test_missing_key_in_empty_table_has_zero_comparisons(self):
        table = HashTable()

        self.assertIsNone(table.get("missing"))
        self.assertEqual(table.last_comparisons, 0)

    def test_colliding_keys_are_stored_and_retrieved_independently(self):
        table = HashTable(max_load=None)
        table.put("a", "first")
        table.put("i", "second")

        self.assertEqual(table.get("a"), "first")
        self.assertEqual(table.get("i"), "second")

        self.assertIsNone(table.get("q"))
        self.assertEqual(table.last_comparisons, 2)

    def test_successful_search_counts_compared_nodes(self):
        table = HashTable(max_load=None)
        table.put("a", "first")
        table.put("i", "second")

        self.assertEqual(table.get("a"), "first")
        self.assertGreaterEqual(table.last_comparisons, 1)
        self.assertLessEqual(table.last_comparisons, 2)

    def test_updating_existing_key_does_not_increase_size(self):
        table = HashTable(max_load=None)
        table.put("key", "old")

        table.put("key", "new")

        self.assertEqual(len(table), 1)
        self.assertEqual(table.get("key"), "new")

    def test_default_capacity_grows_above_load_factor_and_preserves_values(self):
        table = HashTable()
        self.assertEqual(table.capacity, 8)

        for index in range(6):
            table.put(f"key-{index}", index)
        self.assertEqual(table.capacity, 8)

        table.put("key-6", 6)

        self.assertEqual(table.capacity, 16)
        self.assertEqual(len(table), 7)
        for index in range(7):
            with self.subTest(index=index):
                self.assertEqual(table.get(f"key-{index}"), index)

    def test_disabling_growth_allows_load_factor_above_one(self):
        table = HashTable(max_load=None)
        for index in range(9):
            table.put(f"key-{index}", index)

        self.assertEqual(table.capacity, 8)
        self.assertGreater(len(table), table.capacity)
        for index in range(9):
            with self.subTest(index=index):
                self.assertEqual(table.get(f"key-{index}"), index)

    def test_horner_hash_calculation(self):
        table = HashTable(max_load=None)

        self.assertEqual(table.hash_index("a"), 1)
        self.assertEqual(table.hash_index("ab"), 1)
        self.assertEqual(table.hash_index("abc"), 2)
        self.assertEqual(table.hash_index("ba"), 7)

if __name__ == "__main__":
    unittest.main()
