import os
import random
import tempfile
import unittest

from tests.reference import levenshtein
from vazheyab.engine import Engine, FormatError, HEADER, edits1
from vazheyab.normalize import EDIT_ALPHABET, ZWNJ

AR_YEH, AR_KAF = "\u064a", "\u0643"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, "data", "sample_corpus.txt")


def make_engine(pairs):
    e = Engine()
    for word, freq in pairs:
        e.add_word(word, freq)
    return e


class CorpusTests(unittest.TestCase):
    def _write(self, directory, text, name="c.txt", encoding="utf-8"):
        path = os.path.join(directory, name)
        with open(path, "w", encoding=encoding) as f:
            f.write(text)
        return path

    def test_counts_frequencies(self):
        with tempfile.TemporaryDirectory() as d:
            e = Engine()
            count = e.load_corpus(self._write(d, "ساخت ساخت ساز\nساخت، ساز! درخت"))
            self.assertEqual(count, 6)
            self.assertEqual(e.frequency("ساخت"), 3)
            self.assertEqual(e.frequency("ساز"), 2)
            self.assertEqual(e.frequency("درخت"), 1)
            self.assertEqual(len(e.trie), 3)

    def test_arabic_and_persian_variants_are_counted_together(self):
        with tempfile.TemporaryDirectory() as d:
            e = Engine()
            e.load_corpus(self._write(d, "کتاب " + AR_KAF + "تاب " + "کتاب" + "\u064f"))
            self.assertEqual(e.frequency("کتاب"), 3)
            self.assertEqual(len(e.trie), 1)

    def test_empty_corpus(self):
        with tempfile.TemporaryDirectory() as d:
            e = Engine()
            self.assertEqual(e.load_corpus(self._write(d, "")), 0)
            self.assertEqual(len(e.trie), 0)

    def test_bom_is_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            e = Engine()
            e.load_corpus(self._write(d, "ساخت", encoding="utf-8-sig"))
            self.assertEqual(e.frequency("ساخت"), 1)

    def test_overlong_tokens_are_skipped_not_inserted(self):
        with tempfile.TemporaryDirectory() as d:
            e = Engine()
            count = e.load_corpus(self._write(d, "ساخت " + "ا" * 5000 + " ساز"))
            self.assertEqual(count, 2)  # واژه‌ی بیش‌ازحد بلند شمرده نمی‌شود
            self.assertEqual(len(e.trie), 2)

    def test_missing_file_raises(self):
        with self.assertRaises(OSError):
            Engine().load_corpus("/no/such/file.txt")

    def test_sample_corpus_loads(self):
        e = Engine()
        count = e.load_corpus(SAMPLE)
        self.assertGreater(count, 100)
        self.assertEqual(e.frequency("ساختمان"), 6)  # شمارش مستقل: ۶ رخداد در فایل
        self.assertEqual(e.frequency("سلام"), 1)     # کشیده حذف شده
        self.assertEqual(e.frequency("محمد"), 1)     # اعراب حذف شده
        self.assertTrue(e.trie.check_invariants())


class AddWordTests(unittest.TestCase):
    def test_add_word_normalizes(self):
        e = Engine()
        self.assertEqual(e.add_word(AR_KAF + "تاب" + AR_YEH), "کتابی")
        self.assertEqual(e.frequency("کتابی"), 1)

    def test_add_word_rejects_invalid(self):
        e = Engine()
        for bad in ["", "   ", "ساخت مان", "abc123", "ا" * 100, ZWNJ]:
            with self.assertRaises(ValueError, msg=repr(bad)):
                e.add_word(bad)
        with self.assertRaises(TypeError):
            e.add_word(None)
        self.assertEqual(len(e.trie), 0)

    def test_delete_word(self):
        e = make_engine([("ساخت", 2)])
        self.assertTrue(e.delete_word("ساخت"))
        self.assertFalse(e.delete_word("ساخت"))
        self.assertFalse(e.delete_word(""))


