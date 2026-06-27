import time
import statistics
from lru_cache import LRUCache


def timed(fn, iterations: int = 5) -> float:
    samples = []
    for _ in range(iterations):
        start = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - start)
    return statistics.median(samples)

def bench_o1(capacity: int, ops: int = 50_000) -> float:
    cache = LRUCache(capacity)
    for i in range(capacity):
        cache.put(i, i)

    def run() -> None:
        for i in range(ops):
            key = i % capacity
            cache.put(key, key)
            cache.get(key)

    elapsed = timed(run)
    return (elapsed / (ops * 2)) * 1_000_000


print("\n── O(1) complexity proof ──────────────────────────────────────")
print(f"{'Cache capacity':<20} {'µs per operation':>18}")
print("-" * 40)
for cap in [100, 1_000, 10_000, 100_000]:
    us = bench_o1(cap)
    print(f"{cap:<20,} {us:>16.2f} µs")
print()
print("If time stays roughly constant as capacity grows → O(1) confirmed.")
print("If time grew linearly with capacity → O(n).\n")


def bench_throughput(ops: int = 100_000) -> float:
    cache = LRUCache(1000)

    def run() -> None:
        for i in range(ops):
            cache.put(i % 1500, i)
            cache.get(i % 1500)

    elapsed = timed(run)
    return (ops * 2) / elapsed / 1_000_000   # Mops/s


print("── Throughput ─────────────────────────────────────────────────")
mops = bench_throughput()
print(f"Single-threaded: {mops:.1f} million get/put operations per second")
print()
print("── Quick correctness smoke-test ───────────────────────────────")

c = LRUCache(3)
c.put("a", 1)
c.put("b", 2)
c.put("c", 3)
c.get("a")
c.put("d", 4)
assert c.get("b") == -1,  "b should have been evicted"
assert c.get("a") == 1,   "a should still be present"
assert c.get("c") == 3,   "c should still be present"
assert c.get("d") == 4,   "d should be present"
print("All assertions passed — eviction order is correct.\n")

print("Run  pytest test_lru.py -v  for the full concurrent stress test.")
