# -*- coding: utf-8 -*-
"""统一测试入口：每个测试模块一个独立进程，逐个跑完再汇总。

为什么不能直接 `python -m unittest discover`：
    tests/ 下多数模块在 import 期就把 config.DB_PATH 指到自己的临时库并 db.init()。
    discover 会先把所有模块 import 完再依次执行，于是只有"最后一个被 import 的模块"
    的临时库生效，其余模块的 fixture 全部落空 —— 表现是一堆莫名其妙的 None 下标、
    计数不符。单文件运行永远是绿的，合起来跑就红，很容易被误判成回归。

用法：
    python tools/run_tests.py                 # 全部模块
    python tools/run_tests.py binder spec     # 只跑名字含 binder / spec 的模块
    python tools/run_tests.py -v              # 保留每个模块的完整输出
    python tools/run_tests.py --fail-fast     # 第一个红就停

退出码：全绿 0，有红 1。
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(ROOT, "tests")
RAN_RE = re.compile(r"^Ran (\d+) tests? in ([\d.]+)s", re.M)


def discover():
    out = []
    for fn in sorted(os.listdir(TESTS)):
        if fn.startswith("test_") and fn.endswith(".py"):
            out.append(fn[:-3])
    return out


def run_one(mod, verbose=False):
    t0 = time.time()
    p = subprocess.run([sys.executable, "-m", "unittest", mod],
                       cwd=TESTS, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    cost = time.time() - t0
    raw = (p.stdout or "") + (p.stderr or "")
    m = RAN_RE.search(raw)
    ran = int(m.group(1)) if m else 0
    ok = p.returncode == 0
    if verbose or not ok:
        print(raw.rstrip())
    return {"mod": mod, "ran": ran, "ok": ok, "cost": cost, "raw": raw}


def main(argv):
    verbose = "-v" in argv or "--verbose" in argv
    fail_fast = "--fail-fast" in argv
    picks = [a for a in argv if not a.startswith("-")]
    mods = discover()
    if picks:
        mods = [m for m in mods if any(k in m for k in picks)]
        if not mods:
            print("[run_tests] 没有匹配的模块: " + ", ".join(picks))
            return 2

    print("[run_tests] %d 个模块，逐进程执行" % len(mods))
    results, bad = [], []
    for m in mods:
        sys.stdout.write("  %-26s ... " % m)
        sys.stdout.flush()
        r = run_one(m, verbose)
        results.append(r)
        print(("OK   %2d 项 %5.1fs" % (r["ran"], r["cost"])) if r["ok"]
              else ("FAIL %2d 项 %5.1fs" % (r["ran"], r["cost"])))
        if not r["ok"]:
            bad.append(r["mod"])
            if fail_fast:
                break

    total = sum(r["ran"] for r in results)
    cost = sum(r["cost"] for r in results)
    print("-" * 52)
    print("[run_tests] 合计 %d 项 / %d 模块 / %.1fs" % (total, len(results), cost))
    if bad:
        print("[run_tests] 失败模块 %d 个: %s" % (len(bad), ", ".join(bad)))
        return 1
    print("[run_tests] 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
