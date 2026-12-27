#!/bin/bash
# Text compression for our modem: get the sample contacts, page texts, training text and JS8Call's word table into raw/ (git-ignored: other people's text).
#   ./get.sh && uv run data.py && uv run corpus.py && uv run stations.py && uv run examples.py && uv run train.py && uv run check.py && uv run test.py       then, to compare: uv run classic.py; uv run lm.py (AI models, several minutes)
cd "$(dirname "$0")" && mkdir -p raw/pages raw/se raw/corpus/k7mem raw/stations && cd raw || exit 1
get() { curl -sfL -m 120 -A "Mozilla/5.0" -o "$1" "$2" || echo "failed: $2"; }
get q1.html https://morsecode.world/qso-formats.html
get q3.pdf https://www.darc.de/fileadmin/filemounts/distrikte/s/ortsverbaende/01/Ausbildung/qso-texte.pdf
get q4.htm https://qsl.net/w8rit/how_to_make_a_cw_contact.htm
get q6.php https://www.electronics-notes.com/articles/ham_radio/qso/morse-cw-ham-contact.php
get q7.pdf "https://qsl.net/sp9hzx/pdf/A%20BASIC%20CW%20OPERATING%20MANUAL.pdf"
get q21.pdf https://morsecode.ninja/files/Sample-Rag-Chew-QSO-v10.pdf
get q23.html http://thebaconstation.com/digital-mode-psk31-102.html
get q27.pdf https://js8call-improved.github.io/downloads/JS8Call_User_Guide.pdf
get q33.html http://lidscw.org/resources/cq-qso-template
get jsc_map_main.cpp https://raw.githubusercontent.com/js8call/js8call/main/jsc_map.cpp
get index.html https://www.arrl.org/18-wpm-code-archive
grep -oh 'href="[^"]*/2[56][0-9]*_18.txt"' index.html | sed 's/href="//;s/"//;s#^https:///#/#' | sort -u | while read -r u; do get "pages/$(basename "$u")" "https://www.arrl.org$u"; done
get ham.7z https://archive.org/download/stackexchange_20251231/stackexchange_20251231/ham.stackexchange.com.7z && bsdtar -xf ham.7z -C se Posts.xml Comments.xml      # Stack Exchange text is CC BY-SA
# practice contacts, simulated: 200 from IW5EDI, a longer file from N1EA that mostly repeats them, 120 from K7MEM
for f in MORSE1 MORSE2; do get corpus/$f.txt https://www.iw5edi.com/wp-content/uploads/2016/03/$f.txt; done; get corpus/master_qso_format.txt https://qsl.net/n1ea/master_qso_format.txt
for w in 05 07 09 11 13 15 17 19 21 23 25 27; do for q in 0 1 2 3 4 5 6 7 8 9; do get corpus/k7mem/${w}WPM_0$q.html https://k7mem.com/Morse_Code_Tests/${w}WPM_0$q.html; done; done
get stations/c.zip https://download.geonames.org/export/dump/cities5000.zip && bsdtar -xf stations/c.zip -C stations      # town names and places, CC BY 4.0
for f in *.pdf; do pdftotext -layout "$f" "$f.txt"; done
uv run python -I ../text.py q1.html q4.htm q6.php q23.html q33.html
