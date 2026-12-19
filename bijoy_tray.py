#!/usr/bin/env python3
"""bijoy_tray.py - বিজয় বাংলা: সিস্টেম-ট্রে আইকন + কীবোর্ড লেআউট ভিউয়ার

আইকনে ক্লিক/অ্যাপ মেনু থেকে চালালে:  ইনপুট মেথড চালু হয়, ট্রেতে বাংলা/EN আইকন দেখায়।
  bijoy_tray.py              ট্রে চালু + ইনপুট সক্রিয় + লেআউট ভিউয়ার দেখায় (ডেস্কটপ আইকন থেকে)
  bijoy_tray.py --background  শুধু ট্রে (অটোস্টার্টের জন্য)
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gio, GLib   # noqa: E402

Indicator = None
for _ns in ("AyatanaAppIndicator3", "AppIndicator3"):
    try:
        gi.require_version(_ns, "0.1")
        Indicator = __import__("importlib").import_module("gi.repository." + _ns)
        break
    except (ValueError, ImportError):
        continue

import bijoy_core as core   # noqa: E402

ICON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
APP_ID = "io.github.bijoy.Linux"


def ibus(*args):
    try:
        return subprocess.run(["ibus", *args], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def activate_engine():
    """IBus-এ 'bijoy' ইঞ্জিন সক্রিয় করে (না থাকলে ibus-daemon চালায়)।"""
    if not ibus("address"):
        try:
            subprocess.Popen(["ibus-daemon", "-drx"])
        except Exception:
            pass
        GLib.usleep(800000)
    ibus("engine", "bijoy")


def key_label(v):
    if v == core.REPH:
        return "র্"
    if v[0] in core.SIGNS or v.startswith("্"):
        return "\u25cc" + v           # ◌ দিয়ে কার/ফলা দেখানো
    return v


class LayoutWindow(Gtk.Window):
    """ছবির মতো বিজয় লেআউট: প্রতি কী-তে উপরে Shift, নিচে স্বাভাবিক বাংলা অক্ষর।"""

    def __init__(self):
        super().__init__(title="বিজয় কীবোর্ড লেআউট")
        self.set_default_size(980, 360)
        self.set_icon_name("bijoy-linux")
        css = Gtk.CssProvider()
        css.load_from_data(b"""
            .key { background: #f3efdc; border: 1px solid #8a8a7a; border-radius: 6px; padding: 2px 4px; }
            .key label { color: #111; }
            .key label.top { font-size: 18px; color: #b00020; }
            .key label.bot { font-size: 20px; font-weight: bold; }
            .key label.en { font-size: 10px; color: #555; }
        """)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        grid = Gtk.Grid(row_spacing=6, column_spacing=6, margin=14)
        offsets = [0, 1, 2, 3]
        for r, row in enumerate(core.ROWS):
            for c, k in enumerate(row):
                shift_key = k.upper() if k.isalpha() else core.SH.get(k, k)
                n = core.N.get(k, k)
                s = core.S.get(shift_key, shift_key)
                box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                box.get_style_context().add_class("key")
                box.set_size_request(60, 62)
                lt = Gtk.Label(label=key_label(s)); lt.get_style_context().add_class("top")
                lb = Gtk.Label(label=key_label(n)); lb.get_style_context().add_class("bot")
                le = Gtk.Label(label=k.upper() if k.isalpha() else k); le.get_style_context().add_class("en")
                for w in (lt, lb, le):
                    box.pack_start(w, True, True, 0)
                grid.attach(box, c * 2 + offsets[r], r, 2, 1)
        note = Gtk.Label(label="লাল = Shift সহ | কালো = স্বাভাবিক | স্বরবর্ণ: g + কার-কী (যেমন ঈ = g + Shift+D)"
                               " | রেফ = ব্যঞ্জনের পরে Shift+A | F9 = বাংলা/English", margin=8)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.pack_start(grid, True, True, 0)
        outer.pack_start(note, False, False, 0)
        self.add(outer)
        self.connect("delete-event", lambda w, e: w.hide() or True)


class Tray(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.ind = None
        self.win = None
        self.item_toggle = None
        self.started = False

    def do_command_line(self, cl):
        args = cl.get_arguments()[1:]
        if not self.started:
            self.started = True
            self.hold()
            self.build_tray()
            activate_engine()
            core.write_mode("bn")
            self.refresh()
            self.watch()
        if "--background" not in args:
            self.show_layout()
        return 0

    # ---- UI
    def build_tray(self):
        menu = Gtk.Menu()
        self.item_toggle = Gtk.MenuItem(label="")
        self.item_toggle.connect("activate", lambda *_: self.toggle())
        menu.append(self.item_toggle)
        for label, fn in (("বাংলা (বিজয়)", lambda *_: self.set_mode("bn")),
                          ("English", lambda *_: self.set_mode("en")),
                          (None, None),
                          ("কীবোর্ড লেআউট দেখুন", lambda *_: self.show_layout()),
                          ("ইনপুট মেথড আবার সক্রিয় করুন", lambda *_: activate_engine()),
                          (None, None),
                          ("বন্ধ করুন", lambda *_: self.quit())):
            if label is None:
                menu.append(Gtk.SeparatorMenuItem())
            else:
                it = Gtk.MenuItem(label=label); it.connect("activate", fn); menu.append(it)
        menu.show_all()
        if Indicator:
            self.ind = Indicator.Indicator.new("bijoy-linux", "bijoy-bn", Indicator.IndicatorCategory.APPLICATION_STATUS)
            self.ind.set_icon_theme_path(ICON_DIR)
            self.ind.set_status(Indicator.IndicatorStatus.ACTIVE)
            self.ind.set_menu(menu)
            self.ind.set_secondary_activate_target(self.item_toggle)
        else:                                       # AppIndicator না থাকলে পুরোনো StatusIcon
            self.si = Gtk.StatusIcon()
            self.si.set_from_file(os.path.join(ICON_DIR, "bijoy-bn.svg"))
            self.si.connect("activate", lambda *_: self.toggle())
            self.si.connect("popup-menu", lambda i, b, t: menu.popup(None, None, None, None, b, t))

    def show_layout(self):
        if self.win is None:
            self.win = LayoutWindow()
        self.win.show_all()
        self.win.present()

    # ---- মোড
    def refresh(self):
        m = core.read_mode()
        self.item_toggle.set_label("বর্তমান: বাংলা  →  English (F9)" if m == "bn" else "বর্তমান: English  →  বাংলা (F9)")
        name = "bijoy-bn" if m == "bn" else "bijoy-en"
        if self.ind:
            self.ind.set_icon_full(name, "Bijoy " + m)
        elif hasattr(self, "si"):
            self.si.set_from_file(os.path.join(ICON_DIR, name + ".svg"))

    def set_mode(self, m):
        if m == "bn":
            activate_engine()
        core.write_mode(m)
        self.refresh()

    def toggle(self):
        self.set_mode("en" if core.read_mode() == "bn" else "bn")

    def watch(self):
        try:
            self.mon = Gio.File.new_for_path(core.mode_file()).monitor_file(Gio.FileMonitorFlags.NONE, None)
            self.mon.connect("changed", lambda *_: self.refresh())
        except Exception:
            GLib.timeout_add_seconds(1, lambda: (self.refresh(), True)[1])


if __name__ == "__main__":
    sys.exit(Tray().run(sys.argv))
