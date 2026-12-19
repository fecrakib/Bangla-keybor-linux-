# বিজয় বাংলা কীবোর্ড – লিনাক্স (IBus)

বিজয় কীবোর্ড লেআউটে (**বিজয় নির্দেশিকা ২০২৫**) ইউনিকোড বাংলা টাইপ। IBus ইনপুট মেথড, তাই **ব্রাউজার, LibreOffice,
টার্মিনাল, চ্যাট – সব অ্যাপে** কাজ করে। ট্রে আইকন দিয়ে বাংলা/English বদলানো যায়, আর **F9** চাপলেও।

## ইনস্টল (বন্ধুও একইভাবে পারবে)
```bash
git clone https://github.com/<আপনার-ইউজারনেম>/bijoy-linux.git
cd bijoy-linux
./install.sh
```
Ubuntu/Debian/Mint, Fedora, Arch, openSUSE-তে স্বয়ংক্রিয়ভাবে প্যাকেজ নেয়। `sudo` দিয়ে চালাবেন না – দরকারে নিজেই পাসওয়ার্ড চাইবে।
শেষে একবার লগআউট করে লগইন করুন (প্রথমবার)।

আনইনস্টল: `./uninstall.sh`

## চালু করা ও ব্যবহার
1. অ্যাপ মেনুতে **"বিজয় বাংলা"** আইকনে ক্লিক করুন (বা টার্মিনালে `bijoy-linux`)।
   ট্রেতে সবুজ **"বা"** আইকন আসে, বিজয় লেআউটের ছবিও খোলে। লগইনে নিজে নিজেই ট্রে চালু হয় (অটোস্টার্ট)।
2. যেকোনো অ্যাপে (ব্রাউজার, LibreOffice Writer...) কার্সার রেখে বিজয়ে টাইপ করুন।
3. **F9** = বাংলা ⇄ English (আইকন সবুজ "বা" ⇄ ধূসর "EN")। ট্রে আইকনে ক্লিক করে মেনু থেকেও বদলানো যায়।
4. GNOME-এ উপরের বারের ইনপুট সোর্স মেনু / `Super+Space` থেকেও **Bijoy Bangla** বাছা যায়।

F9 বদলাতে `~/.config/bijoy-linux/config.json`:
```json
{"toggle_key": "F8"}
```
(পরের লগইন বা `ibus restart`-এ কার্যকর)

### LibreOffice / Word ফাইল
GNOME-এ LibreOffice স্বাভাবিকভাবেই IBus ব্যবহার করে। KDE/XFCE-তে `install.sh` পরিবেশ-চলক বসায় (`GTK_IM_MODULE`, `QT_IM_MODULE`,
`XMODIFIERS`); লগআউট-লগইনের পর কাজ করবে। `.docx` খুলে সরাসরি বাংলা টাইপ করা যাবে; ফন্ট হিসেবে Noto Sans Bengali / Kalpurush ইত্যাদি
ইউনিকোড ফন্ট নিন (SutonnyMJ নয়, ওটা ANSI ফন্ট)।

## বিজয় নিয়ম (নির্দেশিকা অনুযায়ী)
| কী চাই | কীভাবে |
|---|---|
| অ, ও | `Shift+F`, `X` (সরাসরি) |
| আ ই ঈ উ ঊ ঋ এ ঐ ঔ | আগে **g** (হসন্ত), তারপর কার-কী: `g f` = আ, `g d` = ই, `g Shift+D` = ঈ, `g s` = উ, `g Shift+S` = ঊ, `g a` = ঋ, `g c` = এ, `g Shift+C` = ঐ, `g Shift+X` = ঔ |
| ি ে ৈ | ব্যঞ্জনের **আগে** টাইপ করুন (`d` তারপর `j` = কি) |
| ো, ৌ | `c` + ব্যঞ্জন + `f` / `Shift+X` |
| যুক্তাক্ষর | প্রথম বর্ণ, **g**, দ্বিতীয় বর্ণ: ক্ষ = `j g Shift+N`, জ্ঞ = `u g Shift+I` |
| র-ফলা / য-ফলা | `z` / `Shift+Z` (র + `Shift+Z` = র‍্য) |
| রেফ (র্) | ব্যঞ্জনের পরে `Shift+A` (ধর্ম = `Shift+L` `m` `Shift+A`) |
| ং ঃ ঁ ৎ ড় ঢ় য় | `Shift+Q`, `Shift+\`, `Shift+7`, `\`, `p`, `Shift+P`, `Shift+W` |
| ৳ । | `Shift+4`, `Shift+G` |

ট্রে মেনুর **"কীবোর্ড লেআউট দেখুন"** এ পুরো লেআউট দেখা যায়।

## কী ঠিক করা হয়েছে (পুরোনো ভার্সনের বাগ)
* **ঈ ঊ ঐ ঔ ও রেফ টাইপ হতো না** – কারণ: `Shift` চাপলেই ইঞ্জিন শব্দ কমিট করে `g`-এর অবস্থা ভুলে যেত। এখন শুধু Shift/Ctrl/Alt চাপলে কিছুই হয় না।
* CapsLock চালু থাকলে লেআউট উল্টে যেত – এখন CapsLock উপেক্ষা করা হয়।
* অন্য কীবোর্ড লেআউট (যেমন bn) চালু থাকলেও কী-কোড দিয়ে বিজয় কাজ করে।
* র + য-ফলা = র‍্য (ZWJ সহ), উদ্ধৃতিচিহ্ন (‘ ’ “ ”) নির্দেশিকা অনুযায়ী।
* আগের PySide6 ডেস্কটপ এডিটর `legacy/`-এ সরানো হয়েছে; দরকার নেই, তাই Qt ইনস্টল করতে হয় না।

## টেস্ট
```bash
python3 tests/test_core.py
```

## GitHub-এ তোলা ও শেয়ার
```bash
git init && git add . && git commit -m "Bijoy Linux IBus"
git branch -M main
git remote add origin https://github.com/<ইউজারনেম>/bijoy-linux.git
git push -u origin main
git tag v2.1.0 && git push origin v2.1.0     # Releases-এ .tar.gz হবে
```
বন্ধুকে শুধু বলুন: `git clone ... && cd bijoy-linux && ./install.sh`।

## সমস্যা হলে
* Bijoy তালিকায় নেই → লগআউট/লগইন, তারপর `ibus restart`।
* ট্রে আইকন দেখা যায় না (GNOME) → `AppIndicator` এক্সটেনশন চালু করুন (Ubuntu-তে `gnome-shell-extension-appindicator`)। F9 তবু কাজ করে।
* কিছু অ্যাপে কাজ না করলে: `echo $XDG_SESSION_TYPE` দেখে `ibus-daemon` চলছে কিনা দেখুন (`pgrep ibus-daemon`)।
* লগ: টার্মিনালে `python3 /opt/bijoy-linux/ibus_bijoy.py` চালালে ত্রুটি দেখা যাবে।

লাইসেন্স: MIT

## ডিবাগ (কোনো কী কাজ না করলে)
`~/.config/bijoy-linux/config.json`-এ `{"debug": true}` দিয়ে `ibus restart` করুন, কয়েকটা কী চাপুন, তারপর
`cat ~/.cache/bijoy-linux/debug.log` দেখুন। প্রথম লাইনে ইঞ্জিনের ভার্সন (`v2.1`) ও পাথ (`/opt/bijoy-linux/...`) থাকবে।
