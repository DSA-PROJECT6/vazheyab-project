"""رابط خط فرمان واژه‌یاب (حلقه‌ی فرمان‌خوان)."""

import argparse
import sys

from .engine import Engine
from .normalize import normalize_word

HELP = """فرمان‌ها:
  complete <پیشوند> [k]   k تکمیل پربسامد (پیش‌فرض ۵)
  suggest  <واژه> [k]     پیشنهاد املایی با فاصله‌ی ۱ (حذف، درج، جایگزینی، جابه‌جایی)
  suggest2 <واژه> [k]     پیشنهاد املایی تا فاصله‌ی ۲ (امتیازی)
  next     <واژه> [k]     واژه‌ی بعدیِ محتمل با bigram (امتیازی؛ برنامه را با --bigram اجرا کنید)
  choose   <شماره|واژه>   انتخاب یک پیشنهاد (شماره‌ی فهرست قبلی یا خود واژه)؛ بسامدش +۱ می‌شود
  count    <پیشوند>       تعداد واژه‌های دارای پیشوند
  add      <واژه> [بسامد] افزودن واژه (پیش‌فرض بسامد ۱)
  delete   <واژه>         حذف واژه
  corpus   <مسیر>         افزودن واژه‌های یک پیکره‌ی متنی (UTF-8)
  save     <مسیر>         ذخیره‌ی فرهنگ و بسامدها
  load     <مسیر>         بارگذاری فرهنگ ذخیره‌شده (جای فرهنگ فعلی)
  stats                   تعداد واژه‌ها و گره‌ها
  help | quit"""

DEFAULT_K = 5


def fa(number, group=False):
    """عدد صحیح را با ارقام فارسی (و در صورت group، جداکننده‌ی هزارگان ٬) می‌نویسد."""
    text = "{:,}".format(number) if group else str(number)
    out = ""
    for ch in text:
        if ch == ",":
            out += "\u066c"
        elif "0" <= ch <= "9":
            out += chr(0x06F0 + int(ch))
        else:
            out += ch
    return out


