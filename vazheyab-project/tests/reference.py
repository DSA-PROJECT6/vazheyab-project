"""پیاده‌سازی مرجعِ ساده برای آزمون‌های تفاضلی (بدون هیچ ربطی به Trie)."""


def levenshtein(a, b):
    """فاصله‌ی ویرایشی (درج، حذف، جایگزینی) با جدول کلاسیک."""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i]
        for j, cb in enumerate(b, start=1):
            cur.append(min(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]
