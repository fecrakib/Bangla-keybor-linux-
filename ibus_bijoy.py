#!/usr/bin/env python3
"""ibus_bijoy.py - IBus ইনপুট মেথড ইঞ্জিন: বিজয় বাংলা (ব্রাউজার, LibreOffice, টার্মিনাল... সব অ্যাপে)

* F9 (বা ~/.config/bijoy-linux/config.json-এ দেওয়া কী) = বাংলা <-> English
* প্যানেল/ট্রে আইকনের সাথে মোড শেয়ার হয় ফাইলের মাধ্যমে (bijoy_core.mode_file)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gi
gi.require_version("IBus", "1.0")
from gi.repository import IBus, Gio, GLib, GObject   # noqa: E402

import bijoy_core as core   # noqa: E402

BN_LABEL, EN_LABEL = "বাংলা (বিজয়)", "English"
VERSION = "2.1"
LOG = os.path.expanduser("~/.cache/bijoy-linux/debug.log")


def dlog(msg):
    """config.json-এ {"debug": true} দিলে প্রতিটি কী-ইভেন্ট লগ হয়।"""
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except OSError:
        pass


def toggle_keyval():
    name = core.load_config().get("toggle_key", "F9")
    kv = IBus.keyval_from_name(str(name))
    return kv if kv else core.KEY_F9


class BijoyEngine(IBus.Engine):
    __gtype_name__ = "BijoyEngine"

    def __init__(self):
        super().__init__()
        self.s = core.Session(toggle_keyval=toggle_keyval(), mode=core.read_mode())
        self._props = None
        self._mon = None
        self.debug = bool(core.load_config().get("debug"))
        if self.debug:
            dlog("engine v%s started from %s" % (VERSION, os.path.abspath(__file__)))
        try:                                    # ট্রে আইকন মোড বদলালে ইঞ্জিনও জানবে
            f = Gio.File.new_for_path(core.mode_file())
            self._mon = f.monitor_file(Gio.FileMonitorFlags.NONE, None)
            self._mon.connect("changed", self._on_mode_file)
        except Exception:
            pass

    # ---- preedit / commit
    def _show(self):
        text = self.s.preedit
        if text:
            t = IBus.Text.new_from_string(text)
            t.append_attribute(IBus.AttrType.UNDERLINE, IBus.AttrUnderline.SINGLE, 0, len(text))
            self.update_preedit_text(t, len(text), True)
        else:
            self.hide_preedit_text()

    def _apply(self, r):
        if r.commit:
            self.commit_text(IBus.Text.new_from_string(r.commit))
        self._show()
        if r.mode_changed:
            core.write_mode(self.s.mode)
            self._refresh_props()
        return r.handled

    # ---- প্যানেল প্রপার্টি (IBus panel / কিছু ডেস্কটপে দেখায়)
    def _build_props(self):
        self._props = IBus.PropList()
        self._prop_bn = IBus.Property.new("mode-bn", IBus.PropType.RADIO, IBus.Text.new_from_string(BN_LABEL),
                                          "", IBus.Text.new_from_string("বাংলা টাইপ"), True, True,
                                          IBus.PropState.UNCHECKED, None)
        self._prop_en = IBus.Property.new("mode-en", IBus.PropType.RADIO, IBus.Text.new_from_string(EN_LABEL),
                                          "", IBus.Text.new_from_string("English typing"), True, True,
                                          IBus.PropState.UNCHECKED, None)
        sub = IBus.PropList()
        sub.append(self._prop_bn)
        sub.append(self._prop_en)
        self._menu = IBus.Property.new("mode-menu", IBus.PropType.MENU, IBus.Text.new_from_string("বিজয়"),
                                       self._icon(), IBus.Text.new_from_string("বাংলা / English (F9)"),
                                       True, True, IBus.PropState.UNCHECKED, sub)
        self._props.append(self._menu)

    def _icon(self):
        return "bijoy-bn" if self.s.mode == "bn" else "bijoy-en"

    def _refresh_props(self):
        try:
            if self._props is None:
                self._build_props()
            self._prop_bn.set_state(IBus.PropState.CHECKED if self.s.mode == "bn" else IBus.PropState.UNCHECKED)
            self._prop_en.set_state(IBus.PropState.CHECKED if self.s.mode == "en" else IBus.PropState.UNCHECKED)
            self._menu.set_icon(self._icon())
            self._menu.set_label(IBus.Text.new_from_string("বাংলা" if self.s.mode == "bn" else "EN"))
            self.register_properties(self._props)
        except Exception:
            pass

    def _on_mode_file(self, *_):
        m = core.read_mode()
        if m != self.s.mode:
            r = self.s.set_mode(m)
            if r.commit:
                self.commit_text(IBus.Text.new_from_string(r.commit))
            self._show()
            self._refresh_props()

    # ---- IBus callbacks
    def do_process_key_event(self, keyval, keycode, state):
        try:
            res = self.s.handle(keyval, keycode, state)
            if self.debug:
                dlog("keyval=0x%x keycode=%d state=0x%x mode=%s -> handled=%s commit=%r preedit=%r" % (
                    keyval, keycode, state, self.s.mode, res.handled, res.commit, self.s.preedit))
            return self._apply(res)
        except Exception as ex:                  # ইঞ্জিনের ভুলে যেন কীবোর্ড আটকে না যায়
            sys.stderr.write("bijoy: %r\n" % (ex,))
            self.s.e.clear()
            return False

    def do_property_activate(self, name, state):
        if name in ("mode-bn", "mode-en"):
            r = self.s.set_mode("bn" if name == "mode-bn" else "en")
            core.write_mode(self.s.mode)
            if r.commit:
                self.commit_text(IBus.Text.new_from_string(r.commit))
            self._show()
            self._refresh_props()

    def do_focus_in(self):
        self.s.mode = core.read_mode()
        self._refresh_props()

    def _flush_all(self):
        r = self.s.set_mode(self.s.mode)
        if r.commit:
            self.commit_text(IBus.Text.new_from_string(r.commit))
        self.hide_preedit_text()

    def do_focus_out(self):
        self._flush_all()

    def do_reset(self):
        self._flush_all()

    def do_enable(self):
        self._refresh_props()

    def do_disable(self):
        self._flush_all()


class App:
    def __init__(self, exec_by_ibus):
        IBus.init()
        self.bus = IBus.Bus()
        self.bus.connect("disconnected", lambda b: IBus.quit())
        self.factory = IBus.Factory.new(self.bus.get_connection())
        self.factory.add_engine("bijoy", GObject.type_from_name("BijoyEngine"))
        if exec_by_ibus:
            self.bus.request_name("org.freedesktop.IBus.Bijoy", 0)
        else:                                    # হাতে চালালে (ডিবাগ)
            comp = IBus.Component.new("org.freedesktop.IBus.Bijoy", "Bijoy Bangla", "2.0", "MIT", "-", "", "", "bijoy")
            comp.add_engine(IBus.EngineDesc.new("bijoy", "Bijoy Bangla", "Bijoy layout", "bn", "MIT", "-", "", "us"))
            self.bus.register_component(comp)

    def run(self):
        IBus.main()


if __name__ == "__main__":
    App("--ibus" in sys.argv).run()