class CompleteTests(unittest.TestCase):
    def setUp(self):
        self.e = make_engine(
            [("ساختمان", 5), ("ساختار", 5), ("ساخت", 3), ("ساختن", 1), ("ساز", 9), ("درخت", 8)]
        )

    def test_orders_by_frequency_then_alphabet(self):
        self.assertEqual(
            self.e.complete("ساخت", 3),
            [("ساختار", 5), ("ساختمان", 5), ("ساخت", 3)],
        )

    def test_includes_prefix_itself_when_it_is_a_word(self):
        self.assertIn(("ساخت", 3), self.e.complete("ساخت", 10))

    def test_k_larger_than_matches_returns_all(self):
        self.assertEqual(len(self.e.complete("ساخت", 100)), 4)

    def test_k_one(self):
        self.assertEqual(self.e.complete("سا", 1), [("ساز", 9)])

    def test_no_match(self):
        self.assertEqual(self.e.complete("زززز", 5), [])

    def test_empty_prefix_returns_global_top(self):
        self.assertEqual(self.e.complete("", 2), [("ساز", 9), ("درخت", 8)])

    def test_only_words_with_prefix(self):
        for word, _ in self.e.complete("ساخ", 10):
            self.assertTrue(word.startswith("ساخ"))

    def test_prefix_is_normalized(self):
        e = make_engine([("کتاب", 4), ("کتابخانه", 2)])
        self.assertEqual(e.complete(AR_KAF + "ت", 5), [("کتاب", 4), ("کتابخانه", 2)])

    def test_trailing_zwnj_in_prefix_is_meaningful(self):
        e = make_engine([("می" + ZWNJ + "روم", 3), ("میوه", 5)])
        self.assertEqual(e.complete("می", 5), [("میوه", 5), ("می" + ZWNJ + "روم", 3)])
        self.assertEqual(e.complete("می" + ZWNJ, 5), [("می" + ZWNJ + "روم", 3)])

    def test_invalid_k(self):
        with self.assertRaises(ValueError):
            self.e.complete("ساخت", 0)
        with self.assertRaises(TypeError):
            self.e.complete("ساخت", "3")

    def test_empty_engine(self):
        self.assertEqual(Engine().complete("ساخت", 3), [])

    def test_count_prefix(self):
        self.assertEqual(self.e.count_prefix("ساخت"), 4)
        self.assertEqual(self.e.count_prefix(AR_KAF), 0)

    def test_large_random_matches_brute_force(self):
        rng = random.Random(99)
        alphabet = "ابپتسمنرد"
        e = Engine()
        ref = {}
        for _ in range(20000):
            w = "".join(rng.choice(alphabet) for _ in range(rng.randint(2, 7)))
            f = rng.randint(1, 20)
            e.add_word(w, f)
            ref[w] = ref.get(w, 0) + f
        for _ in range(100):
            p = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 3)))
            k = rng.randint(1, 8)
            expected = sorted(
                ((w, f) for w, f in ref.items() if w.startswith(p)),
                key=lambda x: (-x[1], x[0]),
            )[:k]
            self.assertEqual(e.complete(p, k), expected)


