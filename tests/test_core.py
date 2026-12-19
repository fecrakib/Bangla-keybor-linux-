import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bijoy_core import *

KC = {v: k for k, v in KEYCODE.items()}
SHIFT_L, SHIFT_R_REL = 0xffe1, 1 << 30


def type_keys(s, mode="bn", sess=None):
    """আসল কীবোর্ডের মতো: বড় হাতের অক্ষরের আগে Shift press, পরে Shift release পাঠায়।"""
    sess = sess or Session(mode=mode)
    out = ""
    for ch in s:
        if ch in SH.values() or ch.isupper():
            base = ch.lower() if ch.isalpha() else next(k for k, v in SH.items() if v == ch)
            r = sess.handle(SHIFT_L, 50, 0); out += r.commit
            r = sess.handle(ord(ch), KC[base], SHIFT_MASK); out += r.commit
            r = sess.handle(SHIFT_L, 50, RELEASE_MASK); out += r.commit
        elif ch == " ":
            r = sess.handle(0x20, 57, 0); out += r.commit
        else:
            r = sess.handle(ord(ch), KC[ch], 0); out += r.commit
    return out + sess.preedit


class Nirdeshika(unittest.TestCase):
    def check(self, table):
        for expect, keys in table.items():
            self.assertEqual(type_keys(keys), expect, "%s <- %s" % (expect, keys))

    def test_vowels(self):          # নির্দেশিকা ও ভিডিওর তালিকা: g + কার
        self.check({"আ": "gf", "ই": "gd", "ঈ": "gD", "উ": "gs", "ঊ": "gS", "ঋ": "ga",
                    "এ": "gc", "ঐ": "gC", "ঔ": "gX", "অ": "F", "ও": "x"})

    def test_kar(self):
        self.check({"কা": "jf", "কি": "dj", "কী": "jD", "কু": "js", "কূ": "jS", "কৃ": "ja",
                    "কে": "cj", "কৈ": "Cj", "কো": "cjf", "কৌ": "cjX"})

    def test_conjuncts(self):
        self.check({"ক্ষ": "jgN", "জ্ঞ": "ugI", "হ্ম": "igm", "দ্ধ": "lgL", "ন্ত": "bgk",
                    "ক্র": "jz", "ব্য": "hZ", "স্ত্র": "ngkz", "ক্ষি": "djgN", "ক্ষো": "cjgNf",
                    "বিদ্যা": "dhlZf", "ক্ষেত্র": "cjgNkz"})

    def test_reph(self):
        self.check({"ধর্ম": "LmA", "সূর্য": "nSwA", "ব্যর্থ": "hZKA", "কর্মী": "jmAD"})

    def test_ra_zwj(self):
        self.assertEqual(type_keys("vZ"), "র\u200d্য")
        self.assertEqual(type_keys("jzZ"), "ক্র্য")

    def test_misc(self):
        self.check({"বিজ" + YZ: "dhuW", DZ: "p", DHZ: "P", "ৎ": "\\", "ঁ": "&", "ং": "Q", "ঃ": "|",
                    "১২৩": "123", "৳": "$", "।": "G"})

    def test_digits_and_punct_commit(self):
        self.assertEqual(type_keys("jf1"), "কা১")


class ShiftBug(unittest.TestCase):
    """আগের বাগ: Shift চাপলেই শব্দ কমিট হয়ে যেত, তাই g+Shift+D (ঈ), ঊ, ঐ, ঔ ও রেফ কাজ করত না।"""

    def test_shift_press_does_not_flush(self):
        s = Session()
        s.handle(ord('g'), KC['g'], 0)
        r = s.handle(SHIFT_L, 50, 0)
        self.assertFalse(r.handled)
        self.assertEqual(r.commit, "")
        self.assertEqual(s.preedit, "্")

    def test_long_i_and_friends(self):
        for exp, k in (("ঈ", "gD"), ("ঊ", "gS"), ("ঐ", "gC"), ("ঔ", "gX")):
            s = Session(); out = type_keys(k, sess=s)
            self.assertEqual(out, exp)

    def test_capslock_ignored(self):
        s = Session()
        r = s.handle(ord('J'), KC['j'], LOCK_MASK)       # CapsLock চালু, Shift নেই -> ক
        self.assertEqual(s.preedit, "ক")

    def test_other_layout_keycode_fallback(self):
        s = Session()
        s.handle(0x1000995, KC['j'], 0)                  # bn xkb লেআউটে j কী -> কিন্তু keyval ASCII নয়
        self.assertEqual(s.preedit, "ক")
        s.handle(0x1000995, KC['d'], SHIFT_MASK)
        self.assertEqual(s.preedit, "কী")


class Modes(unittest.TestCase):
    def test_f9_toggle(self):
        s = Session()
        r = s.handle(KEY_F9, 67, 0)
        self.assertTrue(r.handled and r.mode_changed and s.mode == "en")
        r = s.handle(ord('j'), KC['j'], 0)
        self.assertFalse(r.handled)                       # ইংরেজি মোডে কী পাস হয়
        s.handle(KEY_F9, 67, 0)
        self.assertEqual(s.mode, "bn")

    def test_toggle_commits_word(self):
        s = Session(); s.handle(ord('j'), KC['j'], 0)
        r = s.handle(KEY_F9, 67, 0)
        self.assertEqual(r.commit, "ক")

    def test_space_commits_and_passes(self):
        s = Session(); s.handle(ord('j'), KC['j'], 0)
        r = s.handle(0x20, 57, 0)
        self.assertEqual((r.commit, r.handled), ("ক", False))

    def test_ctrl_passes(self):
        s = Session(); s.handle(ord('j'), KC['j'], 0)
        r = s.handle(ord('c'), KC['c'], CONTROL_MASK)
        self.assertEqual((r.commit, r.handled), ("ক", False))

    def test_backspace(self):
        s = Session(); type_keys("jf", sess=s)
        self.assertTrue(s.handle(KEY_BACKSPACE, 14, 0).handled)
        self.assertEqual(s.preedit, "ক")
        s = Session(); s.handle(KEY_BACKSPACE, 14, 0)
        self.assertFalse(s.handle(KEY_BACKSPACE, 14, 0).handled)


if __name__ == "__main__":
    unittest.main(verbosity=2)
