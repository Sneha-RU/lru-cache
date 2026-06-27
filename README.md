# Thread-Safe LRU Cache with Persistent Storage

![Python](https://img.shields.io/badge/Python-3.13-blue)
![Tests](https://img.shields.io/badge/Tests-24%20Passed-brightgreen)
![License](https://img.shields.io/badge/License-MIT-green)

A Least-Recently-Used cache in Python demonstrating core computer science concepts: doubly linked list, hash map, O(1) algorithm design, thread synchronization, and disk persistence.
All public cache operations acquire the same lock, ensuring the cache remains in a consistent state even when accessed simultaneously by multiple threads.

## Features

- O(1) get, put, and delete operations
- Doubly linked list + hash map implementation
- Thread-safe using `threading.Lock`
- Automatic LRU eviction
- JSON-based persistence
- Comprehensive unit tests (24 test cases)
- Benchmark demonstrating constant-time performance

## Repository Structure

```text
lru-cache/
├── lru_cache.py
├── test_lru.py
├── benchmark.py
├── README.md
└── state.json (generated after calling save())
```

## Data structure

```
Hash map            Doubly linked list (HEAD → MRU … LRU → TAIL)
────────            ─────────────────────────────────────────────
"c" → node_c        HEAD ↔ [c,3] ↔ [b,2] ↔ [a,1] ↔ TAIL
"b" → node_b               ▲ MRU              ▲ LRU (evicted next)
"a" → node_a
```

- **get(key):** look up node in hash map → move to front. O(1).  
- **put(key, val):** add to front, evict tail if over capacity. O(1).  
- Both operations touch at most 6 pointers regardless of cache size.

## Installation

```bash
python3 -m pip install pytest
```

No other dependencies. Standard library only (`threading`, `json`, `os`).

## Implementation

The cache combines:

- Hash map for O(1) key lookup
- Doubly linked list for O(1) insertion and removal
- Sentinel head and tail nodes to simplify edge cases
- Mutex (`threading.Lock`) for thread safety
- JSON serialization for persistence

## Usage

```python
from lru_cache import LRUCache

cache = LRUCache(capacity=3)

cache.put("a", 1)
cache.put("b", 2)
cache.put("c", 3)

cache.get("a")          # 1  — "a" is now MRU
cache.put("d", 4)       # capacity hit: "b" is evicted (LRU)
cache.get("b")          # -1

# Persistence
cache.save("state.json")
cache2 = LRUCache(3)
cache2.load("state.json")   # full LRU order restored
```

## Run tests

```bash
python3 -m pytest test_lru.py -v
```

The test suite covers:

| Group | What it tests |
|---|---|
| Correctness | get, put, update, delete, clear, eviction order |
| Persistence | save/load round-trip, LRU order preserved after reload |
| Concurrency | Multiple reader and writer threads validate thread safety, capacity invariants, and state consistency under concurrent access. |

## Run benchmark

```bash
python3 benchmark.py
```

### Example Output

```text
── O(1) complexity proof ─────────────────────────────

Capacity      Time / operation

100           0.30 µs
1,000         0.33 µs
10,000        0.30 µs
100,000       0.30 µs

Throughput
≈2.6 million get/put operations per second
```

## Test Results

✔ 24/24 unit tests passed

Includes tests for:

- Cache correctness
- LRU eviction
- Delete and clear
- Persistence
- Concurrent access
- Capacity invariants

## Key design decisions

**Sentinel nodes:** `HEAD` and `TAIL` are dummy nodes that never hold real data. They eliminate all empty-list edge cases in add/remove/evict — every real node always has a valid `prev` and `next`.

**Single lock:** One `threading.Lock` protects all shared state. Simpler and correct. A read-write lock would allow concurrent reads but adds significant complexity for marginal gain at this scale.

**JSON persistence:** Human-readable, no external dependencies. Entries are serialised LRU→MRU so `load()` can re-insert them in that order and naturally restore eviction semantics.

## Complexity

| Operation | Time Complexity | Extra Space |
|---|---|---|
| get(key) | O(1) | O(1) |
| put(key, val) | O(1) | O(1) |
| delete(key) | O(1) | O(1) |
| save(path) | O(n) | O(n) |
| load(path) | O(n) | O(n) |
| Total space | — | O(capacity) |

## Future Improvements

- Read-write locking for improved read scalability
- Optional TTL (time-to-live) expiration
- Asynchronous API
- Binary persistence format
- Performance profiling under higher concurrency