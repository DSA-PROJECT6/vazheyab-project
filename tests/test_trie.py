import random
import unittest

from tests.reference import levenshtein
from vazheyab.trie import Trie, TrieInvariantError


class TrieBasicTests(unittest.TestCase):
    def test_empty_trie(self):
        t = Trie()
        self.assertEqual(len(t), 0)
        self.assertNotIn("a", t)
        self.assertEqual(t.frequency("a"), 0)
        self.assertEqual(t.frequency(""), 0)
        self.assertEqual(t.count_prefix(""), 0)
        self.assertEqual(t.count_prefix("a"), 0)
        self.assertEqual(list(t.items()), [])
        self.assertFalse(t.delete("a"))
        self.assertEqual(t.node_count, 1)
        self.assertEqual(t.child_chars(), "")
        self.assertTrue(t.check_invariants())

    def test_single_word(self):
        t = Trie()
        self.assertTrue(t.insert("ساخت"))
        self.assertEqual(len(t), 1)
        self.assertIn("ساخت", t)
        self.assertEqual(t.frequency("ساخت"), 1)
        self.assertEqual(t.node_count, 5)  # ریشه + ۴ نویسه
        self.assertEqual(t.count_prefix("سا"), 1)
        self.assertEqual(t.count_prefix(""), 1)
        self.assertEqual(list(t.items()), [("ساخت", 1)])
        self.assertTrue(t.check_invariants())

    def test_prefix_of_word_is_not_a_word(self):
        t = Trie()
        t.insert("ساخت")
        self.assertNotIn("ساخ", t)
        self.assertEqual(t.frequency("ساخ"), 0)
        self.assertNotIn("ساختمان", t)

    def test_duplicate_insert_adds_frequency(self):
        t = Trie()
        self.assertTrue(t.insert("ab", 2))
        self.assertFalse(t.insert("ab", 3))
        self.assertEqual(t.frequency("ab"), 5)
        self.assertEqual(len(t), 1)
        self.assertTrue(t.check_invariants())

    def test_word_that_is_prefix_of_another(self):
        t = Trie()
        t.insert("ساخت", 3)
        t.insert("ساختمان", 5)
        self.assertEqual(len(t), 2)
        self.assertEqual(t.count_prefix("ساخت"), 2)
        self.assertEqual(t.frequency("ساخت"), 3)
        self.assertEqual(list(t.items()), [("ساخت", 3), ("ساختمان", 5)])
        self.assertTrue(t.check_invariants())

    def test_children_sorted_by_code_point(self):
        t = Trie()
        words = ["دو", "ایران", "بابا", "ی", "پدر", "ab", "Z", "zz"]
        for w in words:
            t.insert(w)
        # ترتیب نقطه‌کد، نه ترتیب درج
        self.assertEqual(t.child_chars(), "".join(sorted({w[0] for w in words})))
        self.assertEqual(len(t.child_chars()), 8)
        self.assertTrue(t.check_invariants())

    def test_child_chars_of_missing_prefix(self):
        t = Trie()
        t.insert("abc")
        self.assertEqual(t.child_chars("x"), "")
        self.assertEqual(t.child_chars("ab"), "c")

    def test_items_with_prefix_only_walks_that_subtree(self):
        t = Trie()
        for w in ["ساخت", "ساختمان", "ساختار", "ساز", "درخت"]:
            t.insert(w)
        self.assertEqual(
            [w for w, _ in t.items("ساخت")], ["ساخت", "ساختار", "ساختمان"]
        )
        self.assertEqual(list(t.items("نیست")), [])

    def test_count_prefix(self):
        t = Trie()
        for w in ["ساخت", "ساختمان", "ساختار", "ساز", "درخت"]:
            t.insert(w)
        self.assertEqual(t.count_prefix("ساخت"), 3)
        self.assertEqual(t.count_prefix("سا"), 4)
        self.assertEqual(t.count_prefix(""), 5)
        self.assertEqual(t.count_prefix("ساختمانی"), 0)

    def test_count_prefix_counts_distinct_words_not_frequency(self):
        t = Trie()
        t.insert("ab", 10)
        t.insert("ab", 10)
        self.assertEqual(t.count_prefix("a"), 1)


