"""موتور واژه‌یاب: بارگذاری پیکره، تکمیل خودکار، پیشنهاد املایی، یادگیری و ذخیره."""

from collections import namedtuple

from .bigram import BigramModel
from .normalize import (
    EDIT_ALPHABET,
    MAX_WORD_LENGTH,
    is_valid_word,
    normalize_prefix,
    normalize_word,
    tokenize,
)
from .topk import TopK
from .trie import Trie

HEADER = "#vazheyab v1"

Stats = namedtuple("Stats", ["words", "nodes"])


class FormatError(ValueError):
    """فایل فرهنگ ذخیره‌شده قالب درستی ندارد."""


def _check_k(k):
    if not isinstance(k, int) or isinstance(k, bool):
        raise TypeError("k باید عدد صحیح باشد")
    if k < 1:
        raise ValueError("k باید دست‌کم ۱ باشد")


def edits1(word):
    """همه‌ی رشته‌های با فاصله‌ی ویرایشی ۱ از word (ممکن است تکراری باشند).

    چهار ویرایش: حذف، جابه‌جایی دو نویسه‌ی کنار هم، جایگزینی و درج.
    تعداد خروجی برای واژه‌ای به طول n: 2·n·A + n + A − 1 (A = اندازه‌ی الفبا).
    """
    n = len(word)
    for i in range(n):  # حذف
        yield word[:i] + word[i + 1:]
    for i in range(n - 1):  # جابه‌جایی
        yield word[:i] + word[i + 1] + word[i] + word[i + 2:]
    for i in range(n):  # جایگزینی
        for ch in EDIT_ALPHABET:
            if ch != word[i]:
                yield word[:i] + ch + word[i + 1:]
    for i in range(n + 1):  # درج
        for ch in EDIT_ALPHABET:
            yield word[:i] + ch + word[i:]


