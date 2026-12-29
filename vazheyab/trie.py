"""درخت پیشوندی (Trie) با فرزندان در لیست پیوندی مرتب.

طراحی
-----
* هر گره یک نویسه‌ی یونیکد دارد و فرزندانش در یک لیست پیوندی یک‌طرفه نگه
  داشته می‌شوند که بر اساس نقطه‌کد یونیکد مرتب است (بدون dict و بدون آرایه‌ی
  بزرگ برای هر گره). پیمایش پیش‌ترتیب درخت در نتیجه واژه‌ها را به ترتیب
  الفبایی (نقطه‌کد) می‌دهد.
* ``freq`` بسامد واژه‌ای است که در این گره تمام می‌شود (۰ یعنی گره پایانی نیست).
* ``words_below`` تعداد واژه‌های متمایز در زیردرخت گره (با خود گره) است؛ با آن
  شمارش واژه‌های یک پیشوند در O(P·σ) انجام می‌شود و هرس گره‌های بی‌مصرف در حذف
  ساده است.

پیچیدگی (L = طول واژه، σ = بیشینه‌ی تعداد فرزندان یک گره، N = تعداد گره‌ها)
----------------------------------------------------------------------------
* insert / frequency / delete / count_prefix : O(L·σ)
* items(prefix)                              : O(P·σ + S·L) (S = گره‌های زیردرخت؛ ساختن
                                               رشته‌ی مسیر هر گره تا L نویسه کپی می‌کند)
* fuzzy(word, d)                             : حداکثر O(N·|word|)، اما هرس باعث می‌شود
                                               فقط بخش کوچکی از درخت دیده شود
* حافظه                                      : O(N)
"""


class TrieInvariantError(Exception):
    """وقتی check_invariants ساختار را خراب بیابد پرتاب می‌شود."""


class TrieNode:
    __slots__ = ("char", "freq", "words_below", "first_child", "next_sibling")

    def __init__(self, char):
        self.char = char
        self.freq = 0
        self.words_below = 0
        self.first_child = None
        self.next_sibling = None