class TrieDeleteTests(unittest.TestCase):
    def test_delete_leaf_prunes_chain(self):
        t = Trie()
        t.insert("ab")
        self.assertTrue(t.delete("ab"))
        self.assertEqual(len(t), 0)
        self.assertEqual(t.node_count, 1)
        self.assertTrue(t.check_invariants())

    def test_delete_word_that_is_prefix_keeps_longer_word(self):
        t = Trie()
        t.insert("a", 2)
        t.insert("ab", 3)
        self.assertTrue(t.delete("a"))
        self.assertNotIn("a", t)
        self.assertEqual(t.frequency("ab"), 3)
        self.assertEqual(t.node_count, 3)  # ریشه، a، b
        self.assertEqual(t.count_prefix("a"), 1)
        self.assertTrue(t.check_invariants())

    def test_delete_longer_word_keeps_prefix_word(self):
        t = Trie()
        t.insert("a")
        t.insert("abc")
        self.assertTrue(t.delete("abc"))
        self.assertEqual(t.node_count, 2)  # ریشه و a
        self.assertIn("a", t)
        self.assertTrue(t.check_invariants())

    def test_delete_middle_of_branch(self):
        t = Trie()
        for w in ["abc", "abd", "abe"]:
            t.insert(w)
        self.assertTrue(t.delete("abd"))
        self.assertEqual(t.child_chars("ab"), "ce")
        self.assertEqual(len(t), 2)
        self.assertTrue(t.check_invariants())

    def test_delete_first_and_last_sibling(self):
        t = Trie()
        for w in ["a", "b", "c"]:
            t.insert(w)
        self.assertTrue(t.delete("a"))
        self.assertTrue(t.delete("c"))
        self.assertEqual(t.child_chars(), "b")
        self.assertTrue(t.check_invariants())

    def test_delete_absent_word_changes_nothing(self):
        t = Trie()
        t.insert("abc")
        before = t.node_count
        self.assertFalse(t.delete("ab"))  # پیشوند است، واژه نیست
        self.assertFalse(t.delete("abcd"))
        self.assertFalse(t.delete("xyz"))
        self.assertEqual(t.node_count, before)
        self.assertEqual(len(t), 1)
        self.assertTrue(t.check_invariants())

    def test_delete_twice(self):
        t = Trie()
        t.insert("ab")
        self.assertTrue(t.delete("ab"))
        self.assertFalse(t.delete("ab"))

    def test_delete_all_then_reuse(self):
        t = Trie()
        words = ["ساخت", "ساختمان", "ساختار", "ساز"]
        for w in words:
            t.insert(w, 2)
        for w in words:
            self.assertTrue(t.delete(w))
        self.assertEqual(len(t), 0)
        self.assertEqual(t.node_count, 1)
        t.insert("نو")
        self.assertEqual(list(t.items()), [("نو", 1)])
        self.assertTrue(t.check_invariants())


class TrieInvalidInputTests(unittest.TestCase):
    def test_insert_rejects_bad_word(self):
        t = Trie()
        with self.assertRaises(ValueError):
            t.insert("")
        with self.assertRaises(TypeError):
            t.insert(None)
        with self.assertRaises(TypeError):
            t.insert(123)
        self.assertEqual(len(t), 0)

    def test_insert_rejects_bad_frequency(self):
        t = Trie()
        with self.assertRaises(ValueError):
            t.insert("a", 0)
        with self.assertRaises(ValueError):
            t.insert("a", -3)
        with self.assertRaises(TypeError):
            t.insert("a", 1.5)
        with self.assertRaises(TypeError):
            t.insert("a", True)
        self.assertEqual(len(t), 0)
        self.assertEqual(t.node_count, 1)

    def test_lookups_reject_non_str(self):
        t = Trie()
        with self.assertRaises(TypeError):
            t.frequency(None)
        with self.assertRaises(TypeError):
            t.count_prefix(5)
        self.assertNotIn(5, t)  # عملگر in فقط False می‌دهد

    def test_delete_rejects_bad_word(self):
        t = Trie()
        with self.assertRaises(ValueError):
            t.delete("")
        with self.assertRaises(TypeError):
            t.delete(None)

    def test_check_invariants_detects_corruption(self):
        t = Trie()
        t.insert("ab")
        t._root.words_below = 7
        with self.assertRaises(TrieInvariantError):
            t.check_invariants()


class TrieItemsTests(unittest.TestCase):
    def test_items_returns_a_list_in_code_point_order(self):
        t = Trie()
        for w, f in [("ساز", 2), ("ساخت", 1), ("درخت", 3)]:
            t.insert(w, f)
        result = t.items()
        self.assertIsInstance(result, list)
        self.assertEqual(result, sorted([("ساخت", 1), ("ساز", 2), ("درخت", 3)]))

    def test_items_of_missing_prefix_is_empty_list(self):
        t = Trie()
        t.insert("abc")
        self.assertEqual(t.items("x"), [])


