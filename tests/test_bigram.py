import unittest

from vazheyab.bigram import BigramModel


class BigramModelTests(unittest.TestCase):

    def test_add_line_with_generator(self):
        model = BigramModel()
        tokens = (word for word in ["من", "برنامه", "نویسی"])

        model.add_line(tokens)

        self.assertEqual(
            model.next_words("من"),
            [("برنامه", 1)]
        )
        self.assertEqual(
            model.next_words("برنامه"),
            [("نویسی", 1)]
        )

    def test_empty_line(self):
        model = BigramModel()

        model.add_line([])

        self.assertEqual(model.pairs.items(), [])

    def test_single_word_line(self):
        model = BigramModel()

        model.add_line(["سلام"])

        self.assertEqual(model.pairs.items(), [])

    def test_repeated_pairs_are_counted(self):
        model = BigramModel()

        model.add_line(["الف", "ب", "الف", "ب"])

        self.assertEqual(
            model.next_words("الف"),
            [("ب", 2)]
        )
        self.assertEqual(
            model.next_words("ب"),
            [("الف", 1)]
        )

    def test_add_line_with_list(self):
        model = BigramModel()

        model.add_line(["کتاب", "جدید"])

        self.assertEqual(
            model.next_words("کتاب"),
            [("جدید", 1)]
        )


if __name__ == "__main__":
    unittest.main()
