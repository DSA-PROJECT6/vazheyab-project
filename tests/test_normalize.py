from itertools import product
from pathlib import Path
import unittest

from vazheyab.normalize import (
    EDIT_ALPHABET,
    MAX_WORD_LENGTH,
    ZWNJ,
    is_valid_word,
    normalize_prefix,
    normalize_text,
    normalize_word,
    tokenize,
)

AR_YEH = "\u064a"          # ي
ALEF_MAKSURA = "\u0649"    # ى
AR_KAF = "\u0643"          # ك
TATWEEL = "\u0640"
FATHA, DAMMA, SHADDA, TANWIN = "\u064e", "\u064f", "\u0651", "\u064b"
ZWJ, LRM, RLM = "\u200d", "\u200e", "\u200f"


class NormalizeTests(unittest.TestCase):
    def test_mixed_edges(self):
        edge = ZWNJ + " \t" + ZWNJ + "\n"
        self.assertEqual(normalize_word(edge + "كتاب" + edge), "کتاب")
        self.assertEqual(normalize_prefix(edge), "")
        self.assertEqual(normalize_word(edge), "")

    def test_prefix_attachment(self):
        self.assertEqual(normalize_prefix("می " + ZWNJ), "می")
        self.assertEqual(normalize_prefix("می" + ZWNJ + " " + ZWNJ), "می" + ZWNJ)

    def test_mixed_edges_idempotent(self):
        edges = ["".join(p) for p in product(["", " ", "\t", ZWNJ], repeat=3)]
        for left in set(edges):
            for right in set(edges):
                raw = left + "مي" + ZWNJ * 2 + "روم" + right
                for normalize in (normalize_word, normalize_prefix):
                    once = normalize(raw)
                    self.assertEqual(normalize(once), once, repr(raw))

    def test_recompose_after_removing_zwj(self):
        raw = "e" + ZWJ + "\u0301"
        for normalize in (normalize_text, normalize_word, normalize_prefix):
            self.assertEqual(normalize(raw), "é")

    def test_all_removed_marks(self):
        marks = "".join(chr(code) for code in range(0x064B, 0x0660))
        marks += "\u0670\ufeff" + ZWJ + LRM + RLM + TATWEEL
        self.assertEqual(normalize_text("ک" + marks + "تاب"), "کتاب")

    def test_internal_space_not_joined(self):
        raw = "می" + ZWNJ + " روم"
        self.assertFalse(is_valid_word(normalize_word(raw)))
        self.assertEqual(list(tokenize(raw)), ["می", "روم"])

    def test_length_after_cleanup(self):
        raw = "ب" * 62 + ZWNJ * 4 + "ت"
        self.assertTrue(is_valid_word(normalize_word(raw)))
        self.assertFalse(is_valid_word(normalize_word(raw + "ث")))

    def test_sample_corpus_examples(self):
        path = Path(__file__).resolve().parents[1] / "data" / "sample_corpus.txt"
        words = list(tokenize(path.read_text(encoding="utf-8")))
        for word in ("می‌نویسم", "موسی", "کتاب‌ها", "محمد", "سلام", "ایران"):
            self.assertIn(word, words)
        self.assertTrue(all(is_valid_word(word) for word in words))

    def test_source_literals_are_persian_codepoints(self):
        # اگر این آزمون بشکند، حروف عربی به‌جای فارسی در آزمون‌ها تایپ شده‌اند
        self.assertEqual(ord("ک"), 0x06A9)
        self.assertEqual(ord("ی"), 0x06CC)

    def test_arabic_yeh_becomes_persian_yeh(self):
        self.assertEqual(normalize_word("عرب" + AR_YEH), "عربی")

    def test_alef_maksura_becomes_persian_yeh(self):
        self.assertEqual(normalize_word("موس" + ALEF_MAKSURA), "موسی")

    def test_arabic_kaf_becomes_persian_kaf(self):
        self.assertEqual(normalize_word(AR_KAF + "تاب"), "کتاب")

    def test_variants_map_to_same_word(self):
        self.assertEqual(
            normalize_word(AR_KAF + "تاب" + AR_YEH), normalize_word("کتابی")
        )

    def test_diacritics_removed(self):
        text = "م" + DAMMA + "ح" + FATHA + "م" + SHADDA + FATHA + "د"
        self.assertEqual(normalize_word(text), "محمد")
        self.assertEqual(normalize_word("کتاب" + TANWIN), "کتاب")

    def test_tatweel_removed(self):
        self.assertEqual(normalize_word("سل" + TATWEEL * 3 + "ام"), "سلام")

    def test_zwnj_kept_inside_word(self):
        self.assertEqual(normalize_word("می" + ZWNJ + "روم"), "می" + ZWNJ + "روم")

    def test_zwnj_runs_collapse(self):
        self.assertEqual(
            normalize_word("می" + ZWNJ * 3 + "روم"), "می" + ZWNJ + "روم"
        )

    def test_zwnj_stripped_at_word_ends(self):
        self.assertEqual(normalize_word(ZWNJ + "می" + ZWNJ), "می")
        self.assertEqual(normalize_word(ZWNJ), "")

    def test_zwj_and_direction_marks_removed(self):
        self.assertEqual(normalize_word("ک" + ZWJ + "تاب" + LRM + RLM), "کتاب")

    def test_space_is_not_zwnj(self):
        # «می روم» دو واژه است و با «می‌روم» یکی نمی‌شود
        self.assertNotEqual(
            normalize_text("می روم"), normalize_text("می" + ZWNJ + "روم")
        )

    def test_presentation_forms_are_folded(self):
        self.assertEqual(normalize_word("\ufeb3\ufee3"), "سم")  # ﺳﻤ

    def test_idempotent(self):
        raw = AR_KAF + "ت" + FATHA + "ا" + TATWEEL + "ب" + AR_YEH + ZWNJ * 2
        once = normalize_text(raw)
        self.assertEqual(normalize_text(once), once)

    def test_latin_untouched(self):
        self.assertEqual(normalize_word("Hello"), "Hello")

    def test_empty_and_whitespace(self):
        self.assertEqual(normalize_word(""), "")
        self.assertEqual(normalize_word("   "), "")

    def test_non_string_rejected(self):
        with self.assertRaises(TypeError):
            normalize_word(None)
        with self.assertRaises(TypeError):
            normalize_prefix(123)
        with self.assertRaises(TypeError):
            list(tokenize(b"abc"))

    # ------------------------------------------------------------- پیشوند
    def test_prefix_keeps_one_trailing_zwnj(self):
        self.assertEqual(normalize_prefix("می" + ZWNJ), "می" + ZWNJ)
        self.assertEqual(normalize_prefix("می" + ZWNJ * 3), "می" + ZWNJ)
        self.assertEqual(normalize_prefix(ZWNJ + "می" + ZWNJ), "می" + ZWNJ)

    def test_prefix_strips_whitespace_and_lone_zwnj(self):
        self.assertEqual(normalize_prefix("  ساخت "), "ساخت")
        self.assertEqual(normalize_prefix(ZWNJ), "")
        self.assertEqual(normalize_prefix(""), "")

    # ------------------------------------------------------------ واژه‌شکنی
    def test_tokenize_basic(self):
        self.assertEqual(
            list(tokenize("سلام، دنیا! ۱۲۳ abc")), ["سلام", "دنیا", "abc"]
        )

    def test_tokenize_normalizes(self):
        self.assertEqual(list(tokenize(AR_KAF + "تاب " + "عرب" + AR_YEH)), ["کتاب", "عربی"])

    def test_tokenize_keeps_zwnj_words(self):
        self.assertEqual(
            list(tokenize("او می" + ZWNJ + "رود.")), ["او", "می" + ZWNJ + "رود"]
        )

    def test_tokenize_drops_edge_zwnj(self):
        self.assertEqual(list(tokenize("می" + ZWNJ + " . " + ZWNJ + "رو")), ["می", "رو"])

    def test_tokenize_empty_and_symbols_only(self):
        self.assertEqual(list(tokenize("")), [])
        self.assertEqual(list(tokenize("، ؟ ! 123 ۴۵۶ " + ZWNJ)), [])

    def test_tokenize_word_at_end_of_text(self):
        self.assertEqual(list(tokenize("آخرین")), ["آخرین"])

    # --------------------------------------------------------- اعتبار واژه
    def test_is_valid_word(self):
        self.assertTrue(is_valid_word("ساخت"))
        self.assertTrue(is_valid_word("می" + ZWNJ + "روم"))
        self.assertFalse(is_valid_word(""))
        self.assertFalse(is_valid_word("ساخت مان"))
        self.assertFalse(is_valid_word("ساخت1"))
        self.assertFalse(is_valid_word(ZWNJ + "ساخت"))
        self.assertFalse(is_valid_word("ساخت" + ZWNJ))
        self.assertFalse(is_valid_word("ا" * (MAX_WORD_LENGTH + 1)))
        self.assertTrue(is_valid_word("ا" * MAX_WORD_LENGTH))
        self.assertFalse(is_valid_word(None))

    def test_edit_alphabet_is_normalized_and_unique(self):
        self.assertEqual(len(EDIT_ALPHABET), len(set(EDIT_ALPHABET)))
        for ch in EDIT_ALPHABET:
            self.assertEqual(normalize_text(ch), ch)  # حرفی که نرمال‌سازی عوضش کند نباید باشد

    def test_edit_alphabet_code_points(self):
        # الفبا به‌صورت حروف در کد نوشته شده؛ این آزمون مطمئن می‌شود حرف عربی (ك، ي) قاطی نشده
        expected = [
            0x0621, 0x0622, 0x0623, 0x0624, 0x0625, 0x0626, 0x0627, 0x0628, 0x067E, 0x062A,
            0x062B, 0x062C, 0x0686, 0x062D, 0x062E, 0x062F, 0x0630, 0x0631, 0x0632, 0x0698,
            0x0633, 0x0634, 0x0635, 0x0636, 0x0637, 0x0638, 0x0639, 0x063A, 0x0641, 0x0642,
            0x06A9, 0x06AF, 0x0644, 0x0645, 0x0646, 0x0648, 0x0647, 0x06CC, 0x200C,
        ]
        self.assertEqual([ord(c) for c in EDIT_ALPHABET], expected)


if __name__ == "__main__":
    unittest.main()
