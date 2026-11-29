import unittest

from src.linear_probing import LinearProbing


class LinearProbingTests(unittest.TestCase):
    def test_colliding_keys_are_probed_and_retrieved(self):
        table = LinearProbing(max_load=None, initial_capacity=5)

        table.put("a", "first")
        table.put("f", "second")

        self.assertEqual(table.get("a"), "first")
        self.assertEqual(table.last_comparisons, 1)
        self.assertEqual(table.get("f"), "second")
        self.assertEqual(table.last_comparisons, 2)
        self.assertEqual(len(table), 2)

        first_record = table.placement_for("a")
        second_record = table.placement_for("f")
        self.assertEqual(first_record.initial_index, 2)
        self.assertEqual(first_record.probe_indices, (2,))
        self.assertEqual(second_record.initial_index, 2)
        self.assertEqual(second_record.probe_indices, (2, 3))
        self.assertEqual(second_record.collision_indices, (2,))
        self.assertEqual(second_record.final_index, 3)

    def test_probe_wraps_from_last_slot_to_zero(self):
        table = LinearProbing(max_load=None, initial_capacity=5)
        table.put("c", 1)
        table.put("h", 2)

        record = table.placement_for("h")
        self.assertEqual(record.initial_index, 4)
        self.assertEqual(record.probe_indices, (4, 0))
        self.assertEqual(table.slots[0].key, "h")
        self.assertEqual(table.get("h"), 2)

    def test_empty_slot_miss_counts_the_inspected_slot(self):
        table = LinearProbing(max_load=None, initial_capacity=5)

        self.assertIsNone(table.get("missing"))
        self.assertEqual(table.last_comparisons, 1)

    def test_missing_key_after_collision_counts_empty_slot_too(self):
        table = LinearProbing(max_load=None, initial_capacity=5)
        table.put("a", 1)
        table.put("f", 2)

        self.assertIsNone(table.get("k"))
        self.assertEqual(table.last_comparisons, 3)

    def test_full_table_raises_without_loop_and_still_allows_updates(self):
        table = LinearProbing(max_load=None, initial_capacity=5)
        for index, key in enumerate(("a", "b", "c", "d", "e")):
            table.put(key, index)

        with self.assertRaises(OverflowError):
            table.put("new", 99)

        table.put("c", 30)
        self.assertEqual(len(table), 5)
        self.assertEqual(table.get("c"), 30)

        self.assertIsNone(table.get("missing"))
        self.assertEqual(table.last_comparisons, 5)

    def test_existing_key_update_does_not_add_an_item(self):
        table = LinearProbing(max_load=None, initial_capacity=5)
        table.put("a", 1)
        table.put("f", 2)

        table.put("f", 20)

        self.assertEqual(len(table), 2)
        self.assertEqual(table.get("f"), 20)

    def test_growth_rehashes_entries_and_current_records_match_layout(self):
        table = LinearProbing(initial_capacity=4)
        for index in range(4):
            table.put(f"key-{index}", index)

        self.assertEqual(table.capacity, 8)
        self.assertEqual(len(table), 4)
        for index in range(4):
            self.assertEqual(table.get(f"key-{index}"), index)
            record = table.placement_for(f"key-{index}")
            self.assertEqual(record.capacity, table.capacity)
            self.assertEqual(record.initial_index, table.hash_index(f"key-{index}"))
            self.assertEqual(
                record.final_index,
                table.find_slot_index(f"key-{index}"),
            )

    def test_horner_steps_end_at_initial_slot(self):
        table = LinearProbing(max_load=None, initial_capacity=7)
        steps = table.hash_steps("abc")

        self.assertTrue(steps)
        self.assertEqual(steps[-1].result, table.hash_index("abc"))
        self.assertEqual(steps[-1].capacity, 7)


if __name__ == "__main__":
    unittest.main()
