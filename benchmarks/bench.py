"""محک‌زنی تجربی: python benchmarks/bench.py [--sizes 5000 20000 50000 100000]

پیکره‌ی مصنوعی با بذر ثابت ساخته می‌شود (تکرارپذیر). بسامدها زیپف‌مانند هستند.
اعداد وابسته به ماشین‌اند؛ نسبت‌ها و شیب رشد مهم‌اند، نه مقدار مطلق. پیکره‌ی
واقعی فارسی اشتراک پیشوندی بیشتری دارد و زیردرخت‌ها در آن بزرگ‌تر است.
"""

import argparse
import pathlib
import random
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from vazheyab.engine import Engine  # noqa: E402

LETTERS = "".join(chr(c) for c in (
    0x0627, 0x0628, 0x067E, 0x062A, 0x062C, 0x062F, 0x0631, 0x0632, 0x0633,
    0x0634, 0x06A9, 0x06AF, 0x0644, 0x0645, 0x0646, 0x0648, 0x0647, 0x06CC,
))


def make_vocabulary(n, rng):
    words = set()
    while len(words) < n:
        length = rng.randint(3, 9)
        words.add("".join(rng.choice(LETTERS) for _ in range(length)))
    words = sorted(words)
    rng.shuffle(words)
    return words


def timed(fn, repeat):
    start = time.perf_counter()
    for _ in range(repeat):
        fn()
    return (time.perf_counter() - start) / repeat


def run(size, seed):
    rng = random.Random(seed)
    vocab = make_vocabulary(size, rng)

    engine = Engine()
    start = time.perf_counter()
    for rank, word in enumerate(vocab, start=1):
        engine.trie.insert(word, max(1, 1_000_000 // rank))
    build = time.perf_counter() - start

    probes = [rng.choice(vocab) for _ in range(2000)]
    idx = iter(range(10 ** 9))
    lookup = timed(lambda: engine.trie.frequency(probes[next(idx) % 2000]), 20000)

    prefixes2 = ["".join(rng.choice(LETTERS) for _ in range(2)) for _ in range(300)]
    prefixes3 = ["".join(rng.choice(LETTERS) for _ in range(3)) for _ in range(300)]
    i2, i3 = iter(range(10 ** 9)), iter(range(10 ** 9))
    complete2 = timed(lambda: engine.complete(prefixes2[next(i2) % 300], 5), 300)
    complete3 = timed(lambda: engine.complete(prefixes3[next(i3) % 300], 5), 300)

    typos = []
    while len(typos) < 300:  # حذف یک حرف از واژه‌ای که طولش دست‌کم ۵ است
        w = rng.choice(vocab)
        if len(w) >= 5:
            j = rng.randrange(len(w))
            typos.append(w[:j] + w[j + 1:])
    it = iter(range(10 ** 9))
    suggest = timed(lambda: engine.suggest(typos[next(it) % 300], 5), 300)

    return {
        "n": size,
        "nodes": engine.trie.node_count,
        "build_s": build,
        "lookup_us": lookup * 1e6,
        "complete2_ms": complete2 * 1e3,
        "complete3_ms": complete3 * 1e3,
        "suggest_ms": suggest * 1e3,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", type=int, nargs="+", default=[5000, 20000, 50000, 100000])
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    print("| واژه‌ها | گره‌ها | ساخت (s) | جست‌وجوی یک واژه (µs) | complete پیشوند ۲حرفی (ms) | complete پیشوند ۳حرفی (ms) | suggest (ms) |")
    print("|---:|---:|---:|---:|---:|---:|---:|")
    for size in args.sizes:
        r = run(size, args.seed)
        print("| {n:,} | {nodes:,} | {build_s:.2f} | {lookup_us:.1f} | {complete2_ms:.2f} | {complete3_ms:.2f} | {suggest_ms:.2f} |".format(**r))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
