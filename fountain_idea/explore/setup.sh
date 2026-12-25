#!/usr/bin/env bash
# Builds what the explore scripts need into explore/vendor (macOS or Linux): stock Codec2, UberSDR's IQ
# recorder, and two Data2G receivers (0.6.2 and 1.0.0-beta4 use different signals on the air).
# Needs git, cmake, C and C++ compilers and uv. Go comes from a temporary uv environment; nothing is installed system-wide.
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
data2g() {
  fetch "data2g-$1" https://github.com/arodland/Data2G "$2"
  CC=/usr/bin/cc CXX=/usr/bin/c++ cmake -S "data2g-$1/native" -B "data2g-$1/b" -G "Unix Makefiles" -DDATA2G_BUILD_{PYMODULE,TESTS,HOST,GUI,RIG,QTAUDIO}=OFF > /dev/null
  cmake --build "data2g-$1/b" --target data2g-monitor -j 4 > /dev/null 2>&1
  # -P: otherwise explore/data2g.py hides the package of the same name
  PYTHONPATH="data2g-$1" uv run -q --no-project --with numpy --python 3.12 --with scipy python -P ../data2g_bursts.py "data2g-$1/bursts.npz"
  ls "data2g-$1/b/data2g-monitor" "data2g-$1/bursts.npz"
}
data2g 0.6 c85ea4e02ea1bdb1bd1a02658225249dbb2e66d2
data2g 1.0 ed910284f53592f286f74bbf2b9516fc6ce95e19