class Engine:
    def __init__(self, bigrams=False):
        self.trie = Trie()
        self.bigrams = BigramModel() if bigrams else None

    # ------------------------------------------------------------ فرهنگ و پیکره
    def add_word(self, text, freq=1):
        """واژه را نرمال می‌کند و با بسامد freq درج می‌کند؛ شکل نرمال را برمی‌گرداند."""
        word = normalize_word(text)
        if not is_valid_word(word):
            raise ValueError(
                "واژه‌ی نامعتبر: فقط حروف و نیم‌فاصله، حداکثر %d نویسه" % MAX_WORD_LENGTH
            )
        self.trie.insert(word, freq)
        return word

    def delete_word(self, text):
        word = normalize_word(text)
        return bool(word) and self.trie.delete(word)

    def frequency(self, text):
        word = normalize_word(text)
        return self.trie.frequency(word) if word else 0

    def count_prefix(self, prefix):
        return self.trie.count_prefix(normalize_prefix(prefix))

    def load_corpus(self, path):
        """پیکره را می‌خواند و بسامد هر واژه را در گره‌ی پایانی‌اش می‌شمارد.

        فایل خط‌به‌خط خوانده می‌شود. واژه‌های بلندتر از MAX_WORD_LENGTH نادیده
        گرفته می‌شوند. تعداد واژه‌های خوانده‌شده را برمی‌گرداند.
        """
        count = 0
        track_bigrams = self.bigrams is not None
        with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
            for line in f:
                tokens = [] if track_bigrams else None
                for token in tokenize(line):
                    if len(token) <= MAX_WORD_LENGTH:
                        self.trie.insert(token)
                        count += 1
                        if track_bigrams:
                            tokens.append(token)
                if track_bigrams:
                    self.bigrams.add_line(tokens)
        return count

    def stats(self):
        return Stats(len(self.trie), self.trie.node_count)

    # ---------------------------------------------------------- تکمیل خودکار
    def complete(self, prefix, k=5):
        """k تکمیل پربسامد برای prefix: [(واژه، بسامد)] از بهترین به بدترین.

        فقط زیردرخت prefix پیمایش می‌شود. پیچیدگی: O(P·σ + S·L) برای پیمایش
        (S = گره‌های زیردرخت) به‌اضافه‌ی هزینه‌ی TopK برای هر واژه‌ی زیردرخت.
        """
        _check_k(k)
        top = TopK(k)
        for word, freq in self.trie.items(normalize_prefix(prefix)):
            top.push(word, freq)
        return top.results()

    # ---------------------------------------------------------- پیشنهاد املایی
    def suggest(self, text, k=5):
        """واژه‌های موجود با فاصله‌ی ویرایشی ۱ از text، به ترتیب بسامد.

        خود واژه هرگز در نتیجه نیست. هر نامزد دقیقاً یک بار می‌آید.
        هزینه: (2nA + n + A − 1) نامزد، و جست‌وجوی هرکدام در درخت.
        """
        _check_k(k)
        word = normalize_word(text)
        if not word:
            raise ValueError("واژه‌ی خالی")
        top = TopK(k)
        seen = set()  # جلوگیری از جست‌وجوی دوباره و درج تکراری در O(1)
        for cand in edits1(word):
            if not cand or cand == word or cand in seen:
                continue
            seen.add(cand)
            freq = self.trie.frequency(cand)
            if freq > 0:
                top.push(cand, freq)
        return top.results()

    def suggest_fuzzy(self, text, k=5, max_dist=2):
        """پیشنهاد املایی تا فاصله‌ی max_dist (امتیازی): [(واژه، بسامد، فاصله)].

        نزدیک‌ترها اول می‌آیند؛ در یک فاصله‌ی برابر، پربسامدتر اول.
        فاصله‌ی Levenshtein است، پس جابه‌جایی دو حرف کنار هم فاصله‌ی ۲ حساب می‌شود.
        """
        _check_k(k)
        word = normalize_word(text)
        if not word:
            raise ValueError("واژه‌ی خالی")
        found = self.trie.fuzzy(word, max_dist)
        if max_dist == 0 or not found:
            return []
        by_dist = {}
        for cand, d, freq in found:
            if d >= 1:
                by_dist.setdefault(d, []).append((cand, freq))
        results = []
        for dist in sorted(by_dist):
            remaining = k - len(results)
            if remaining == 0:
                break
            top = TopK(remaining)
            for cand, freq in by_dist[dist]:
                top.push(cand, freq)
            for cand, freq in top.results():
                results.append((cand, freq, dist))
        return results

    # -------------------------------------------------- واژه‌ی بعدی (امتیازی)
    def next_words(self, text, k=5):
        """k واژه‌ی پربسامدی که بعد از text آمده‌اند: [(واژه، بسامد)]."""
        _check_k(k)
        if self.bigrams is None:
            raise ValueError("bigram فعال نیست (Engine(bigrams=True) یا --bigram)")
        word = normalize_word(text)
        if not word:
            raise ValueError("واژه‌ی خالی")
        return self.bigrams.next_words(word, k)

    # -------------------------------------------------------- یادگیری از کاربر
    def learn(self, text):
        """انتخاب کاربر: بسامد واژه‌ی موجود را ۱ واحد زیاد می‌کند و مقدار تازه را می‌دهد."""
        word = normalize_word(text)
        if not word or self.trie.frequency(word) == 0:
            raise KeyError(word)
        self.trie.insert(word, 1)
        return self.trie.frequency(word)

    # ------------------------------------------------------ ذخیره و بارگذاری
    def save(self, path):
        """هر خط: «واژه ⇥ بسامد» به ترتیب الفبایی، پس از یک سطر سرآیند."""
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(HEADER + "\n")
            for word, freq in self.trie.items():
                f.write("%s\t%d\n" % (word, freq))
        return len(self.trie)

    def load(self, path):
        """درخت را از روی فایل ذخیره‌شده از نو می‌سازد و جای درخت فعلی می‌گذارد.

        اگر فایل خراب باشد FormatError پرتاب می‌شود و درخت فعلی دست‌نخورده می‌ماند
        (اول در یک درخت تازه ساخته می‌شود). bigramها ذخیره نمی‌شوند.
        """
        fresh = Trie()
        with open(path, "r", encoding="utf-8-sig") as f:
            if f.readline().strip() != HEADER:
                raise FormatError("سرآیند فایل نادرست است (انتظار %r)" % HEADER)
            for lineno, line in enumerate(f, start=2):
                line = line.strip()
                if not line:
                    continue
                word, tab, freq_text = line.partition("\t")
                if not tab or not freq_text.isdecimal() or int(freq_text) < 1:
                    raise FormatError("خط %d: قالب «واژه ⇥ بسامد» رعایت نشده" % lineno)
                word = normalize_word(word)
                if not is_valid_word(word):
                    raise FormatError("خط %d: واژه‌ی نامعتبر" % lineno)
                fresh.insert(word, int(freq_text))
        self.trie = fresh
        return len(fresh)
