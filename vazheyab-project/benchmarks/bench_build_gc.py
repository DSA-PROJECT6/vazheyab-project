"""زمان ساخت درخت به‌ازای هر واژه، با زباله‌روب (GC) پایتون روشن و خاموش.

python benchmarks/bench_build_gc.py

تحلیل نظری می‌گوید هزینه‌ی هر درج به تعداد واژه‌های درخت بستگی ندارد (O(L·σ)). اگر
زمان به‌ازای هر واژه با بزرگ‌شدن فرهنگ بالا برود و با خاموش‌کردن GC برنگردد، مشکل از
الگوریتم است؛ اگر با خاموش‌کردن GC از بین برود، مشکل از زباله‌روب است.
"""

import gc
import pathlib
import random
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from bench import make_vocabulary  # noqa: E402
from vazheyab.trie import Trie  # noqa: E402


def best_build_time(vocab, reps, gc_off):
    times = []
    for _ in range(reps):
        if gc_off:
            gc.disable()
        trie = Trie()
        start = time.perf_counter()
        for rank, word in enumerate(vocab, start=1):
            trie.insert(word, max(1, 1_000_000 // rank))
        times.append(time.perf_counter() - start)
        gc.enable()
        del trie
        gc.collect()
    return min(times)


def main():
    print("| words | GC on (us/word) | GC off (us/word) |")
    print("|---:|---:|---:|")
    for n, reps in ((5000, 10), (20000, 6), (50000, 4), (100000, 3)):
        vocab = make_vocabulary(n, random.Random(2026))
        on = best_build_time(vocab, reps, False)
        off = best_build_time(vocab, reps, True)
        print("| %s | %.1f | %.1f |" % (format(n, ","), on / n * 1e6, off / n * 1e6))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
