# -*- coding: utf-8 -*-
"""原子写入：原子替换、并发串行、失败不留临时文件。"""
import json
import os
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import atomicio  # noqa: E402


class TestAtomicIO(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="atomicio_")

    def test_write_bytes_replace(self):
        p = os.path.join(self.d, "a.bin")
        atomicio.write_bytes(p, b"first")
        atomicio.write_bytes(p, b"second-longer")
        with open(p, "rb") as f:
            self.assertEqual(f.read(), b"second-longer")
        self.assertEqual([n for n in os.listdir(self.d) if n.startswith(".atomic-")], [])

    def test_write_json(self):
        p = os.path.join(self.d, "cfg.json")
        atomicio.write_json(p, {"名称": "测试", "n": 3})
        with open(p, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"名称": "测试", "n": 3})

    def test_copy_file(self):
        src = os.path.join(self.d, "src.bin")
        with open(src, "wb") as f:
            f.write(b"x" * 5000)
        dst = os.path.join(self.d, "sub", "dst.bin")
        atomicio.copy_file(src, dst)
        with open(dst, "rb") as f:
            self.assertEqual(f.read(), b"x" * 5000)

    def test_path_lock_serializes(self):
        p = os.path.join(self.d, "counter.json")
        atomicio.write_json(p, {"n": 0})
        lock = atomicio.path_lock(p)

        def bump():
            for _ in range(50):
                with lock:
                    with open(p, encoding="utf-8") as f:
                        n = json.load(f)["n"]
                    atomicio.write_json(p, {"n": n + 1})

        threads = [threading.Thread(target=bump) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        with open(p, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["n"], 200)

    def test_different_paths_different_locks(self):
        a = atomicio.path_lock(os.path.join(self.d, "a"))
        b = atomicio.path_lock(os.path.join(self.d, "b"))
        self.assertIsNot(a, b)


if __name__ == "__main__":
    unittest.main()
