"""اجرای خودکار همه‌ی آزمون‌ها:  python run_tests.py"""

import pathlib
import sys
import unittest

root = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.discover(str(root / "tests"), top_level_dir=str(root))
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
