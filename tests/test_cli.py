import io
import os
import subprocess
import sys
import tempfile
import unittest

from vazheyab.cli import Session, fa
from vazheyab.engine import Engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, "data", "sample_corpus.txt")


def make_session():
    e = Engine()
    for word, freq in [("ساختمان", 5), ("ساختار", 4), ("ساخت", 3), ("ساز", 9)]:
        e.add_word(word, freq)
    out = io.StringIO()
    return Session(e, out), out


def run(session, out, line):
    out.seek(0)
    out.truncate()
    keep_going = session.run(line)
    return keep_going, out.getvalue()


class FaTests(unittest.TestCase):
    def test_persian_digits(self):
        self.assertEqual(fa(4120), "۴۱۲۰")
        self.assertEqual(fa(0), "۰")

    def test_grouping(self):
        self.assertEqual(fa(52310, True), "۵۲\u066c۳۱۰")
        self.assertEqual(fa(999, True), "۹۹۹")


class SessionTests(unittest.TestCase):
    def test_complete_lists_numbered_results(self):
        s, out = make_session()
        _, text = run(s, out, "complete ساخت 2")
        lines = text.splitlines()
        self.assertEqual(lines[0], "۱. ساختمان (بسامد ۵)")
        self.assertEqual(lines[1], "۲. ساختار (بسامد ۴)")
        self.assertEqual(len(lines), 2)

    def test_complete_default_k_and_no_match(self):
        s, out = make_session()
        _, text = run(s, out, "complete ساخت")
        self.assertEqual(len(text.splitlines()), 3)
        _, text = run(s, out, "complete زززز")
        self.assertIn("پیدا نشد", text)

    def test_suggest_for_missing_word(self):
        s, out = make_session()
        _, text = run(s, out, "suggest ساختمن")
        self.assertIn("در فرهنگ لغت نیست", text)
        self.assertIn("۱. ساختمان (بسامد ۵)", text)

    def test_suggest_for_existing_word(self):
        s, out = make_session()
        _, text = run(s, out, "suggest ساخت")
        self.assertIn("در فرهنگ لغت هست", text)
        self.assertNotIn("پیشنهادها", text)

    def test_suggest_without_candidates(self):
        s, out = make_session()
        _, text = run(s, out, "suggest زززززز")
        self.assertIn("پیشنهادی پیدا نشد", text)

    def test_choose_by_number_raises_frequency_and_changes_order(self):
        s, out = make_session()
        run(s, out, "complete ساخت 3")           # ساختمان 5، ساختار 4، ساخت 3
        _, text = run(s, out, "choose 2")        # ساختار
        self.assertIn("۵", text)
        run(s, out, "choose 2")                  # هنوز به فهرست قبلی اشاره می‌کند
        _, text = run(s, out, "complete ساخت 1")
        self.assertIn("ساختار (بسامد ۶)", text)

    def test_choose_by_word(self):
        s, out = make_session()
        _, text = run(s, out, "choose ساز")
        self.assertIn("۱۰", text)
        self.assertEqual(s.engine.frequency("ساز"), 10)

    def test_choose_errors(self):
        s, out = make_session()
        _, text = run(s, out, "choose 1")  # هنوز فهرستی نیست
        self.assertIn("خطا", text)
        _, text = run(s, out, "choose ناموجود")
        self.assertIn("در فرهنگ لغت نیست", text)

    def test_count_add_delete(self):
        s, out = make_session()
        _, text = run(s, out, "count ساخت")
        self.assertIn("۳", text)
        _, text = run(s, out, "add درخت 7")
        self.assertIn("بسامد ۷", text)
        self.assertEqual(s.engine.frequency("درخت"), 7)
        _, text = run(s, out, "delete درخت")
        self.assertIn("حذف شد", text)
        _, text = run(s, out, "delete درخت")
        self.assertIn("نبود", text)
        self.assertEqual(s.engine.frequency("درخت"), 0)

    def test_persian_digit_for_k(self):
        s, out = make_session()
        _, text = run(s, out, "complete ساخت ۲")
        self.assertEqual(len(text.splitlines()), 2)

    def test_bad_arguments_give_message_not_crash(self):
        s, out = make_session()
        for line in ["complete", "complete a b c", "complete ساخت 0", "complete ساخت x",
                     "complete ساخت -1", "suggest", "add", "add ساخت مان", "add abc1",
                     "count", "delete", "suggest2", "next", "stats extra", "save", "load", "corpus"]:
            keep, text = run(s, out, line)
            self.assertTrue(keep, line)
            self.assertIn("خطا", text, line)

    def test_unknown_command_and_blank_line(self):
        s, out = make_session()
        _, text = run(s, out, "frobnicate")
        self.assertIn("فرمان ناشناخته", text)
        self.assertEqual(run(s, out, "   ")[1], "")

    def test_quit(self):
        s, out = make_session()
        self.assertFalse(run(s, out, "quit")[0])
        self.assertFalse(run(s, out, "exit")[0])

    def test_stats(self):
        s, out = make_session()
        _, text = run(s, out, "stats")
        self.assertIn("تعداد واژه‌ها: ۴", text)
        self.assertIn("تعداد گره‌ها:", text)

    def test_corpus_save_load_commands(self):
        s, out = make_session()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "my dict.txt")  # مسیر با فاصله
            _, text = run(s, out, "corpus " + SAMPLE)
            self.assertIn("واژه خوانده شد", text)
            _, text = run(s, out, "save " + path)
            self.assertIn("ذخیره شد", text)
            fresh = Session(Engine(), io.StringIO())
            self.assertTrue(fresh.run("load " + path))
            self.assertEqual(list(fresh.engine.trie.items()), list(s.engine.trie.items()))

    def test_missing_files_report_error(self):
        s, out = make_session()
        _, text = run(s, out, "corpus /no/such/file.txt")
        self.assertIn("خطا", text)
        _, text = run(s, out, "load /no/such/file.txt")
        self.assertIn("خطا", text)


