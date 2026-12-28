import random
import unittest

from vazheyab.topk import TopK


class TopKTests(unittest.TestCase):
    def test_invalid_k(self):
        with self.assertRaises(ValueError):
            TopK(0)
        with self.assertRaises(ValueError):
            TopK(-2)
        with self.assertRaises(TypeError):
            TopK("3")
        with self.assertRaises(TypeError):
            TopK(True)

    def test_empty(self):
        self.assertEqual(TopK(3).results(), [])

    def test_single_item(self):
        h = TopK(3)
        h.push("الف", 4)
        self.assertEqual(h.results(), [("الف", 4)])

    def test_fewer_items_than_k(self):
        h = TopK(10)
        for w, f in [("ب", 2), ("الف", 9), ("پ", 5)]:
            h.push(w, f)
        self.assertEqual(h.results(), [("الف", 9), ("پ", 5), ("ب", 2)])

    def test_keeps_only_best_k(self):
        h = TopK(2)
        for w, f in [("a", 1), ("b", 5), ("c", 3), ("d", 4), ("e", 2)]:
            h.push(w, f)
        self.assertEqual(h.results(), [("b", 5), ("d", 4)])

    def test_tie_goes_to_smaller_word(self):
        h = TopK(2)
        for w in ["c", "a", "d", "b"]:
            h.push(w, 7)
        self.assertEqual(h.results(), [("a", 7), ("b", 7)])

    def test_results_can_be_called_twice(self):
        h = TopK(2)
        h.push("a", 1)
        h.push("b", 2)
        self.assertEqual(h.results(), h.results())
        h.push("c", 3)
        self.assertEqual(h.results(), [("c", 3), ("b", 2)])

    def test_k_equal_one(self):
        h = TopK(1)
        for w, f in [("a", 1), ("b", 3), ("c", 2)]:
            h.push(w, f)
        self.assertEqual(h.results(), [("b", 3)])

    def test_matches_sorted_reference(self):
        rng = random.Random(7)
        for _ in range(300):
            n = rng.randint(0, 80)
            items = [("w%03d" % i, rng.randint(1, 10)) for i in range(n)]
            rng.shuffle(items)
            k = rng.randint(1, 12)
            h = TopK(k)
            for w, f in items:
                h.push(w, f)
            expected = sorted(items, key=lambda x: (-x[1], x[0]))[:k]
            self.assertEqual(h.results(), expected)


if __name__ == "__main__":
    unittest.main()