class SuggestTests(unittest.TestCase):
    def setUp(self):
        self.e = make_engine(
            [("ساختمان", 10), ("ساختار", 8), ("ساخت", 5), ("ساختن", 2), ("ساختم", 9), ("سازمان", 4)]
        )

    def test_missing_letter_is_insertion(self):
        self.assertEqual(self.e.suggest("ساختمن")[0], ("ساختمان", 10))

    def test_extra_letter_is_deletion(self):
        self.assertEqual(self.e.suggest("ساختتمان"), [("ساختمان", 10)])

    def test_wrong_letter_is_replacement(self):
        self.assertEqual(self.e.suggest("ساختمام")[0], ("ساختمان", 10))

    def test_adjacent_swap_is_transposition(self):
        self.assertEqual(self.e.suggest("ساختامن"), [("ساختمان", 10)])

    def test_sorted_by_frequency(self):
        self.assertEqual(
            self.e.suggest("ساختد"), [("ساختم", 9), ("ساخت", 5), ("ساختن", 2)]
        )

    def test_tie_broken_alphabetically(self):
        e = make_engine([("بد", 3), ("بر", 3), ("به", 3)])
        self.assertEqual([w for w, _ in e.suggest("بن")], ["بد", "بر", "به"])

    def test_word_itself_never_suggested(self):
        words = [w for w, _ in self.e.suggest("ساخت", 10)]
        self.assertNotIn("ساخت", words)
        self.assertIn("ساختن", words)

    def test_no_duplicates(self):
        e = make_engine([("کتاب", 3)])
        # حذف هر یک از دو «ت» همان «کتاب» را می‌دهد
        self.assertEqual(e.suggest("کتتاب"), [("کتاب", 3)])

    def test_skips_duplicate_and_self_trie_lookups(self):
        e = make_engine([("کتاب", 3), ("کتتاب", 1)])
        queried = []
        orig_frequency = e.trie.frequency

        def tracked_frequency(word):
            queried.append(word)
            return orig_frequency(word)

        e.trie.frequency = tracked_frequency
        self.assertEqual(e.suggest("کتتاب"), [("کتاب", 3)])
        self.assertNotIn("", queried)
        self.assertNotIn("کتتاب", queried)
        self.assertEqual(len(queried), len(set(queried)))

    def test_respects_k(self):
        self.assertEqual(len(self.e.suggest("ساختد", 2)), 2)

    def test_no_suggestion(self):
        self.assertEqual(self.e.suggest("زززززز"), [])

    def test_single_letter_word(self):
        e = make_engine([("با", 2), ("ب", 1), ("آ", 4)])
        self.assertEqual(e.suggest("ا")[0], ("آ", 4))
        self.assertEqual(Engine().suggest("ا"), [])

    def test_normalizes_input(self):
        e = make_engine([("کتاب", 3)])
        self.assertEqual(e.suggest(AR_KAF + "تابب"), [("کتاب", 3)])

    def test_zwnj_edits(self):
        e = make_engine([("می" + ZWNJ + "روم", 3)])
        self.assertEqual(e.suggest("میروم"), [("می" + ZWNJ + "روم", 3)])  # نیم‌فاصله‌ی جاافتاده
        self.assertEqual(e.suggest("می" + ZWNJ + ZWNJ + "رو" + "مم"), [("می" + ZWNJ + "روم", 3)])

    def test_empty_and_invalid(self):
        with self.assertRaises(ValueError):
            self.e.suggest("")
        with self.assertRaises(ValueError):
            self.e.suggest(ZWNJ)
        with self.assertRaises(ValueError):
            self.e.suggest("ساخت", 0)
        with self.assertRaises(TypeError):
            self.e.suggest(None)

    def test_edits1_contains_all_four_kinds(self):
        out = list(edits1("اب"))
        self.assertIn("ب", out)    # حذف
        self.assertIn("ا", out)    # حذف
        self.assertIn("با", out)   # جابه‌جایی
        self.assertIn("اپ", out)   # جایگزینی
        self.assertIn("اب" + "ت", out)  # درج در انتها
        self.assertIn("ت" + "اب", out)  # درج در ابتدا
        self.assertNotIn("اب", out)     # جایگزینی با همان نویسه تولید نمی‌شود

    def test_edits1_count(self):
        word = "ساختمان"
        n, a = len(word), len(EDIT_ALPHABET)
        expected = n + (n - 1) + n * (a - 1) + (n + 1) * a
        self.assertEqual(len(list(edits1(word))), expected)

    def test_matches_brute_force_distance_one(self):
        rng = random.Random(5)
        alphabet = "ابپتسمنرد"
        words = {"".join(rng.choice(alphabet) for _ in range(rng.randint(2, 6))) for _ in range(3000)}
        e = Engine()
        for w in sorted(words):
            e.add_word(w, rng.randint(1, 9))

        def is_edit1(a, b):
            if a == b:
                return False
            if len(a) == len(b):
                diff = [i for i in range(len(a)) if a[i] != b[i]]
                if len(diff) == 1:
                    return True
                return (len(diff) == 2 and diff[1] == diff[0] + 1
                        and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
            if abs(len(a) - len(b)) == 1:
                longer, shorter = (a, b) if len(a) > len(b) else (b, a)
                return any(longer[:i] + longer[i + 1:] == shorter for i in range(len(longer)))
            return False

        for _ in range(60):
            query = "".join(rng.choice(alphabet) for _ in range(rng.randint(2, 6)))
            expected = sorted(
                ((w, e.frequency(w)) for w in words if is_edit1(query, w)),
                key=lambda x: (-x[1], x[0]),
            )
            self.assertEqual(e.suggest(query, 10 ** 6), expected, msg=query)


class LearnTests(unittest.TestCase):
    def test_learn_increments_frequency(self):
        e = make_engine([("ساخت", 3)])
        self.assertEqual(e.learn("ساخت"), 4)
        self.assertEqual(e.frequency("ساخت"), 4)

    def test_learn_changes_completion_order(self):
        e = make_engine([("ساختار", 5), ("ساختمان", 3)])
        self.assertEqual(e.complete("ساخت", 2)[0][0], "ساختار")
        for _ in range(3):
            e.learn("ساختمان")
        self.assertEqual(e.complete("ساخت", 2)[0], ("ساختمان", 6))

    def test_learn_changes_suggestion_order(self):
        e = make_engine([("بد", 5), ("بر", 3)])
        self.assertEqual(e.suggest("بن")[0][0], "بد")
        e.learn("بر")
        e.learn("بر")
        e.learn("بر")
        self.assertEqual(e.suggest("بن")[0], ("بر", 6))

    def test_learn_normalizes_and_rejects_unknown(self):
        e = make_engine([("کتاب", 1)])
        self.assertEqual(e.learn(AR_KAF + "تاب"), 2)
        with self.assertRaises(KeyError):
            e.learn("ناشناخته")
        with self.assertRaises(KeyError):
            e.learn("")
        self.assertEqual(len(e.trie), 1)


class PersistenceTests(unittest.TestCase):
    def test_roundtrip(self):
        e = Engine()
        e.load_corpus(SAMPLE)
        e.learn("ساختار")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dict.txt")
            self.assertEqual(e.save(path), len(e.trie))
            e2 = Engine()
            self.assertEqual(e2.load(path), len(e.trie))
        self.assertEqual(list(e2.trie.items()), list(e.trie.items()))
        self.assertEqual(e2.stats(), e.stats())
        self.assertEqual(e2.complete("ساخت", 5), e.complete("ساخت", 5))
        self.assertTrue(e2.trie.check_invariants())

    def test_roundtrip_empty(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dict.txt")
            Engine().save(path)
            e = make_engine([("ساخت", 1)])
            self.assertEqual(e.load(path), 0)
            self.assertEqual(len(e.trie), 0)

    def test_file_is_utf8_with_header_and_sorted(self):
        e = make_engine([("ب", 2), ("الف", 3)])
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dict.txt")
            e.save(path)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
        self.assertEqual(lines, [HEADER, "الف\t3", "ب\t2"])

    def test_load_replaces_current_content(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dict.txt")
            make_engine([("ساخت", 1)]).save(path)
            e = make_engine([("درخت", 9)])
            e.load(path)
            self.assertEqual(e.frequency("درخت"), 0)
            self.assertEqual(e.frequency("ساخت"), 1)

    def test_bad_files_raise_and_keep_current_data(self):
        bad_contents = [
            "",                                  # بدون سرآیند
            "garbage\nساخت\t1\n",                # سرآیند نادرست
            HEADER + "\nساخت 1\n",               # بدون تب
            HEADER + "\nساخت\tx\n",              # بسامد غیرعددی
            HEADER + "\nساخت\t0\n",              # بسامد صفر
            HEADER + "\nساخت\t-2\n",             # بسامد منفی
            HEADER + "\nساخت مان\t1\n",          # واژه‌ی نامعتبر
        ]
        with tempfile.TemporaryDirectory() as d:
            for i, content in enumerate(bad_contents):
                path = os.path.join(d, "bad%d.txt" % i)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                e = make_engine([("درخت", 9)])
                with self.assertRaises(FormatError, msg=repr(content)):
                    e.load(path)
                self.assertEqual(e.frequency("درخت"), 9)  # دست‌نخورده

    def test_duplicate_words_are_merged_on_load(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dict.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(HEADER + "\nساخت\t1\nساخت\t2\n")
            e = Engine()
            self.assertEqual(e.load(path), 1)
            self.assertEqual(e.frequency("ساخت"), 3)

    def test_unnormalized_words_are_normalized_on_load(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dict.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(HEADER + "\n" + AR_KAF + "تاب\t2\n")
            e = Engine()
            e.load(path)
            self.assertEqual(e.frequency("کتاب"), 2)

    def test_blank_lines_tolerated(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dict.txt")
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(HEADER + "\r\nساخت\t2\r\n\r\nساز\t1\r\n")
            e = Engine()
            self.assertEqual(e.load(path), 2)
            self.assertEqual(e.frequency("ساخت"), 2)

    def test_missing_file_raises_oserror(self):
        with self.assertRaises(OSError):
            Engine().load("/no/such/dict.txt")

    def test_large_roundtrip(self):
        rng = random.Random(3)
        e = Engine()
        for _ in range(20000):
            e.add_word("".join(rng.choice("ابپتسمن") for _ in range(rng.randint(2, 8))), rng.randint(1, 9))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "big.txt")
            e.save(path)
            e2 = Engine()
            e2.load(path)
        self.assertEqual(list(e2.trie.items()), list(e.trie.items()))
        self.assertTrue(e2.trie.check_invariants())


class SuggestFuzzyTests(unittest.TestCase):
    PAIRS = [("ساختمان", 10), ("ساختار", 8), ("ساخت", 5), ("ساختن", 2), ("ساختم", 9), ("سازمان", 4)]

    def setUp(self):
        self.e = make_engine(self.PAIRS)

    def test_nearest_first_then_frequency(self):
        results = self.e.suggest_fuzzy("ساختمن", 10)
        dists = [d for _, _, d in results]
        self.assertEqual(dists, sorted(dists))
        self.assertEqual(results[0], ("ساختمان", 10, 1))
        group1 = [w for w, _, d in results if d == 1]
        self.assertEqual(group1, ["ساختمان", "ساختم", "ساختن"])  # ترتیب بسامد

    def test_includes_distance_two(self):
        words = {w for w, _, _ in self.e.suggest_fuzzy("ساختمن", 10)}
        self.assertIn("ساختار", words)  # فاصله‌ی ۲
        self.assertIn("ساخت", words)    # فاصله‌ی ۲

    def test_max_dist_one_matches_levenshtein_one(self):
        words = [w for w, _, _ in self.e.suggest_fuzzy("ساختمن", 10, max_dist=1)]
        self.assertEqual(words, ["ساختمان", "ساختم", "ساختن"])

    def test_transposition_costs_two(self):
        e = make_engine([("ساختمان", 10)])
        self.assertEqual(e.suggest_fuzzy("ساختامن", 5, max_dist=1), [])
        self.assertEqual(e.suggest_fuzzy("ساختامن", 5), [("ساختمان", 10, 2)])

    def test_word_itself_excluded_and_k_respected(self):
        results = self.e.suggest_fuzzy("ساخت", 2)
        self.assertEqual(len(results), 2)
        self.assertNotIn("ساخت", [w for w, _, _ in results])

    def test_no_match(self):
        self.assertEqual(self.e.suggest_fuzzy("زززززز"), [])

    def test_max_dist_zero_excludes_self(self):
        self.assertEqual(self.e.suggest_fuzzy("ساخت", 5, max_dist=0), [])

    def test_large_max_dist_orders_by_distance_then_frequency(self):
        e = make_engine([("اب", 1), ("ابت", 5), ("ابتپ", 20), ("تست", 99)])
        self.assertEqual(
            e.suggest_fuzzy("اب", 4, max_dist=100),
            [("ابت", 5, 1), ("ابتپ", 20, 2), ("تست", 99, 3)],
        )

    def test_fills_k_from_nearest_distances_only(self):
        results = self.e.suggest_fuzzy("ساختمن", 2)
        self.assertEqual(results, [("ساختمان", 10, 1), ("ساختم", 9, 1)])

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            self.e.suggest_fuzzy("")
        with self.assertRaises(ValueError):
            self.e.suggest_fuzzy("ساخت", 0)
        with self.assertRaises(TypeError):
            self.e.suggest_fuzzy(None)
        with self.assertRaises(ValueError):
            self.e.suggest_fuzzy("ساخت", 3, max_dist=-1)
        with self.assertRaises(ValueError):
            self.e.suggest_fuzzy("ساخت", 3, max_dist="2")
        with self.assertRaises(ValueError):
            self.e.suggest_fuzzy("ساخت", 3, max_dist=True)

    def test_matches_reference_on_random_data(self):
        rng = random.Random(11)
        alphabet = "ابپتسمنرد"
        words = {}
        for _ in range(1500):
            w = "".join(rng.choice(alphabet) for _ in range(rng.randint(2, 6)))
            words[w] = words.get(w, 0) + rng.randint(1, 9)
        e = Engine()
        for w, f in words.items():
            e.add_word(w, f)
        for _ in range(60):
            query = "".join(rng.choice(alphabet) for _ in range(rng.randint(2, 6)))
            k = rng.randint(1, 8)
            expected = sorted(
                ((w, f, levenshtein(query, w)) for w, f in words.items()
                 if 1 <= levenshtein(query, w) <= 2),
                key=lambda x: (x[2], -x[1], x[0]),
            )[:k]
            self.assertEqual(e.suggest_fuzzy(query, k), expected, msg=query)


class BigramTests(unittest.TestCase):
    def _engine(self, text):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "c.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        e = Engine(bigrams=True)
        e.load_corpus(path)
        return e

    def test_next_words_counts_pairs(self):
        e = self._engine("ساخت یک برنامه\nساخت یک ابزار\nساخت یک برنامه\nدرخت جدید\n")
        self.assertEqual(e.next_words("ساخت"), [("یک", 3)])
        self.assertEqual(e.next_words("یک"), [("برنامه", 2), ("ابزار", 1)])
        self.assertEqual(e.next_words("درخت"), [("جدید", 1)])

    def test_pairs_do_not_cross_lines(self):
        e = self._engine("ساخت یک برنامه\nدرخت جدید\n")
        self.assertEqual(e.next_words("برنامه"), [])
        self.assertEqual(e.next_words("جدید"), [])

    def test_k_and_tie_break(self):
        e = self._engine("الف ب\nالف پ\nالف ت\n")
        # بسامدها برابرند؛ ترتیب نقطه‌کد یونیکد است: ب (0628) < ت (062A) < پ (067E)
        self.assertEqual(e.next_words("الف", 2), [("ب", 1), ("ت", 1)])

    def test_query_is_normalized(self):
        e = self._engine("کتاب جدید\n")
        self.assertEqual(e.next_words(AR_KAF + "تاب"), [("جدید", 1)])

    def test_unknown_word_gives_empty_list(self):
        e = self._engine("الف ب\n")
        self.assertEqual(e.next_words("ناشناخته"), [])

    def test_prefix_of_word_does_not_leak(self):
        # «ساخت» نباید جفت‌های «ساختمان» را ببیند (کلید با فاصله تمام می‌شود)
        e = self._engine("ساختمان جدید\nساخت یک\n")
        self.assertEqual(e.next_words("ساخت"), [("یک", 1)])

    def test_disabled_by_default(self):
        with self.assertRaises(ValueError):
            Engine().next_words("ساخت")

    def test_invalid_arguments(self):
        e = self._engine("الف ب\n")
        with self.assertRaises(ValueError):
            e.next_words("")
        with self.assertRaises(ValueError):
            e.next_words("الف", 0)

    def test_single_word_lines_make_no_pairs(self):
        e = self._engine("الف\nب\n")
        self.assertEqual(e.bigrams.pairs.items(), [])

    def test_does_not_change_dictionary(self):
        e = self._engine("الف ب\n")
        self.assertEqual(sorted(w for w, _ in e.trie.items()), ["الف", "ب"])


if __name__ == "__main__":
    unittest.main()