class Trie:
    def __init__(self):
        self._root = TrieNode("")
        self._node_count = 1  # ریشه هم شمرده می‌شود

    # ------------------------------------------------------------------ اطلاعات
    def __len__(self):
        """تعداد واژه‌های متمایز."""
        return self._root.words_below

    def __contains__(self, word):
        return isinstance(word, str) and self.frequency(word) > 0

    @property
    def node_count(self):
        return self._node_count

    # --------------------------------------------------------- ابزارهای داخلی
    @staticmethod
    def _check_word(word):
        if not isinstance(word, str):
            raise TypeError("واژه باید رشته (str) باشد")
        if not word:
            raise ValueError("واژه نباید خالی باشد")

    @staticmethod
    def _find_child(node, ch):
        child = node.first_child
        while child is not None and child.char < ch:
            child = child.next_sibling
        if child is not None and child.char == ch:
            return child
        return None

    def _child_or_create(self, node, ch):
        """فرزند با نویسه‌ی ch را برمی‌گرداند؛ اگر نبود، در جای مرتب درجش می‌کند."""
        prev = None
        cur = node.first_child
        while cur is not None and cur.char < ch:
            prev = cur
            cur = cur.next_sibling
        if cur is not None and cur.char == ch:
            return cur
        new = TrieNode(ch)
        new.next_sibling = cur
        if prev is None:
            node.first_child = new
        else:
            prev.next_sibling = new
        self._node_count += 1
        return new

    def _find_node(self, text):
        if not isinstance(text, str):
            raise TypeError("ورودی باید رشته (str) باشد")
        node = self._root
        for ch in text:
            node = self._find_child(node, ch)
            if node is None:
                return None
        return node

    # --------------------------------------------------------------- عملیات اصلی
    def insert(self, word, freq=1):
        """word را با بسامد freq درج می‌کند (اگر بود، freq به بسامدش اضافه می‌شود).

        اگر واژه تازه بوده باشد True برمی‌گرداند.
        مسیر واژه فقط یک بار پیمایش می‌شود.
        """
        self._check_word(word)
        if not isinstance(freq, int) or isinstance(freq, bool):
            raise TypeError("بسامد باید عدد صحیح باشد")
        if freq < 1:
            raise ValueError("بسامد باید دست‌کم ۱ باشد")

        node = self._root
        path = [node]
        for ch in word:
            node = self._child_or_create(node, ch)
            path.append(node)

        is_new = node.freq == 0
        if is_new:
            for path_node in path:
                path_node.words_below += 1

        node.freq += freq
        return is_new

    def frequency(self, word):
        """بسامد word؛ ۰ اگر در درخت نباشد."""
        node = self._find_node(word)
        return node.freq if node is not None else 0

    def count_prefix(self, prefix):
        """تعداد واژه‌های متمایزی که با prefix شروع می‌شوند (prefix خالی: همه)."""
        node = self._find_node(prefix)
        return node.words_below if node is not None else 0

    def child_chars(self, prefix=""):
        """نویسه‌ی فرزندان گره‌ی prefix را به ترتیب لیست پیوندی برمی‌گرداند."""
        node = self._find_node(prefix)
        if node is None:
            return ""
        out = ""
        child = node.first_child
        while child is not None:
            out += child.char
            child = child.next_sibling
        return out

    def delete(self, word):
        """واژه را حذف می‌کند و گره‌های بی‌مصرف را هرس می‌کند.

        اگر واژه وجود داشته باشد True و در غیر این صورت False برمی‌گرداند.
        مسیر واژه فقط یک بار پیمایش می‌شود.
        """
        self._check_word(word)

        node = self._root
        path = [node]

        # پیمایش مسیر واژه فقط یک بار
        for ch in word:
            node = self._find_child(node, ch)

            if node is None:
                return False

            path.append(node)

        # وجود داشتن مسیر به معنی وجود داشتن خود واژه نیست
        if node.freq == 0:
            return False

        # حذف واژه
        node.freq = 0

        # به‌روزرسانی تعداد واژه‌های زیر هر گره
        for path_node in path:
            path_node.words_below -= 1

        # هرس گره‌های بدون واژه از پایین به بالا
        for i in range(len(path) - 1, 0, -1):
            child = path[i]

            if child.words_below == 0:
                parent = path[i - 1]
                self._unlink_child(parent, child)
                self._node_count -= 1
            else:
                break

        return True

    @staticmethod
    def _unlink_child(node, child):
        prev = None
        cur = node.first_child
        while cur is not child:
            prev = cur
            cur = cur.next_sibling
        if prev is None:
            node.first_child = child.next_sibling
        else:
            prev.next_sibling = child.next_sibling

    # ------------------------------------------------------------------ پیمایش
    def items(self, prefix=""):
        """فهرست (واژه، بسامد) همه‌ی واژه‌های دارای prefix، به ترتیب نقطه‌کد.

        فقط زیردرخت prefix پیمایش می‌شود، نه کل درخت.
        """
        node = self._find_node(prefix)
        out = []
        if node is not None:
            self._collect(node, prefix, out)
        return out

    def _collect(self, node, text, out):
        if node.freq > 0:
            out.append((text, node.freq))
        child = node.first_child
        while child is not None:
            self._collect(child, text + child.char, out)
            child = child.next_sibling

    # ------------------------------------------ جست‌وجوی تقریبی (امتیازی: فاصله‌ی ۲)
    def fuzzy(self, word, max_dist=2):
        """همه‌ی واژه‌های درخت با فاصله‌ی ویرایشی (Levenshtein) حداکثر max_dist از word.

        خروجی: فهرست (واژه، فاصله، بسامد).

        ایده: در پیمایش درخت، برای هر گره یک «ردیف» از جدول فاصله‌ی ویرایشی نگه
        می‌داریم: row[i] = فاصله‌ی رشته‌ی مسیر ریشه تا این گره با word[:i]. ردیف هر
        گره از ردیف پدرش با یک مرحله‌ی محاسبه ساخته می‌شود. اگر کوچک‌ترین عدد ردیف
        از max_dist بیشتر شد، هیچ نوه‌ای هم نمی‌تواند به اندازه‌ی کافی نزدیک باشد و
        کل آن زیردرخت رد می‌شود (هرس).
        """
        if not isinstance(word, str):
            raise TypeError("ورودی باید رشته (str) باشد")
        if not isinstance(max_dist, int) or isinstance(max_dist, bool) or max_dist < 0:
            raise ValueError("max_dist باید عدد صحیح نامنفی باشد")
        found = []
        first_row = list(range(len(word) + 1))  # ریشه: فاصله‌ی رشته‌ی خالی با word[:i]
        child = self._root.first_child
        while child is not None:
            self._fuzzy_walk(child, child.char, word, first_row, max_dist, found)
            child = child.next_sibling
        return found

    def _fuzzy_walk(self, node, text, word, prev_row, max_dist, found):
        row = [prev_row[0] + 1]
        for i in range(1, len(word) + 1):
            cost = 0 if word[i - 1] == node.char else 1
            row.append(min(row[i - 1] + 1,              # درج
                           prev_row[i] + 1,             # حذف
                           prev_row[i - 1] + cost))     # تطابق یا جایگزینی
        if node.freq > 0 and row[-1] <= max_dist:
            found.append((text, row[-1], node.freq))
        if min(row) <= max_dist:  # وگرنه این زیردرخت هرس می‌شود
            child = node.first_child
            while child is not None:
                self._fuzzy_walk(child, text + child.char, word, row, max_dist, found)
                child = child.next_sibling

    # ---------------------------------------------------------- اعتبارسنجی
    def check_invariants(self):
        """ناورداهای ساختار را بررسی می‌کند؛ در صورت خرابی TrieInvariantError."""
        nodes, _words = self._check_node(self._root, True)
        if nodes != self._node_count:
            raise TrieInvariantError(
                "node_count نادرست: %d به‌جای %d" % (self._node_count, nodes)
            )
        return True

    def _check_node(self, node, is_root):
        nodes = 1
        words = 1 if node.freq > 0 else 0
        if node.freq < 0:
            raise TrieInvariantError("بسامد منفی")
        prev = None
        child = node.first_child
        while child is not None:
            if len(child.char) != 1:
                raise TrieInvariantError("نویسه‌ی گره باید یک نویسه باشد")
            if prev is not None and not prev < child.char:
                raise TrieInvariantError("فرزندان به‌طور اکید مرتب نیستند")
            n, w = self._check_node(child, False)
            nodes += n
            words += w
            prev = child.char
            child = child.next_sibling
        if node.words_below != words:
            raise TrieInvariantError(
                "words_below نادرست: %d به‌جای %d" % (node.words_below, words)
            )
        if not is_root and words == 0:
            raise TrieInvariantError("گره‌ی بی‌مصرف (بدون هیچ واژه در زیردرخت)")
        return nodes, words
