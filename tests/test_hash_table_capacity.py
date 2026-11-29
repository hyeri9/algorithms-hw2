import unittest

from src.hash_table import HashTable


class HashTableCapacityTests(unittest.TestCase):
    def test_custom_capacity_is_preserved_when_growth_is_disabled(self):
        table = HashTable(max_load=None, initial_capacity=4093)

        self.assertEqual(table.capacity, 4093)

        for index in range(4094):
            table.put(f"key-{index}", index)

        self.assertEqual(table.capacity, 4093)
        self.assertGreater(table.load_factor, 1)


if __name__ == "__main__":
    unittest.main()
