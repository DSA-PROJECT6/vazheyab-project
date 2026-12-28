"""نرمال‌سازی متن فارسی و شکستن متن به واژه‌ها.

سیاست‌ها:

* متن ابتدا با NFKC نرمال می‌شود (شکل‌های نمایشی عربی مثل «ﻣ» به حرف پایه برمی‌گردند).
* «ي» و «ى» به «ی» و «ك» به «ک» تبدیل می‌شوند.
* اعراب (U+064B..U+065F)، الف خنجری (U+0670) و کشیده (U+0640) حذف می‌شوند.
* نیم‌فاصله (ZWNJ) جزئی از واژه است: تکرارهایش یکی و از دو سر واژه برداشته می‌شود.
  پس «می‌روم» یک واژه است و با «می روم» (دو واژه) یکی نیست.
* ZWJ، علامت‌های جهت (LRM/RLM) و BOM حذف می‌شوند.
* نویسه‌ی واژه = هر حرف یونیکد (str.isalpha) یا نیم‌فاصله. ارقام و علائم نگارشی
  جداکننده‌ی واژه‌اند.
"""

import unicodedata

ZWNJ = "\u200c"
PERSIAN_YEH = "\u06cc"  # ی
PERSIAN_KAF = "\u06a9"  # ک

# طول بیشینه‌ی یک واژه. واژه‌های بلندتر (مثلاً رشته‌های بی‌معنی در پیکره) نادیده
# گرفته می‌شوند تا پیمایش بازگشتی درخت هرگز به حد بازگشت پایتون نرسد.
MAX_WORD_LENGTH = 64

# حروف فارسی (۳۸ حرف) + نیم‌فاصله؛ برای تولید ویرایش‌های درج و جایگزینی.
EDIT_ALPHABET = "ءآأؤإئابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی" + ZWNJ


def _require_str(value):
    if not isinstance(value, str):
        raise TypeError("ورودی باید رشته (str) باشد، نه %s" % type(value).__name__)


def _map_char(ch):
    """یک نویسه را به شکل استاندارد برمی‌گرداند ("" یعنی حذف شود)."""
    code = ord(ch)
    if code == 0x064A or code == 0x0649:  # ي ى -> ی
        return PERSIAN_YEH
    if code == 0x0643:  # ك -> ک
        return PERSIAN_KAF
    if code == 0x0640 or 0x064B <= code <= 0x065F or code == 0x0670:  # کشیده و اعراب
        return ""
    if code in (0x200D, 0x200E, 0x200F, 0xFEFF):  # ZWJ، LRM، RLM، BOM
        return ""
    return ch  # شامل نیم‌فاصله


def normalize_text(text):
    """نرمال‌سازی نویسه‌به‌نویسه‌ی یک متن دلخواه (بدون واژه‌شکنی)."""
    _require_str(text)
    text = unicodedata.normalize("NFKC", text)
    return "".join(_map_char(ch) for ch in text)


def _clean_token(token):
    """تکرارهای نیم‌فاصله را یکی می‌کند و آن را از دو سر واژه برمی‌دارد."""
    while ZWNJ + ZWNJ in token:
        token = token.replace(ZWNJ + ZWNJ, ZWNJ)
    return token.strip(ZWNJ)


def normalize_word(text):
    """شکل استاندارد یک واژه (برای درج و جست‌وجو)."""
    return _clean_token(normalize_text(text).strip())


def normalize_prefix(text):
    """شکل استاندارد یک پیشوند.

    مثل normalize_word است، با این تفاوت که یک نیم‌فاصله‌ی پایانی حفظ می‌شود
    (پیشوند «می‌» باید به «می‌روم» برسد، نه به «میوه»).
    """
    text = normalize_text(text).strip()
    trailing = text.endswith(ZWNJ)
    text = _clean_token(text)
    return text + ZWNJ if trailing and text else text


def is_valid_word(word):
    """آیا word یک واژه‌ی معتبر (و از قبل نرمال‌شده) برای درج در فرهنگ است؟"""
    if not isinstance(word, str) or not word or len(word) > MAX_WORD_LENGTH:
        return False
    if word[0] == ZWNJ or word[-1] == ZWNJ or ZWNJ + ZWNJ in word:
        return False
    for ch in word:
        if not (ch.isalpha() or ch == ZWNJ):
            return False
    return True


def tokenize(text):
    """متن را نرمال می‌کند و واژه‌ها را یکی‌یکی (با generator) برمی‌گرداند."""
    text = normalize_text(text)
    start = -1
    for i in range(len(text)):
        ch = text[i]
        if ch.isalpha() or ch == ZWNJ:
            if start < 0:
                start = i
        elif start >= 0:
            token = _clean_token(text[start:i])
            if token:
                yield token
            start = -1
    if start >= 0:
        token = _clean_token(text[start:])
        if token:
            yield token