class TrieFuzzyTests(unittest.TestCase):
    @staticmethod
    def build(words):
        t = Trie()
        for w in words:
            t.insert(w)
        return t

    def test_empty_trie(self):
        self.assertEqual(Trie().fuzzy("abc", 2), [])

    def test_exact_match_only_with_distance_zero(self):
        t = self.build(["cat", "cart"])
        self.assertEqual(t.fuzzy("cat", 0), [("cat", 0, 1)])

    def test_distances_and_frequencies(self):
        t = Trie()
        t.insert("cat", 4)
        t.insert("cart", 2)
        t.insert("dog", 9)
        self.assertEqual(sorted(t.fuzzy("cat", 1)), [("cart", 1, 2), ("cat", 0, 4)])
        self.assertEqual(sorted(t.fuzzy("cat", 3))[-1], ("dog", 3, 9))

    def test_swap_of_adjacent_letters_costs_two(self):
        t = self.build(["ab"])
        self.assertEqual(t.fuzzy("ba", 1), [])
        self.assertEqual(t.fuzzy("ba", 2), [("ab", 2, 1)])

    def test_empty_query_word(self):
        t = self.build(["a", "ab", "abc"])
        self.assertEqual(sorted(t.fuzzy("", 2)), [("a", 1, 1), ("ab", 2, 1)])

    def test_prefix_word_and_longer_word_both_found(self):
        t = self.build(["ساخت", "ساختمان"])
        found = sorted(t.fuzzy("ساخت", 3))
        self.assertEqual([(w, d) for w, d, _ in found], [("ساخت", 0), ("ساختمان", 3)])

    def test_invalid_arguments(self):
        t = self.build(["a"])
        with self.assertRaises(TypeError):
            t.fuzzy(None, 1)
        with self.assertRaises(ValueError):
            t.fuzzy("a", -1)
        with self.assertRaises(ValueError):
            t.fuzzy("a", "2")
        with self.assertRaises(ValueError):
            t.fuzzy("a", True)

    def test_matches_brute_force_on_random_data(self):
        rng = random.Random(77)
        alphabet = "abcd"
        words = {}
        for _ in range(500):
            w = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 7)))
            words[w] = words.get(w, 0) + rng.randint(1, 5)
        t = Trie()
        for w, f in words.items():
            t.insert(w, f)
        for _ in range(150):
            query = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 6)))
            for max_dist in (0, 1, 2, 3):
                expected = sorted(
                    (w, levenshtein(query, w), f)
                    for w, f in words.items()
                    if levenshtein(query, w) <= max_dist
                )
                self.assertEqual(sorted(t.fuzzy(query, max_dist)), expected, (query, max_dist))


class TrieLargeRandomTests(unittest.TestCase):
    def _assert_matches(self, trie, ref, rng, alphabet):
        self.assertEqual(len(trie), len(ref))
        self.assertEqual(list(trie.items()), sorted(ref.items()))
        for _ in range(150):
            prefix = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 4)))
            expected = [(w, f) for w, f in sorted(ref.items()) if w.startswith(prefix)]
            self.assertEqual(trie.count_prefix(prefix), len(expected))
            self.assertEqual(list(trie.items(prefix)), expected)
        self.assertTrue(trie.check_invariants())

    def test_matches_dict_reference_through_inserts_and_deletes(self):
        rng = random.Random(20261204)
        alphabet = "ابپتسمن"
        trie, ref = Trie(), {}
        for _ in range(20000):
            word = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 8)))
            freq = rng.randint(1, 5)
            trie.insert(word, freq)
            ref[word] = ref.get(word, 0) + freq
        self._assert_matches(trie, ref, rng, alphabet)

        victims = rng.sample(sorted(ref), len(ref) // 2)
        for w in victims:
            self.assertTrue(trie.delete(w))
            del ref[w]
        self._assert_matches(trie, ref, rng, alphabet)

        for w in sorted(ref):
            self.assertTrue(trie.delete(w))
        self.assertEqual(len(trie), 0)
        self.assertEqual(trie.node_count, 1)
        self.assertTrue(trie.check_invariants())

    def test_long_word_insert_and_delete(self):
        t = Trie()
        word = "ا" * 500
        t.insert(word)
        self.assertEqual(t.node_count, 501)
        self.assertTrue(t.delete(word))
        self.assertEqual(t.node_count, 1)


if __name__ == "__main__":
    unittest.main()
