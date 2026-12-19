#!/usr/bin/env python3
"""Bijoy-layout Bangla typing app for Linux (PySide6)."""
import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QTextEdit, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QFileDialog, QSpinBox, QLabel)
from PySide6.QtGui import QFont, QFontDatabase, QTextCursor
from PySide6.QtCore import Qt

REPH = "REPH"
DZ, DHZ, YZ = "\u09dc", "\u09dd", "\u09df"          # ড় ঢ় য়
N = {'1':'১','2':'২','3':'৩','4':'৪','5':'৫','6':'৬','7':'৭','8':'৮','9':'৯','0':'০','-':'-','=':'=',
     'q':'ঙ','w':'য','e':'ড','r':'প','t':'ট','y':'চ','u':'জ','i':'হ','o':'গ','p':DZ,'[':'[',']':']','\\':'ৎ',
     'a':'ৃ','s':'ু','d':'ি','f':'া','g':'্','h':'ব','j':'ক','k':'ত','l':'দ',';':';',"'":"'",
     'z':'্র','x':'ও','c':'ে','v':'র','b':'ন','n':'স','m':'ম',',':',','.':'.','/':'/'}
S = {'!':'!','@':'@','#':'#','$':'৳','%':'%','^':'^','&':'ঁ','*':'*','(':'(',')':')','_':'_','+':'+',
     'Q':'ং','W':YZ,'E':'ঢ','R':'ফ','T':'ঠ','Y':'ছ','U':'ঝ','I':'ঞ','O':'ঘ','P':DHZ,'{':'{','}':'}','|':'ঃ',
     'A':REPH,'S':'ূ','D':'ী','F':'অ','G':'।','H':'ভ','J':'খ','K':'থ','L':'ধ',':':':','"':'"',
     'Z':'্য','X':'ৗ','C':'ৈ','V':'ল','B':'ণ','N':'ষ','M':'শ','<':'<','>':'>','?':'?'}
MAP = {**N, **S}
SH = dict(zip("1234567890-=[]\\;',./", '!@#$%^&*()_+{}|:"<>?'))
ROWS = ["1234567890-=", "qwertyuiop[]\\", "asdfghjkl;'", "zxcvbnm,./"]

CONS = set("কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহৎ" + DZ + DHZ + YZ)
SIGNS = set("ািীুূৃেৈোৌৗঁংঃ")
PRE = set("িেৈ")
INDEP = {'া':'আ','ি':'ই','ী':'ঈ','ু':'উ','ূ':'ঊ','ৃ':'ঋ','ে':'এ','ৈ':'ঐ','ৗ':'ঔ'}

class Engine:
    def __init__(self): self.reset()
    def reset(self): self.pre = None; self.mode = None; self.g = False
    @staticmethod
    def before(ed, n=1):
        c = ed.textCursor(); p = c.positionInBlock()
        return c.block().text()[max(0, p - n):p]
    @staticmethod
    def delprev(ed):
        c = ed.textCursor(); c.deletePreviousChar(); ed.setTextCursor(c)

    def process(self, ed, v):
        last = self.before(ed)
        if v == REPH:                      # type after the letter; moves before the last cluster
            s = self.before(ed, 30); j = len(s)
            while j > 0 and s[j-1] in SIGNS: j -= 1
            if j > 0 and s[j-1] in CONS:
                j -= 1
                while j >= 2 and s[j-1] == '্' and s[j-2] in CONS: j -= 2
            c = ed.textCursor(); end = c.position(); c2 = QTextCursor(c)
            c2.setPosition(end - (len(s) - j)); c2.insertText("র্")
            c3 = ed.textCursor(); c3.setPosition(end + 2); ed.setTextCursor(c3)
            self.reset(); return
        if self.g and last == '্' and v in INDEP:      # g + vowel sign = independent vowel
            self.delprev(ed); ed.insertPlainText(INDEP[v]); self.reset(); return
        if v in ('া', 'ৗ') and last == 'ে':          # ো / ৌ
            self.delprev(ed); ed.insertPlainText('ো' if v == 'া' else 'ৌ'); self.reset(); return
        if v in PRE:                                 # visual-order prekar
            ed.insertPlainText(v); self.pre, self.mode, self.g = v, 'fresh', False; return
        if v in CONS:
            if self.pre and self.mode == 'fresh' and last == self.pre:
                self.delprev(ed); ed.insertPlainText(v + self.pre); self.mode = 'open'
            elif self.pre and self.mode == 'wait':
                ed.insertPlainText(v + self.pre); self.mode = 'open'
            else:
                ed.insertPlainText(v); self.reset()
            return
        if v in ('্', '্র', '্য'):
            if self.pre and self.mode == 'open' and last == self.pre:
                self.delprev(ed); ed.insertPlainText(v)
                if v == '্': self.mode = 'wait'
                else: ed.insertPlainText(self.pre)
            else:
                ed.insertPlainText(v); self.reset(); self.g = (v == '্')
            return
        ed.insertPlainText(v); self.reset()

