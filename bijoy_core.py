#!/usr/bin/env python3
"""bijoy_core.py - বিজয় কীবোর্ডের মূল ইঞ্জিন (IBus/GTK/Qt কিছুই import করে না, তাই সহজে টেস্ট করা যায়)

* লেআউট: বিজয় (নির্দেশিকা ২০২৫) - ইউনিকোড আউটপুট
* Engine  : একটি শব্দের বাফার ও বিজয়ের নিয়ম (প্রি-কার, যুক্তাক্ষর, রেফ, g + স্বরচিহ্ন)
* Session : IBus-এর key-event (keyval, keycode, state) সামলায়; Bangla/English মোড ও F9 টগল সহ
"""
import json
import os
import unicodedata

REPH = "REPH"
ZWJ = "\u200d"
DZ, DHZ, YZ = "\u09dc", "\u09dd", "\u09df"        # ড় ঢ় য়

# ---------------------------------------------------------------- লেআউট
# N = Shift ছাড়া, S = Shift সহ  (কী = US QWERTY-র অক্ষর)
N = {'1': '১', '2': '২', '3': '৩', '4': '৪', '5': '৫', '6': '৬', '7': '৭', '8': '৮', '9': '৯', '0': '০',
     '-': '-', '=': '=', '`': '\u2018',
     'q': 'ঙ', 'w': 'য', 'e': 'ড', 'r': 'প', 't': 'ট', 'y': 'চ', 'u': 'জ', 'i': 'হ', 'o': 'গ', 'p': DZ,
     '[': '[', ']': ']', '\\': 'ৎ',
     'a': 'ৃ', 's': 'ু', 'd': 'ি', 'f': 'া', 'g': '্', 'h': 'ব', 'j': 'ক', 'k': 'ত', 'l': 'দ',
     ';': ';', "'": '\u2019',
     'z': '্র', 'x': 'ও', 'c': 'ে', 'v': 'র', 'b': 'ন', 'n': 'স', 'm': 'ম', ',': ',', '.': '.', '/': '/'}
S = {'!': '!', '@': '@', '#': '#', '$': '৳', '%': '%', '^': '^', '&': 'ঁ', '*': '*', '(': '(', ')': ')',
     '_': '_', '+': '+', '~': '\u201c',
     'Q': 'ং', 'W': YZ, 'E': 'ঢ', 'R': 'ফ', 'T': 'ঠ', 'Y': 'ছ', 'U': 'ঝ', 'I': 'ঞ', 'O': 'ঘ', 'P': DHZ,
     '{': '{', '}': '}', '|': 'ঃ',
     'A': REPH, 'S': 'ূ', 'D': 'ী', 'F': 'অ', 'G': '।', 'H': 'ভ', 'J': 'খ', 'K': 'থ', 'L': 'ধ',
     ':': ':', '"': '\u201d',
     'Z': '্য', 'X': 'ৗ', 'C': 'ৈ', 'V': 'ল', 'B': 'ণ', 'N': 'ষ', 'M': 'শ', '<': '<', '>': '>', '?': '?'}
MAP = {**N, **S}
SH = dict(zip("1234567890-=[]\\;',./`", '!@#$%^&*()_+{}|:"<>?~'))   # Shift করলে US-কী কী হয়
ROWS = ["`1234567890-=", "qwertyuiop[]\\", "asdfghjkl;'", "zxcvbnm,./"]

# evdev keycode -> US-কী (লেআউট-নিরপেক্ষ ফলব্যাক)
KEYCODE = {41: '`', 2: '1', 3: '2', 4: '3', 5: '4', 6: '5', 7: '6', 8: '7', 9: '8', 10: '9', 11: '0',
           12: '-', 13: '=', 16: 'q', 17: 'w', 18: 'e', 19: 'r', 20: 't', 21: 'y', 22: 'u', 23: 'i',
           24: 'o', 25: 'p', 26: '[', 27: ']', 43: '\\', 30: 'a', 31: 's', 32: 'd', 33: 'f', 34: 'g',
           35: 'h', 36: 'j', 37: 'k', 38: 'l', 39: ';', 40: "'", 44: 'z', 45: 'x', 46: 'c', 47: 'v',
           48: 'b', 49: 'n', 50: 'm', 51: ',', 52: '.', 53: '/'}

