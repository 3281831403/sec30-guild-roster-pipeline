"""Bounded store for assembled result lists.

The store is keyed by the fully normalised condition (guild, floor rank,
since, limit), so two conditions that differ in any facet never alias.  When
the resident count reaches the capacity the least recently used resident is
evicted; capacity ``0`` disables memoisation entirely while still counting
misses.

Values are never handed out by reference: both :meth:`get` and :meth:`put`
copy the hit dictionaries, so a caller that appends to, deletes from or
mutates a returned list cannot poison the next answer for the same
condition.
"""

from __future__ import annotations

from collections import OrderedDict


class Cache:
    """A small LRU key/value store with a bounded resident count."""

    def __init__(self, capacity=8):
        self.capacity = int(capacity)
        self._data = OrderedDict()
        self.hits = 0
        self.misses = 0

    @staticmethod
    def _copy(value):
        return [dict(hit) for hit in value]

    def get(self, key):
        if key in self._data:
            self.hits += 1
            self._data.move_to_end(key)
            return self._copy(self._data[key])
        self.misses += 1
        return None

    def put(self, key, value):
        if self.capacity <= 0:
            return
        stored = self._copy(value)
        if key in self._data:
            self._data[key] = stored
            self._data.move_to_end(key)
            return
        if len(self._data) >= self.capacity:
            self._data.popitem(last=False)
        self._data[key] = stored

    def stats(self):
        return {
            "hits": self.hits,
            "misses": self.misses,
            "size": len(self._data),
        }

    def keys(self):
        """Deterministic rendering of the resident keys."""
        return sorted(repr(key) for key in self._data)

    def __len__(self):
        return len(self._data)