class BanglaEdit(QTextEdit):
    def __init__(self):
        super().__init__(); self.engine = Engine(); self.bangla = True
        self.setAcceptRichText(False)
    def keyPressEvent(self, e):
        mods = e.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)
        t = e.text()
        if self.bangla and not mods and t in MAP:
            self.engine.process(self, MAP[t]); return
        self.engine.reset(); super().keyPressEvent(e)
    def mousePressEvent(self, e): self.engine.reset(); super().mousePressEvent(e)

class Win(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("বিজয় বাংলা টাইপিং (লিনাক্স)"); self.resize(980, 640)
        self.ed = BanglaEdit(); self.shift = False; self.keys = []
        fams = set(QFontDatabase.families())
        for f in ("Noto Sans Bengali", "Kalpurush", "SolaimanLipi", "Lohit Bengali", "Nikosh"):
            if f in fams: self.ed.setFont(QFont(f, 18)); break
        else: self.ed.setFont(QFont(self.ed.font().family(), 18))
        root = QWidget(); lay = QVBoxLayout(root); self.setCentralWidget(root)
        bar = QHBoxLayout()
        self.lang = QPushButton("বাংলা (F9)"); self.lang.setCheckable(True); self.lang.setChecked(True)
        self.lang.clicked.connect(self.toggle); self.lang.setFocusPolicy(Qt.NoFocus)
        self.sh = QPushButton("Shift"); self.sh.setCheckable(True)
        self.sh.setFocusPolicy(Qt.NoFocus); self.sh.clicked.connect(self.set_shift)
        for name, fn in (("খুলুন", self.open), ("সংরক্ষণ", self.save), ("কপি", lambda: (self.ed.selectAll(), self.ed.copy())), ("মুছুন", self.ed.clear)):
            b = QPushButton(name); b.setFocusPolicy(Qt.NoFocus); b.clicked.connect(fn); bar.addWidget(b)
        sp = QSpinBox(); sp.setRange(8, 72); sp.setValue(18); sp.setFocusPolicy(Qt.ClickFocus)
        sp.valueChanged.connect(lambda n: self.ed.setFont(QFont(self.ed.font().family(), n)))
        bar.addWidget(self.lang); bar.addWidget(self.sh); bar.addStretch(); bar.addWidget(QLabel("ফন্ট:")); bar.addWidget(sp)
        lay.addLayout(bar); lay.addWidget(self.ed, 1)
        for row in ROWS:                                   # on-screen keyboard
            h = QHBoxLayout(); h.addStretch()
            for k in row:
                b = QPushButton(); b.setFixedSize(56, 48); b.setFocusPolicy(Qt.NoFocus)
                b.clicked.connect(lambda _=False, k=k: self.click(k)); h.addWidget(b); self.keys.append((k, b))
            h.addStretch(); lay.addLayout(h)
        sb = QPushButton("Space"); sb.setFocusPolicy(Qt.NoFocus); sb.setFixedHeight(40)
        sb.clicked.connect(lambda: self.ed.insertPlainText(" ")); lay.addWidget(sb)
        self.refresh(); self.ed.setFocus()
    def val(self, k, shift):
        ch = (k.upper() if k.isalpha() else SH[k]) if shift else k
        return MAP[ch]
    def refresh(self):
        for k, b in self.keys:
            v = self.val(k, self.shift); b.setText("র্" if v == REPH else ("◌" + v if v in SIGNS or v.startswith('্') else v))
    def set_shift(self): self.shift = self.sh.isChecked(); self.refresh()
    def click(self, k):
        self.ed.engine.process(self.ed, self.val(k, self.shift)); self.ed.setFocus()
        if self.shift: self.sh.setChecked(False); self.set_shift()
    def toggle(self):
        self.ed.bangla = self.lang.isChecked(); self.lang.setText("বাংলা (F9)" if self.ed.bangla else "English (F9)")
        self.ed.engine.reset(); self.ed.setFocus()
    def keyPressEvent(self, e):
        if e.key() == Qt.Key_F9: self.lang.toggle(); self.toggle()
        else: super().keyPressEvent(e)
    def open(self):
        p, _ = QFileDialog.getOpenFileName(self, "খুলুন", "", "Text (*.txt);;All (*)")
        if p: self.ed.setPlainText(open(p, encoding="utf-8").read())
    def save(self):
        p, _ = QFileDialog.getSaveFileName(self, "সংরক্ষণ", "lekha.txt", "Text (*.txt)")
        if p: open(p, "w", encoding="utf-8").write(self.ed.toPlainText())

if __name__ == "__main__":
    app = QApplication(sys.argv); w = Win(); w.show(); sys.exit(app.exec())