CONS = set("কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহৎ" + DZ + DHZ + YZ)
SIGNS = set("ািীুূৃেৈোৌৗঁংঃ")
PRE = set("িেৈ")                                   # ব্যঞ্জনের আগে টাইপ হয় (visual order)
INDEP = {'া': 'আ', 'ি': 'ই', 'ী': 'ঈ', 'ু': 'উ', 'ূ': 'ঊ', 'ৃ': 'ঋ', 'ে': 'এ', 'ৈ': 'ঐ', 'ৗ': 'ঔ'}


def is_word_value(v):
    """true হলে মানটি শব্দের অংশ (অক্ষর/কার/হসন্ত); false হলে (অঙ্ক, বিরামচিহ্ন) শব্দ শেষ করে।"""
    if v == REPH:
        return True
    return unicodedata.category(v[0])[0] in "LM"


class Engine:
    """বর্তমান শব্দের বাফার। `buf` সবসময় বৈধ ইউনিকোড (লজিক্যাল ক্রম)।"""

    def __init__(self):
        self.buf = ""
        self.reset()

    def reset(self):
        self.pre = None      # অপেক্ষমাণ প্রি-কার (ি ে ৈ)
        self.mode = None     # 'fresh' | 'open' | 'wait'
        self.g = False       # এইমাত্র হসন্ত (g) টাইপ হয়েছে

    def clear(self):
        self.buf = ""
        self.reset()

    @staticmethod
    def _zwj(prefix):
        """র + ্য -> র‍্য (ফলা), কিন্তু ক্র + ্য -> ক্র্য"""
        return prefix.endswith("র") and not prefix.endswith("্র")

    def backspace(self):
        self.buf = self.buf[:-1]
        if self.buf.endswith(ZWJ):
            self.buf = self.buf[:-1]
        self.reset()

    def process(self, v):
        b = self.buf
        last = b[-1:]
        # ---- রেফ: ব্যঞ্জনের পরে Shift+A, র্ বসে ক্লাস্টারের আগে
        if v == REPH:
            if last == '্':
                return
            j = len(b)
            while j > 0 and b[j - 1] in SIGNS:
                j -= 1
            if j > 0 and b[j - 1] in CONS:
                j -= 1
                while j >= 2 and b[j - 1] == '্' and b[j - 2] in CONS:
                    j -= 2
            self.buf = b[:j] + "র্" + b[j:]
            self.reset()
            return
        # ---- g + স্বরচিহ্ন = স্বতন্ত্র স্বরবর্ণ (আ ই ঈ উ ঊ ঋ এ ঐ ঔ)
        if self.g and last == '্' and v in INDEP:
            self.buf = b[:-1] + INDEP[v]
            self.reset()
            return
        # ---- ো / ৌ
        if v in ('া', 'ৗ') and last == 'ে':
            self.buf = b[:-1] + ('ো' if v == 'া' else 'ৌ')
            self.reset()
            return
        # ---- প্রি-কার
        if v in PRE:
            self.buf += v
            self.pre, self.mode, self.g = v, 'fresh', False
            return
        # ---- ব্যঞ্জন
        if v in CONS:
            if self.pre and self.mode == 'fresh' and last == self.pre:
                self.buf = b[:-1] + v + self.pre
                self.mode = 'open'
            elif self.pre and self.mode == 'wait':
                self.buf += v + self.pre
                self.mode = 'open'
            else:
                self.buf += v
                self.reset()
            return
        # ---- হসন্ত / র-ফলা / য-ফলা
        if v in ('্', '্র', '্য'):
            zwj = ZWJ if v == '্য' else ""
            if self.pre and self.mode == 'open' and last == self.pre:
                body = b[:-1]
                z = zwj if (zwj and self._zwj(body)) else ""
                self.buf = body + z + v
                if v == '্':
                    self.mode = 'wait'
                else:
                    self.buf += self.pre
            else:
                z = zwj if (zwj and self._zwj(b)) else ""
                self.buf += z + v
                self.reset()
                self.g = (v == '্')
            return
        self.buf += v
        self.reset()


