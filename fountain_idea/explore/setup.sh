#!/usr/bin/env bash
# Builds what the explore scripts need into explore/vendor (macOS or Linux): stock Codec2, and UberSDR's IQ recorder.
# Needs git, cmake, a C compiler and uv. Go comes from a temporary uv environment; nothing is installed system-wide.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p vendor; cd vendor
fetch() { [ -d "$1" ] || { git init -q "$1"; git -C "$1" fetch -q --depth 1 "$2" "$3"; git -C "$1" checkout -q FETCH_HEAD; }; }
fetch codec2 https://github.com/drowe67/codec2 e39d3f90b64ab2273fc292034e23a773ad026355
fetch ubersdr https://github.com/madpsy/ka9q_ubersdr 7aecf5a2a0417c1ba69e0bc9b8ca5693760ac499
# /usr/bin/cc on purpose: a CC variable naming a compiler that isn't installed makes cmake fail
CC=/usr/bin/cc CXX=/usr/bin/c++ cmake -S codec2 -B codec2/b -DCMAKE_BUILD_TYPE=Release -DHF_DATA=ON > /dev/null
cmake --build codec2/b --target codec2 -j 4 > /dev/null 2>&1
ls codec2/b/src/libcodec2.dylib codec2/b/src/libcodec2.so 2>/dev/null || true
(cd ubersdr/clients/iq-recorder && uvx --from go-bin go build -o "$OLDPWD/iq-recorder" .)
ls iq-recorder
