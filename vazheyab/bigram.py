"""پیشنهاد واژه‌ی بعدی با جفت‌واژه‌ها (bigram) — ویژگی امتیازی.

جفت‌واژه‌های پیاپی یک خط در یک Trie جدا ذخیره می‌شوند با کلید «واژه‌ی‌اول فاصله
واژه‌ی‌دوم» و بسامد = تعداد دفعات دیده‌شدن آن جفت. چون هیچ واژه‌ای فاصله ندارد،
همه‌ی جفت‌هایی که با «واژه‌ی‌اول فاصله» شروع می‌شوند همان واژه‌های بعدیِ آن واژه‌اند؛
پس «واژه‌ی بعدی» دقیقاً همان تکمیل خودکار روی این Trie است (از همان TopK استفاده می‌شود).

هشدار حافظه: تعداد جفت‌ها از تعداد واژه‌ها خیلی بیشتر است؛ این بخش فقط وقتی ساخته
می‌شود که Engine(bigrams=True) یا گزینه‌ی --bigram داده شود.
"""

from .topk import TopK
from .trie import Trie


class BigramModel:
    def __init__(self):
        self.pairs = Trie()

    def add_line(self, tokens):
        """جفت‌های پیاپی واژه‌های یک خط را می‌شمارد."""
        iterator = iter(tokens)

        try:
            previous = next(iterator)
        except StopIteration:
            return

        for current in iterator:
            self.pairs.insert(previous + " " + current)
            previous = current

    def next_words(self, word, k=5):
        """k واژه‌ی پربسامدی که بعد از word آمده‌اند."""
        prefix = word + " "
        top = TopK(k)

        for key, freq in self.pairs.items(prefix):
            top.push(key[len(prefix):], freq)

        return top.results()