# ---------------------------------------------------------------- key-event সেশন
SHIFT_MASK, LOCK_MASK, CONTROL_MASK, MOD1_MASK = 1, 2, 4, 8
SUPER_MASK, HYPER_MASK, META_MASK, RELEASE_MASK = 1 << 26, 1 << 27, 1 << 28, 1 << 30
FLUSH_MODS = CONTROL_MASK | MOD1_MASK | SUPER_MASK | HYPER_MASK | META_MASK
KEY_BACKSPACE, KEY_F9 = 0xff08, 0xffc6


def is_modifier_keyval(kv):
    """Shift/Ctrl/Alt/Caps/Super... নিজে চাপলে শব্দ কমিট করা চলবে না (আগের বাগের মূল কারণ)।"""
    return 0xffe1 <= kv <= 0xffee or kv in (0xfe03, 0xff7e, 0xff7f)


def mode_file():
    d = os.environ.get("XDG_RUNTIME_DIR")
    if d and os.path.isdir(d):
        return os.path.join(d, "bijoy-linux.mode")
    return "/tmp/bijoy-linux-%d.mode" % os.getuid()


def read_mode():
    try:
        with open(mode_file(), encoding="utf-8") as f:
            return "en" if f.read().strip() == "en" else "bn"
    except OSError:
        return "bn"


def write_mode(m):
    try:
        with open(mode_file(), "w", encoding="utf-8") as f:
            f.write(m)
    except OSError:
        pass


def load_config():
    path = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"),
                        "bijoy-linux", "config.json")
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


class Result:
    __slots__ = ("handled", "commit", "mode_changed")

    def __init__(self):
        self.handled, self.commit, self.mode_changed = False, "", False


class Session:
    def __init__(self, toggle_keyval=KEY_F9, mode="bn"):
        self.e = Engine()
        self.mode = mode
        self.toggle_keyval = toggle_keyval

    @property
    def preedit(self):
        return self.e.buf

    def _flush(self, r):
        if self.e.buf:
            r.commit += self.e.buf
        self.e.clear()

    def set_mode(self, mode):
        r = Result()
        self._flush(r)
        self.mode = mode
        return r

    @staticmethod
    def _key(keyval, keycode, state):
        """US-লেআউটের কোন কী চাপা হয়েছে (Shift সহ) তা বের করে। CapsLock উপেক্ষা করে।"""
        if 32 < keyval < 127:
            ch = chr(keyval)
            if (state & LOCK_MASK) and ch.isalpha():      # keyval-এ CapsLock ঢুকে যায়, উল্টে দিই
                ch = ch.swapcase()
            return ch
        base = KEYCODE.get(keycode)                       # অন্য লেআউট চালু থাকলে (যেমন bn xkb)
        if base is None:
            return None
        if state & SHIFT_MASK:
            return base.upper() if base.isalpha() else SH.get(base, base)
        return base

    def handle(self, keyval, keycode, state):
        r = Result()
        if state & RELEASE_MASK:
            return r
        if is_modifier_keyval(keyval):                    # শুধু Shift/Ctrl চাপলে কিছুই করি না
            return r
        if keyval == self.toggle_keyval and not (state & (SHIFT_MASK | FLUSH_MODS)):
            self._flush(r)
            self.mode = "en" if self.mode == "bn" else "bn"
            r.handled, r.mode_changed = True, True
            return r
        if self.mode != "bn":
            return r
        if state & FLUSH_MODS:                            # Ctrl+C ইত্যাদি
            self._flush(r)
            return r
        if keyval == KEY_BACKSPACE and self.e.buf:
            self.e.backspace()
            r.handled = True
            return r
        ch = self._key(keyval, keycode, state)
        if ch in MAP:
            v = MAP[ch]
            self.e.process(v)
            if not is_word_value(v):
                self._flush(r)
            r.handled = True
            return r
        self._flush(r)                                    # Space, Enter, তীর... শব্দ কমিট করে কী পাস করে দিই
        return r
