"""انتخاب k نتیجه‌ی برتر با یک آرایه‌ی مرتب (بدون heapq).

یک فهرست مرتب (بهترین اول) با حداکثر k عضو نگه می‌داریم. هر نامزد تازه:
  ۱) اگر فهرست پر است و نامزد از آخرین عضو بهتر نیست، همان‌جا رد می‌شود (O(1)).
  ۲) وگرنه از انتها به عقب می‌رویم تا جای مرتبش پیدا شود، درج می‌شود و اگر فهرست
     از k بیشتر شد، بدترین عضو (آخری) حذف می‌شود (O(k)).

«بهتر» یعنی بسامد بیشتر؛ در بسامد برابر، واژه‌ای که نقطه‌کدش کوچک‌تر است.
پس ترتیب نهایی کاملاً قطعی است.

پیچیدگی: بدترین حالت O(k) برای هر نامزد؛ ولی با k کوچک (مثلاً ۵) و چون بیشتر
نامزدها در گام ۱ رد می‌شوند، در عمل تقریباً O(1) برای هر نامزد است.
"""


def _better(a, b):
    """آیا جفت a=(بسامد، واژه) از b بهتر است؟"""
    return a[0] > b[0] or (a[0] == b[0] and a[1] < b[1])


class TopK:
    def __init__(self, k):
        if not isinstance(k, int) or isinstance(k, bool):
            raise TypeError("k باید عدد صحیح باشد")
        if k < 1:
            raise ValueError("k باید دست‌کم ۱ باشد")
        self._k = k
        self._items = []  # [(بسامد، واژه)] بهترین اول

    def __len__(self):
        return len(self._items)

    def push(self, word, freq):
        item = (freq, word)
        items = self._items
        if len(items) == self._k and not _better(item, items[-1]):
            return  # از آخرین نتیجه بهتر نیست
        pos = len(items)
        while pos > 0 and _better(item, items[pos - 1]):
            pos -= 1
        items.insert(pos, item)
        if len(items) > self._k:
            del items[-1]  # بدترین عضو را کنار می‌گذاریم

    def results(self):
        """فهرست [(واژه، بسامد)] از بهترین به بدترین."""
        return [(word, freq) for freq, word in self._items]
