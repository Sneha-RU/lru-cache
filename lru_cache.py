import threading
import json
import os
from typing import Any, Optional

class _Node:
    """
    One node in the doubly linked list.
    __slots__ avoids per-instance __dict__ overhead.
    """
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key: Any = None, value: Any = None) -> None:
        self.key   = key
        self.value = value
        self.prev: Optional["_Node"] = None
        self.next: Optional["_Node"] = None


class LRUCache:
    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError(f"capacity must be > 0, got {capacity}")

        self.capacity = capacity
        self._map: dict = {}
        self._lock = threading.Lock()
        self._head = _Node()
        self._tail = _Node()
        self._head.next = self._tail
        self._tail.prev = self._head

    def get(self, key: Any) -> Any:
        with self._lock:
            if key not in self._map:
                return -1
            node = self._map[key]
            self._move_to_front(node)
            return node.value

    def put(self, key: Any, value: Any) -> None:
        with self._lock:
            if key in self._map:
                node = self._map[key]
                node.value = value
                self._move_to_front(node)
            else:
                node = _Node(key, value)
                self._map[key] = node
                self._add_to_front(node)
                if len(self._map) > self.capacity:
                    self._evict_lru()

    def delete(self, key: Any) -> bool:
        with self._lock:
            if key not in self._map:
                return False
            self._remove_node(self._map.pop(key))
            return True

    def clear(self) -> None:
        with self._lock:
            self._map.clear()
            self._head.next = self._tail
            self._tail.prev = self._head

    def __len__(self) -> int:
        with self._lock:
            return len(self._map)

    def __contains__(self, key: Any) -> bool:
        with self._lock:
            return key in self._map

    def __repr__(self) -> str:
        with self._lock:
            items = self._ordered_mru_to_lru()
        pairs = ", ".join(f"{k!r}:{v!r}" for k, v in items)
        return f"LRUCache(capacity={self.capacity}, [{pairs}])"

    def save(self, path: str) -> None:
        with self._lock:
            ordered_lru_first = list(reversed(self._ordered_mru_to_lru()))

        with open(path, "w", encoding="utf-8") as fh:
            json.dump(
                {"capacity": self.capacity, "entries": ordered_lru_first},
                fh,
                indent=2,
            )

    def load(self, path: str) -> None:
        if not os.path.exists(path):
            return

        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)

        with self._lock:
            self._map.clear()
            self._head.next = self._tail
            self._tail.prev = self._head
            self.capacity = data["capacity"]

            for key, value in data["entries"]:
                node = _Node(key, value)
                self._map[key] = node
                self._add_to_front(node)

    def _add_to_front(self, node: _Node) -> None:
        node.prev        = self._head
        node.next        = self._head.next
        self._head.next.prev = node
        self._head.next  = node

    def _remove_node(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _move_to_front(self, node: _Node) -> None:
        self._remove_node(node)
        self._add_to_front(node)

    def _evict_lru(self) -> None:
        lru_node = self._tail.prev
        self._remove_node(lru_node)
        del self._map[lru_node.key]

    def _ordered_mru_to_lru(self) -> list:
        result = []
        node = self._head.next
        while node is not self._tail:
            result.append((node.key, node.value))
            node = node.next
        return result
