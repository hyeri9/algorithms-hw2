"""A string-keyed hash table that resolves collisions by linear probing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

from src.hash_table import HashStep

_INITIAL_CAPACITY = 8
_HASH_MULTIPLIER = 31

V = TypeVar("V")


@dataclass(slots=True)
class LinearEntry(Generic[V]):
    """A key/value pair stored in one table slot."""

    key: str
    value: V


@dataclass(frozen=True, slots=True)
class ProbeRecord:
    """The actual probe path used to place one key at the current capacity."""

    key: str
    capacity: int
    initial_index: int
    probe_indices: tuple[int, ...]
    collision_indices: tuple[int, ...]
    final_index: int

    @property
    def probes(self) -> int:
        return len(self.probe_indices)


class LinearProbing(Generic[V]):
    """A hash table for string keys using Horner hashing and linear probing."""

    def __init__(
        self,
        max_load: float | None = 0.75,
        initial_capacity: int = _INITIAL_CAPACITY,
    ) -> None:
        if max_load is not None:
            if isinstance(max_load, bool) or not isinstance(max_load, (int, float)):
                raise TypeError("max_load must be a positive number or None")
            if max_load <= 0:
                raise ValueError("max_load must be positive")
        if isinstance(initial_capacity, bool) or not isinstance(initial_capacity, int):
            raise TypeError("initial_capacity must be a positive integer")
        if initial_capacity <= 0:
            raise ValueError("initial_capacity must be positive")

        self._slots: list[LinearEntry[V] | None] = [None] * initial_capacity
        self._size = 0
        self.max_load = max_load
        self.last_comparisons = 0
        self._insertion_records: list[ProbeRecord] = []
        self._slot_records: list[ProbeRecord | None] = [None] * initial_capacity
        self._collision_slots = [False] * initial_capacity
        self._probe_path_slots = [False] * initial_capacity
        self.layout_version = 0

    @property
    def capacity(self) -> int:
        return len(self._slots)

    @property
    def load_factor(self) -> float:
        return self._size / self.capacity

    @property
    def slots(self) -> tuple[LinearEntry[V] | None, ...]:
        """Return a read-only snapshot of the actual slot layout."""
        return tuple(self._slots)

    @property
    def insertion_records(self) -> tuple[ProbeRecord, ...]:
        """Return paths that describe placements in the current table layout."""
        return tuple(self._insertion_records)

    @property
    def slot_records(self) -> tuple[ProbeRecord | None, ...]:
        """Return the current placement record corresponding to each slot."""
        return tuple(self._slot_records)

    @property
    def collision_slots(self) -> tuple[bool, ...]:
        """Indicate slots encountered as occupied collisions in current paths."""
        return tuple(self._collision_slots)

    @property
    def probe_path_slots(self) -> tuple[bool, ...]:
        """Indicate occupied slots traversed before a placement destination."""
        return tuple(self._probe_path_slots)

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _validate_key(key: str) -> None:
        if not isinstance(key, str):
            raise TypeError("key must be a string")

    def _calculate_hash(self, key: str, steps: list[HashStep] | None) -> int:
        self._validate_key(key)
        value = 0
        for character in key:
            previous_hash = value
            codepoint = ord(character)
            value = (_HASH_MULTIPLIER * value + codepoint) % self.capacity
            if steps is not None:
                steps.append(
                    HashStep(
                        character=character,
                        codepoint=codepoint,
                        previous_hash=previous_hash,
                        capacity=self.capacity,
                        result=value,
                    )
                )
        return value

    def hash_index(self, key: str) -> int:
        """Return the initial slot computed by the R=31 Horner hash."""
        return self._calculate_hash(key, None)

    def hash_steps(self, key: str) -> tuple[HashStep, ...]:
        """Return the calculations used to find the initial slot."""
        steps: list[HashStep] = []
        self._calculate_hash(key, steps)
        return tuple(steps)

    def _probe_existing(self, key: str) -> tuple[int | None, int, int]:
        initial_index = self.hash_index(key)
        for probe_count in range(self.capacity):
            index = (initial_index + probe_count) % self.capacity
            entry = self._slots[index]
            if entry is None:
                return None, index, probe_count + 1
            if entry.key == key:
                return index, index, probe_count + 1
        return None, initial_index, self.capacity

    def find_slot_index(self, key: str) -> int | None:
        """Return the stored key's current slot, or None when it is absent."""
        self._validate_key(key)
        found_index, _, _ = self._probe_existing(key)
        return found_index

    def get(self, key: str) -> V | None:
        self._validate_key(key)
        initial_index = self.hash_index(key)
        comparisons = 0
        for probe_count in range(self.capacity):
            index = (initial_index + probe_count) % self.capacity
            comparisons += 1
            entry = self._slots[index]
            if entry is None:
                self.last_comparisons = comparisons
                return None
            if entry.key == key:
                self.last_comparisons = comparisons
                return entry.value
        self.last_comparisons = comparisons
        return None

    def put(self, key: str, value: V) -> None:
        self._validate_key(key)
        initial_index = self.hash_index(key)
        probe_indices: list[int] = []
        collision_indices: list[int] = []

        for probe_count in range(self.capacity):
            index = (initial_index + probe_count) % self.capacity
            probe_indices.append(index)
            entry = self._slots[index]
            if entry is None:
                self._slots[index] = LinearEntry(key, value)
                self._size += 1
                self.last_comparisons = len(probe_indices)
                self._record_placement(
                    ProbeRecord(
                        key,
                        self.capacity,
                        initial_index,
                        tuple(probe_indices),
                        tuple(collision_indices),
                        index,
                    )
                )
                if self.max_load is not None and self.load_factor > self.max_load:
                    self._resize()
                return
            if entry.key == key:
                entry.value = value
                self.last_comparisons = len(probe_indices)
                return
            collision_indices.append(index)

        self.last_comparisons = self.capacity
        if self.max_load is None:
            raise OverflowError("linear probing table is full")

        self._resize()
        self.put(key, value)

    def placement_for(self, key: str) -> ProbeRecord:
        """Return the current-capacity insertion or rehash path for a key."""
        self._validate_key(key)
        for record in self._insertion_records:
            if record.key == key:
                return record
        raise KeyError(key)

    def _resize(self) -> None:
        old_entries = [entry for entry in self._slots if entry is not None]
        self._slots = [None] * (self.capacity * 2)
        self._insertion_records = []
        self._slot_records = [None] * self.capacity
        self._collision_slots = [False] * self.capacity
        self._probe_path_slots = [False] * self.capacity
        self.layout_version += 1

        for entry in old_entries:
            initial_index = self.hash_index(entry.key)
            probe_indices: list[int] = []
            collision_indices: list[int] = []
            for probe_count in range(self.capacity):
                index = (initial_index + probe_count) % self.capacity
                probe_indices.append(index)
                if self._slots[index] is None:
                    self._slots[index] = entry
                    self._record_placement(
                        ProbeRecord(
                            entry.key,
                            self.capacity,
                            initial_index,
                            tuple(probe_indices),
                            tuple(collision_indices),
                            index,
                        )
                    )
                    break
                collision_indices.append(index)

    def _record_placement(self, record: ProbeRecord) -> None:
        self._insertion_records.append(record)
        self._slot_records[record.final_index] = record
        for index in record.collision_indices:
            self._collision_slots[index] = True
        for index in record.probe_indices[:-1]:
            self._probe_path_slots[index] = True
