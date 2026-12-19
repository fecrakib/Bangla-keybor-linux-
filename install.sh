#!/usr/bin/env bash
# বিজয় বাংলা (IBus) - ইনস্টলার।  ব্যবহার:  ./install.sh      (sudo দিয়ে চালাবেন না, দরকারে নিজেই পাসওয়ার্ড চাইবে)
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST=/opt/bijoy-linux
say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!! \033[0m%s\n' "$*"; }

if [ "$(id -u)" -eq 0 ]; then
  echo "sudo/root দিয়ে চালাবেন না। সাধারণ ইউজার হিসেবে চালান: ./install.sh"; exit 1
fi
command -v sudo >/dev/null || { echo "sudo লাগবে"; exit 1; }

# ---------- ১. প্যাকেজ
say "প্রয়োজনীয় প্যাকেজ ইনস্টল হচ্ছে"
if command -v apt-get >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y ibus python3 python3-gi gir1.2-ibus-1.0 gir1.2-gtk-3.0 fonts-noto-core
  sudo apt-get install -y gir1.2-ayatanaappindicator3-0.1 || sudo apt-get install -y gir1.2-appindicator3-0.1 \
    || warn "AppIndicator পাওয়া যায়নি; ট্রে আইকনের বদলে সাধারণ StatusIcon চলবে"
elif command -v dnf >/dev/null; then
  sudo dnf install -y ibus python3 python3-gobject gtk3 libayatana-appindicator-gtk3 google-noto-sans-bengali-fonts \
    || sudo dnf install -y ibus python3 python3-gobject gtk3 google-noto-sans-bengali-fonts
elif command -v pacman >/dev/null; then
  sudo pacman -S --needed --noconfirm ibus python python-gobject gtk3 libayatana-appindicator noto-fonts
elif command -v zypper >/dev/null; then
  sudo zypper install -y ibus python3 python3-gobject typelib-1_0-IBus-1_0 typelib-1_0-Gtk-3_0 noto-sans-bengali-fonts
else
  warn "অচেনা ডিস্ট্রো: নিজে ইনস্টল করুন -> ibus, python3-gi, IBus ও Gtk3 typelib, Bangla ফন্ট"
fi

# ---------- ২. ফাইল কপি
say "$DEST-এ ফাইল কপি হচ্ছে"
sudo rm -rf "$DEST"
sudo mkdir -p "$DEST/icons"
sudo install -m 644 "$SRC/bijoy_core.py" "$DEST/"
sudo install -m 755 "$SRC/ibus_bijoy.py" "$SRC/bijoy_tray.py" "$DEST/"
sudo install -m 644 "$SRC"/icons/*.svg "$DEST/icons/"
for i in bijoy-linux bijoy-bn bijoy-en; do
  sudo install -D -m 644 "$SRC/icons/$i.svg" "/usr/share/icons/hicolor/scalable/apps/$i.svg"
done
sudo gtk-update-icon-cache -q /usr/share/icons/hicolor 2>/dev/null || true
sudo ln -sf "$DEST/bijoy_tray.py" /usr/local/bin/bijoy-linux

# ---------- ৩. IBus component
say "IBus component রেজিস্টার হচ্ছে"
sudo mkdir -p /usr/share/ibus/component
sudo tee /usr/share/ibus/component/bijoy.xml >/dev/null <<XML
<?xml version="1.0" encoding="utf-8"?>
<component>
  <name>org.freedesktop.IBus.Bijoy</name>
  <description>Bijoy Bangla</description>
  <exec>/usr/bin/python3 $DEST/ibus_bijoy.py --ibus</exec>
  <version>2.0</version>
  <author>bijoy-linux</author>
  <license>MIT</license>
  <homepage>https://github.com</homepage>
  <textdomain>bijoy</textdomain>
  <engines>
    <engine>
      <name>bijoy</name>
      <language>bn</language>
      <license>MIT</license>
      <author>bijoy-linux</author>
      <icon>$DEST/icons/bijoy-linux.svg</icon>
      <layout>us</layout>
      <longname>Bijoy Bangla</longname>
      <description>Bijoy Bangla keyboard (Nirdeshika 2025)</description>
      <rank>5</rank>
      <symbol>বি</symbol>
    </engine>
  </engines>
</component>
XML

# ---------- ৪. অ্যাপ মেনু আইকন + অটোস্টার্ট
say "অ্যাপ লঞ্চার ও অটোস্টার্ট বসছে"
sudo tee /usr/share/applications/bijoy-linux.desktop >/dev/null <<DESK
[Desktop Entry]
Type=Application
Name=বিজয় বাংলা
Name[bn]=বিজয় বাংলা
Comment=Bijoy Bangla keyboard - ক্লিক করলে ট্রে আইকন ও বাংলা টাইপ চালু হয়
Exec=/usr/bin/python3 $DEST/bijoy_tray.py
Icon=bijoy-linux
Terminal=false
Categories=Utility;Accessibility;
Keywords=bangla;bijoy;keyboard;বাংলা;বিজয়;
DESK
mkdir -p "$HOME/.config/autostart"
cat > "$HOME/.config/autostart/bijoy-linux-tray.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Bijoy Bangla tray
Exec=/usr/bin/python3 $DEST/bijoy_tray.py --background
Icon=bijoy-linux
X-GNOME-Autostart-enabled=true
DESK
sudo update-desktop-database -q 2>/dev/null || true

# ---------- ৫. ইনপুট সোর্স / পরিবেশ
DESKTOP="${XDG_CURRENT_DESKTOP:-}"
if command -v gsettings >/dev/null && gsettings list-schemas 2>/dev/null | grep -qx org.gnome.desktop.input-sources; then
  say "GNOME ইনপুট সোর্সে Bijoy যোগ হচ্ছে"
  cur="$(gsettings get org.gnome.desktop.input-sources sources)"
  new="$(python3 - "$cur" <<'PY'
import ast, sys
s = sys.argv[1].replace("@a(ss) ", "")
lst = ast.literal_eval(s)
if ("ibus", "bijoy") not in lst:
    lst.append(("ibus", "bijoy"))
print(repr(lst))
PY
)"
  gsettings set org.gnome.desktop.input-sources sources "$new" || warn "নিজে Settings > Keyboard থেকে যোগ করুন"
fi
case "$DESKTOP" in
  *GNOME*|*Unity*) ;;
  *)
    say "GNOME নয়, তাই IBus পরিবেশ-চলক সেট হচ্ছে (লগআউট/লগইন লাগবে)"
    mkdir -p "$HOME/.config/environment.d"
    printf 'GTK_IM_MODULE=ibus\nQT_IM_MODULE=ibus\nXMODIFIERS=@im=ibus\n' > "$HOME/.config/environment.d/90-bijoy-ibus.conf"
    command -v im-config >/dev/null && im-config -n ibus || true
    ;;
esac

# ---------- ৬. IBus রিস্টার্ট
say "IBus রিস্টার্ট হচ্ছে"
ibus write-cache >/dev/null 2>&1 || true
ibus restart >/dev/null 2>&1 || (ibus-daemon -drx >/dev/null 2>&1 || true)

cat <<'MSG'

ইনস্টল শেষ।

চালু করতে:  অ্যাপ মেনুতে "বিজয় বাংলা" আইকনে ক্লিক করুন  (বা টার্মিনালে: bijoy-linux)
  - ট্রেতে সবুজ "বা" আইকন আসবে; ক্লিক করে বাংলা/English বদলান, লেআউট দেখুন
  - যেকোনো অ্যাপে (ব্রাউজার, LibreOffice) F9 = বাংলা <-> English
  - GNOME: উপরের বারের ইনপুট সোর্স থেকেও "Bijoy Bangla" বাছা যায় (Super+Space)

যদি Bijoy না দেখা যায়: একবার লগআউট করে লগইন করুন।
MSG