class Session:
    """وضعیت یک نشست: موتور، خروجی و آخرین فهرست پیشنهادها (برای choose)."""

    def __init__(self, engine=None, out=None):
        self.engine = engine if engine is not None else Engine()
        self.out = out if out is not None else sys.stdout
        self.last = []

    def say(self, text=""):
        print(text, file=self.out)

    def run(self, line):
        """یک فرمان را اجرا می‌کند؛ اگر برنامه باید پایان یابد False برمی‌گرداند."""
        parts = line.split()
        if not parts:
            return True
        cmd, args = parts[0].lower(), parts[1:]
        try:
            if cmd in ("quit", "exit"):
                return False
            elif cmd == "help":
                self.say(HELP)
            elif cmd == "complete":
                self._complete(args)
            elif cmd == "suggest":
                self._suggest(args, fuzzy=False)
            elif cmd == "suggest2":
                self._suggest(args, fuzzy=True)
            elif cmd == "next":
                self._next(args)
            elif cmd == "choose":
                self._choose(args)
            elif cmd == "count":
                self._count(args)
            elif cmd == "add":
                self._add(args)
            elif cmd == "delete":
                self._delete(args)
            elif cmd == "corpus":
                self._corpus(args)
            elif cmd == "save":
                self._save(args)
            elif cmd == "load":
                self._load(args)
            elif cmd == "stats":
                self._stats(args)
            else:
                self.say("فرمان ناشناخته: %s (برای راهنما help را بزنید)" % cmd)
        except KeyError as exc:
            self.say("خطا: واژه‌ی «%s» در فرهنگ لغت نیست." % exc.args[0])
        except (ValueError, OSError) as exc:  # شامل FormatError و UnicodeDecodeError
            self.say("خطا: %s" % exc)
        return True

    # ------------------------------------------------------------ کمکی‌ها
    @staticmethod
    def _need(args, low, high, usage):
        if not low <= len(args) <= high:
            raise ValueError("نحوه‌ی استفاده: " + usage)

    @staticmethod
    def _int_arg(text, name):
        if not text.isdecimal() or int(text) < 1:  # ارقام فارسی هم پذیرفته می‌شوند
            raise ValueError("%s باید عدد صحیح مثبت باشد" % name)
        return int(text)

    def _k_arg(self, args):
        return self._int_arg(args[1], "k") if len(args) == 2 else DEFAULT_K

    def _print_results(self, results):
        for i, item in enumerate(results, start=1):
            word, freq = item[0], item[1]
            extra = "، فاصله %s" % fa(item[2]) if len(item) == 3 else ""
            self.say("%s. %s (بسامد %s%s)" % (fa(i), word, fa(freq), extra))

    # ------------------------------------------------------------- فرمان‌ها
    def _complete(self, args):
        self._need(args, 1, 2, "complete <پیشوند> [k]")
        results = self.engine.complete(args[0], self._k_arg(args))
        self.last = results
        if results:
            self._print_results(results)
        else:
            self.say("هیچ واژه‌ای با این پیشوند پیدا نشد.")

    def _suggest(self, args, fuzzy):
        self._need(args, 1, 2, "suggest2 <واژه> [k]" if fuzzy else "suggest <واژه> [k]")
        k = self._k_arg(args)
        word = normalize_word(args[0])
        freq = self.engine.frequency(word)
        if freq > 0:
            self.last = []
            self.say("«%s» در فرهنگ لغت هست (بسامد %s)." % (word, fa(freq)))
            return
        if fuzzy:
            results = self.engine.suggest_fuzzy(word, k)
        else:
            results = self.engine.suggest(word, k)
        self.last = results
        if results:
            self.say("«%s» در فرهنگ لغت نیست. پیشنهادها:" % word)
            self._print_results(results)
        else:
            self.say("«%s» در فرهنگ لغت نیست و پیشنهادی پیدا نشد." % word)

    def _next(self, args):
        self._need(args, 1, 2, "next <واژه> [k]")
        results = self.engine.next_words(args[0], self._k_arg(args))
        self.last = results
        if results:
            self.say("واژه‌های محتمل بعد از «%s»:" % normalize_word(args[0]))
            self._print_results(results)
        else:
            self.say("جفت‌واژه‌ای با این واژه در پیکره پیدا نشد.")

    def _choose(self, args):
        self._need(args, 1, 1, "choose <شماره|واژه>")
        target = args[0]
        if target.isdecimal():
            index = int(target)
            if not 1 <= index <= len(self.last):
                raise ValueError("شماره‌ی %s در آخرین فهرست نیست" % fa(index))
            target = self.last[index - 1][0]
        new_freq = self.engine.learn(target)
        self.say("بسامد «%s» به %s افزایش یافت." % (normalize_word(target), fa(new_freq)))

    def _count(self, args):
        self._need(args, 1, 1, "count <پیشوند>")
        n = self.engine.count_prefix(args[0])
        self.say("تعداد واژه‌های دارای پیشوند «%s»: %s" % (args[0], fa(n, True)))

    def _add(self, args):
        self._need(args, 1, 2, "add <واژه> [بسامد]")
        freq = self._int_arg(args[1], "بسامد") if len(args) == 2 else 1
        word = self.engine.add_word(args[0], freq)
        self.say("«%s» افزوده شد (بسامد %s)." % (word, fa(self.engine.frequency(word))))

    def _delete(self, args):
        self._need(args, 1, 1, "delete <واژه>")
        word = normalize_word(args[0])
        if self.engine.delete_word(word):
            self.say("«%s» حذف شد." % word)
        else:
            self.say("«%s» در فرهنگ لغت نبود." % word)

    def _corpus(self, args):
        self._need(args, 1, 99, "corpus <مسیر>")
        count = self.engine.load_corpus(" ".join(args))
        self.say("%s واژه خوانده شد؛ فرهنگ اکنون %s واژه‌ی متمایز دارد."
                 % (fa(count, True), fa(len(self.engine.trie), True)))

    def _save(self, args):
        self._need(args, 1, 99, "save <مسیر>")
        n = self.engine.save(" ".join(args))
        self.say("%s واژه ذخیره شد." % fa(n, True))

    def _load(self, args):
        self._need(args, 1, 99, "load <مسیر>")
        n = self.engine.load(" ".join(args))
        self.last = []
        self.say("%s واژه بارگذاری شد." % fa(n, True))

    def _stats(self, args):
        self._need(args, 0, 0, "stats")
        s = self.engine.stats()
        self.say("تعداد واژه‌ها: %s" % fa(s.words, True))
        self.say("تعداد گره‌ها: %s" % fa(s.nodes, True))


def _utf8_streams():
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="vazheyab", description="واژه‌یاب: تکمیل خودکار و پیشنهاد املایی فارسی"
    )
    parser.add_argument("--corpus", action="append", default=[], metavar="FILE",
                        help="پیکره‌ی متنی UTF-8 (می‌تواند چند بار بیاید)")
    parser.add_argument("--dict", metavar="FILE", help="فرهنگ ذخیره‌شده با فرمان save")
    parser.add_argument("--bigram", action="store_true",
                        help="ساختن جفت‌واژه‌ها هنگام خواندن پیکره (برای فرمان next)")
    args = parser.parse_args(argv)

    _utf8_streams()
    session = Session(Engine(bigrams=args.bigram))
    if args.dict:
        session.run("load " + args.dict)
    for path in args.corpus:
        session.run("corpus " + path)

    interactive = sys.stdin.isatty()
    if interactive:
        session.say("واژه‌یاب — برای راهنما help را بزنید.")
    while True:
        if interactive:
            sys.stdout.write("> ")
            sys.stdout.flush()
        line = sys.stdin.readline()
        if not line:  # پایان ورودی
            break
        if not interactive:
            session.say("> " + line.rstrip("\n"))
        if not session.run(line):
            break
    return 0
