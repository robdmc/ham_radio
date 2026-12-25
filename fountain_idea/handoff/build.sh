#!/usr/bin/env bash
# Builds stock Codec2 and the six-carrier variant side by side: build/stock, build/six
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p build; COMMIT=e39d3f90b64ab2273fc292034e23a773ad026355
if [ ! -d build/stock ]; then git init -q build/stock; git -C build/stock fetch -q --depth 1 https://github.com/drowe67/codec2 $COMMIT; git -C build/stock checkout -q FETCH_HEAD; fi
if [ ! -d build/six ]; then cp -r build/stock build/six; patch -d build/six -p1 < six/six-carrier-datac3.patch; fi
for d in stock six; do cmake -S build/$d -B build/$d/b -DCMAKE_BUILD_TYPE=Release -DHF_DATA=ON > /dev/null; cmake --build build/$d/b --target codec2 -j; ls build/$d/b/src/libcodec2.so; done