class EndToEndTests(unittest.TestCase):
    def test_piped_session_via_module(self):
        script = "complete ساخت 3\nsuggest ساختمن\nstats\nquit\n"
        proc = subprocess.run(
            [sys.executable, "-m", "vazheyab", "--corpus", SAMPLE],
            input=script.encode("utf-8"), capture_output=True, cwd=ROOT, timeout=60,
        )
        text = proc.stdout.decode("utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8"))
        self.assertIn("ساختمان", text)
        self.assertIn("در فرهنگ لغت نیست", text)
        self.assertIn("تعداد واژه‌ها", text)


class BonusSessionTests(unittest.TestCase):
    def test_suggest2_shows_distance(self):
        s, out = make_session()
        _, text = run(s, out, "suggest2 ساختمن")
        self.assertIn("پیشنهادها", text)
        self.assertIn("۱. ساختمان (بسامد ۵، فاصله ۱)", text)
        self.assertIn("فاصله ۲", text)

    def test_suggest2_existing_word(self):
        s, out = make_session()
        _, text = run(s, out, "suggest2 ساخت")
        self.assertIn("در فرهنگ لغت هست", text)

    def test_choose_after_suggest2(self):
        s, out = make_session()
        run(s, out, "suggest2 ساختمن")
        _, text = run(s, out, "choose 1")
        self.assertIn("۶", text)
        self.assertEqual(s.engine.frequency("ساختمان"), 6)

    def test_next_needs_bigram_mode(self):
        s, out = make_session()
        _, text = run(s, out, "next ساخت")
        self.assertIn("خطا", text)
        self.assertIn("bigram", text)

    def test_next_with_bigrams(self):
        out = io.StringIO()
        s = Session(Engine(bigrams=True), out)
        s.run("corpus " + SAMPLE)
        out.seek(0)
        out.truncate()
        s.run("next ساختمان 2")
        text = out.getvalue()
        self.assertIn("واژه‌های محتمل بعد از «ساختمان»", text)
        self.assertIn("۱.", text)
        self.assertEqual(len(text.splitlines()), 3)


class BigramEndToEndTests(unittest.TestCase):
    def test_bigram_flag_via_module(self):
        proc = subprocess.run(
            [sys.executable, "-m", "vazheyab", "--bigram", "--corpus", SAMPLE],
            input="next ساختمان 2\nquit\n".encode("utf-8"), capture_output=True, cwd=ROOT, timeout=60,
        )
        text = proc.stdout.decode("utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8"))
        self.assertIn("واژه‌های محتمل بعد از", text)


if __name__ == "__main__":
    unittest.main()
