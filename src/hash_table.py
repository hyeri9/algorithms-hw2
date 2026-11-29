"""A string-keyed hash table using Horner hashing and separate chaining."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

_INITIAL_CAPACITY = 8
_HASH_MULTIPLIER = 31

V = TypeVar("V")


@dataclass(slots=True)
class HashStep:
    """One character's contribution to a Horner hash calculation."""

    character: str
    codepoint: int
    previous_hash: int
    capacity: int
    result: int


@dataclass(slots=True)
class _Node(Generic[V]):
    key: str
    value: V
    next: _Node[V] | None = None


class HashTable(Generic[V]):
    """A hash table for string keys that resolves collisions with linked chains."""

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

        self._buckets: list[_Node[V] | None] = [None] * initial_capacity
        self._size = 0
        self.max_load = max_load
        self.last_comparisons = 0

    @property
    def capacity(self) -> int:
        return len(self._buckets)

    @property
    def load_factor(self) -> float:
        return self._size / self.capacity

    @property
    def buckets(self) -> tuple[_Node[V] | None, ...]:
        """Return the bucket heads for inspection of the actual table layout."""
        return tuple(self._buckets)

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
        """Return the bucket index produced by Horner hashing."""
        return self._calculate_hash(key, None)

    def hash_steps(self, key: str) -> tuple[HashStep, ...]:
        """Return the per-character calculation used to find a key's bucket."""
        steps: list[HashStep] = []
        self._calculate_hash(key, steps)
        return tuple(steps)

    def get(self, key: str) -> V | None:
        index = self.hash_index(key)
        node = self._buckets[index]
        comparisons = 0
        while node is not None:
            comparisons += 1
            if node.key == key:
                self.last_comparisons = comparisons
                return node.value
            node = node.next
        self.last_comparisons = comparisons
        return None

    def put(self, key: str, value: V) -> None:
        index = self.hash_index(key)
        node = self._buckets[index]
        comparisons = 0
        while node is not None:
            comparisons += 1
            if node.key == key:
                node.value = value
                self.last_comparisons = comparisons
                return
            node = node.next

        self.last_comparisons = comparisons
        self._buckets[index] = _Node(key, value, self._buckets[index])
        self._size += 1

        if self.max_load is not None and self.load_factor > self.max_load:
            self._resize()

    def _resize(self) -> None:
        old_buckets = self._buckets
        self._buckets = [None] * (len(old_buckets) * 2)

        for head in old_buckets:
            node = head
            while node is not None:
                next_node = node.next
                index = self.hash_index(node.key)
                self._buckets[index] = _Node(
                    node.key, node.value, self._buckets[index]
                )
                node = next_node
