#!/usr/bin/env bash
# বিজয় বাংলা (IBus) - আনইনস্টলার
set -u
echo "==> মুছে ফেলা হচ্ছে"
sudo rm -rf /opt/bijoy-linux /usr/share/ibus/component/bijoy.xml /usr/share/applications/bijoy-linux.desktop /usr/local/bin/bijoy-linux
for i in bijoy-linux bijoy-bn bijoy-en; do sudo rm -f "/usr/share/icons/hicolor/scalable/apps/$i.svg"; done
rm -f "$HOME/.config/autostart/bijoy-linux-tray.desktop" "$HOME/.config/environment.d/90-bijoy-ibus.conf"
pkill -f bijoy_tray.py 2>/dev/null || true
if command -v gsettings >/dev/null && gsettings list-schemas 2>/dev/null | grep -qx org.gnome.desktop.input-sources; then
  cur="$(gsettings get org.gnome.desktop.input-sources sources)"
  new="$(python3 - "$cur" <<'PY'
import ast, sys
lst = ast.literal_eval(sys.argv[1].replace("@a(ss) ", ""))
print(repr([x for x in lst if x != ("ibus", "bijoy")]))
PY
)"
  gsettings set org.gnome.desktop.input-sources sources "$new" || true
fi
ibus write-cache >/dev/null 2>&1 || true
ibus restart >/dev/null 2>&1 || true
echo "আনইনস্টল শেষ।"
