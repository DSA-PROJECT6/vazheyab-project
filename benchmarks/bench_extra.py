"""اندازه‌گیری‌های تکمیلی برای گزارش: python benchmarks/bench_extra.py

۱) آمار لیست فرزندان و حافظه‌ی هر گره
۲) زمان complete بر حسب k و بر حسب تعداد واژه‌های زیردرخت
۳) زمان suggest بر حسب طول واژه
"""

import pathlib
import random
import sys
import time
import tracemalloc

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from bench import LETTERS, make_vocabulary  # noqa: E402
from vazheyab.engine import Engine, edits1  # noqa: E402

N = 100_000
SEED = 2026


def build(vocab):
    e = Engine()
    for rank, w in enumerate(vocab, start=1):
        e.trie.insert(w, max(1, 1_000_000 // rank))
    return e


def child_stats(trie):
    internal = children = longest = 0
    node_list = [trie._root]
    # شمارش با پیمایش بازگشتی صریح (فقط برای اسکریپت محک‌زنی)
    def visit(node):
        nonlocal internal, children, longest
        count = 0
        child = node.first_child
        while child is not None:
            count += 1
            visit(child)
            child = child.next_sibling
        if count:
            internal += 1
            children += count
            longest = max(longest, count)
    visit(trie._root)
    return internal, children / internal, longest


def timed(fn, repeat):
    start = time.perf_counter()
    for _ in range(repeat):
        fn()
    return (time.perf_counter() - start) / repeat


def main():
    rng = random.Random(SEED)
    vocab = make_vocabulary(N, rng)

    # ۱) حافظه
    tracemalloc.start()
    base = tracemalloc.get_traced_memory()[0]
    e = build(vocab)
    used = tracemalloc.get_traced_memory()[0] - base
    tracemalloc.stop()
    nodes = e.trie.node_count
    internal, mean_children, longest = child_stats(e.trie)
    print("## child-list and memory (N=%d synthetic words, alphabet=%d)" % (N, len(LETTERS)))
    print("| nodes | internal nodes | mean children | max children | bytes/node | MiB total |")
    print("|---:|---:|---:|---:|---:|---:|")
    print("| %d | %d | %.2f | %d | %.0f | %.1f |" % (
        nodes, internal, mean_children, longest, used / nodes, used / 2 ** 20))
    print()

    # ۲-الف) complete بر حسب k (زیردرخت بزرگ: پیشوند خالی = کل درخت)
    print("## complete(prefix='', k) at N=%d  (subtree = whole trie)" % N)
    print("| k | time (ms) |")
    print("|---:|---:|")
    for k in (1, 5, 20, 50, 100):
        t = timed(lambda: e.complete("", k), 3)
        print("| %d | %.1f |" % (k, t * 1e3))
    print()

    # ۲-ب) complete بر حسب تعداد واژه‌های زیردرخت (k=5)
    print("## complete(prefix, k=5) versus subtree size W")
    print("| prefix length | mean W | mean time (ms) | time per word (us) |")
    print("|---:|---:|---:|---:|")
    for plen in (4, 3, 2, 1):
        prefixes = ["".join(rng.choice(LETTERS) for _ in range(plen)) for _ in range(60)]
        prefixes = [p for p in prefixes if e.count_prefix(p) > 0]
        total_w = sum(e.count_prefix(p) for p in prefixes)
        start = time.perf_counter()
        for p in prefixes:
            e.complete(p, 5)
        elapsed = time.perf_counter() - start
        mean_w = total_w / len(prefixes)
        mean_t = elapsed / len(prefixes)
        print("| %d | %.0f | %.2f | %.2f |" % (plen, mean_w, mean_t * 1e3, mean_t / mean_w * 1e6))
    start = time.perf_counter()
    e.complete("", 5)
    elapsed = time.perf_counter() - start
    print("| 0 | %d | %.1f | %.2f |" % (len(e.trie), elapsed * 1e3, elapsed / len(e.trie) * 1e6))
    print()

    # ۳) suggest بر حسب طول واژه (یک حذف حرف)
    print("## suggest(word, k=5) versus word length L")
    print("| L (typo length = L-1) | candidates | time (ms) | time per candidate (us) | suggest_fuzzy d=2 (ms) |")
    print("|---:|---:|---:|---:|---:|")
    for length in range(3, 10):
        pool = [w for w in vocab if len(w) == length]
        typos = []
        for w in rng.sample(pool, 150):
            j = rng.randrange(length)
            typos.append(w[:j] + w[j + 1:])
        cands = sum(len(list(edits1(t))) for t in typos[:20]) / 20
        start = time.perf_counter()
        for t in typos:
            e.suggest(t, 5)
        elapsed = (time.perf_counter() - start) / len(typos)
        start = time.perf_counter()
        for t in typos[:50]:
            e.suggest_fuzzy(t, 5)
        fuzzy = (time.perf_counter() - start) / 50
        print("| %d | %.0f | %.2f | %.2f | %.2f |" % (length, cands, elapsed * 1e3, elapsed / cands * 1e6, fuzzy * 1e3))


    # ۴) سهم گره‌هایی که جست‌وجوی تقریبی واقعاً می‌بیند (اثر هرس)
    from vazheyab import trie as trie_module
    visited = [0]
    original = trie_module.Trie._fuzzy_walk

    def counting(self, node, text, word, prev_row, max_dist, found):
        visited[0] += 1
        return original(self, node, text, word, prev_row, max_dist, found)

    trie_module.Trie._fuzzy_walk = counting
    try:
        pool = [w for w in vocab if len(w) == 6]
        typos = []
        for w in rng.sample(pool, 40):
            j = rng.randrange(6)
            typos.append(w[:j] + w[j + 1:])
        print()
        print("## Trie.fuzzy: fraction of nodes visited (typo length 5, N=%d)" % N)
        print("| max distance | mean nodes visited | fraction of all nodes |")
        print("|---:|---:|---:|")
        for dist in (1, 2):
            visited[0] = 0
            for t in typos:
                e.trie.fuzzy(t, dist)
            mean = visited[0] / len(typos)
            print("| %d | %.0f | %.1f%% |" % (dist, mean, 100 * mean / e.trie.node_count))
    finally:
        trie_module.Trie._fuzzy_walk = original


if __name__ == "__main__":
    main()
