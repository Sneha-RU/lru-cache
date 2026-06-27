import threading
import os
import pytest
from lru_cache import LRUCache

class TestGetPut:
    def test_get_missing_returns_minus_one(self):
        c = LRUCache(2)
        assert c.get("x") == -1

    def test_basic_put_and_get(self):
        c = LRUCache(2)
        c.put("a", 1)
        assert c.get("a") == 1

    def test_update_existing_key(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("a", 99)
        assert c.get("a") == 99
        assert len(c) == 1

    def test_capacity_one(self):
        c = LRUCache(1)
        c.put("a", 1)
        c.put("b", 2)
        assert c.get("a") == -1
        assert c.get("b") == 2

    def test_invalid_capacity_raises(self):
        with pytest.raises(ValueError):
            LRUCache(0)
        with pytest.raises(ValueError):
            LRUCache(-5)


class TestEviction:
    def test_lru_evicted_on_overflow(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.put("c", 3)
        assert c.get("a") == -1
        assert c.get("b") == 2
        assert c.get("c") == 3

    def test_get_promotes_to_mru(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.get("a")
        c.put("c", 3)
        assert c.get("a") == 1
        assert c.get("b") == -1
        assert c.get("c") == 3

    def test_update_promotes_to_mru(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.put("a", 10)
        c.put("c", 3)
        assert c.get("a") == 10
        assert c.get("b") == -1
        assert c.get("c") == 3

    def test_eviction_order_sequence(self):
        c = LRUCache(3)
        c.put(1, "one")
        c.put(2, "two")
        c.put(3, "three")
        c.put(4, "four")
        assert c.get(1) == -1
        c.get(2)
        c.put(5, "five")
        assert c.get(3) == -1
        assert c.get(4) == "four"
        assert c.get(2) == "two"
        assert c.get(5) == "five"


class TestDeleteClear:
    def test_delete_existing_key(self):
        c = LRUCache(3)
        c.put("a", 1)
        assert c.delete("a") is True
        assert c.get("a") == -1

    def test_delete_missing_key(self):
        c = LRUCache(3)
        assert c.delete("z") is False

    def test_delete_frees_capacity(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.delete("a")
        c.put("c", 3)
        assert c.get("b") == 2
        assert c.get("c") == 3

    def test_clear(self):
        c = LRUCache(3)
        c.put("a", 1)
        c.put("b", 2)
        c.clear()
        assert len(c) == 0
        assert c.get("a") == -1
        assert c.get("b") == -1


class TestContainsLen:
    def test_contains(self):
        c = LRUCache(2)
        c.put("a", 1)
        assert "a" in c
        assert "z" not in c

    def test_len(self):
        c = LRUCache(5)
        assert len(c) == 0
        c.put("a", 1)
        assert len(c) == 1
        c.put("b", 2)
        assert len(c) == 2
        c.delete("a")
        assert len(c) == 1

class TestPersistence:
    def test_save_and_load_values(self, tmp_path):
        path = str(tmp_path / "cache.json")
        c = LRUCache(3)
        c.put("x", 10)
        c.put("y", 20)
        c.put("z", 30)
        c.save(path)
        assert os.path.exists(path)

        c2 = LRUCache(3)
        c2.load(path)
        assert c2.get("x") == 10
        assert c2.get("y") == 20
        assert c2.get("z") == 30

    def test_load_restores_lru_order(self, tmp_path):
        path = str(tmp_path / "cache.json")
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.save(path)

        c2 = LRUCache(2)
        c2.load(path)
        c2.put("c", 3)
        assert c2.get("a") == -1
        assert c2.get("b") == 2
        assert c2.get("c") == 3

    def test_load_restores_capacity(self, tmp_path):
        path = str(tmp_path / "cache.json")
        LRUCache(7).save(path)
        c = LRUCache(1)
        c.load(path)
        assert c.capacity == 7

    def test_load_nonexistent_path_is_noop(self):
        c = LRUCache(3)
        c.load("/tmp/definitely_does_not_exist_xyz123.json")
        assert len(c) == 0

    def test_save_load_round_trip_large(self, tmp_path):
        path = str(tmp_path / "big.json")
        c = LRUCache(100)
        for i in range(100):
            c.put(f"key{i}", i * 10)
        c.save(path)

        c2 = LRUCache(100)
        c2.load(path)
        for i in range(100):
            assert c2.get(f"key{i}") == i * 10

class TestConcurrency:

    def test_no_exceptions_under_concurrent_load(self):
        CAPACITY    = 20
        N_THREADS   = 10
        OPS_EACH    = 100

        cache  = LRUCache(CAPACITY)
        errors = []

        def worker(tid: int) -> None:
            try:
                for i in range(OPS_EACH):
                    key = f"k{(tid * OPS_EACH + i) % 30}"
                    cache.put(key, tid * 1000 + i)
                    cache.get(key)
                    size = len(cache)
                    assert size <= CAPACITY, (
                        f"Cache exceeded capacity: {size} > {CAPACITY}"
                    )
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,))
                   for i in range(N_THREADS)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert not errors, f"Thread errors: {errors}"
        assert len(cache) <= CAPACITY

    def test_size_never_exceeds_capacity_under_unique_writes(self):
        CAPACITY       = 50
        N_THREADS      = 10
        KEYS_PER_THREAD = 20

        cache = LRUCache(CAPACITY)

        def writer(tid: int) -> None:
            for i in range(KEYS_PER_THREAD):
                cache.put(f"t{tid}_k{i}", i)

        threads = [threading.Thread(target=writer, args=(i,))
                   for i in range(N_THREADS)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(cache) == CAPACITY

    def test_mixed_readers_and_writers(self):
        cache = LRUCache(10)
        for i in range(10):
            cache.put(f"seed{i}", i)

        errors = []

        def reader() -> None:
            try:
                for i in range(200):
                    cache.get(f"seed{i % 10}")
            except Exception as exc:
                errors.append(exc)

        def writer() -> None:
            try:
                for i in range(200):
                    cache.put(f"w{i}", i)
            except Exception as exc:
                errors.append(exc)

        threads = (
            [threading.Thread(target=reader) for _ in range(5)] +
            [threading.Thread(target=writer) for _ in range(5)]
        )
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert not errors, f"Thread errors: {errors}"

    def test_concurrent_deletes_dont_corrupt_state(self):
        cache  = LRUCache(10)
        errors = []

        def put_and_delete(tid: int) -> None:
            try:
                for i in range(50):
                    key = f"shared_{i % 5}"
                    cache.put(key, tid * 100 + i)
                    cache.delete(key)
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=put_and_delete, args=(i,))
                   for i in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert not errors, f"Thread errors: {errors}"
        assert len(cache) <= 10
