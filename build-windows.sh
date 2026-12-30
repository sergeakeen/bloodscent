#!/bin/sh
# Builds bloodscent.exe and bloodscent-window.exe on Linux: Blood emits code for Windows, Clang
# compiles it, Zig links it. Needs Blood 0.0.26, BLOOD_CC (Clang 16 or newer) and ZIG (Zig 0.17).
# Compiled code is kept in ~/.cache/bloodscent-windows, so only what changed is compiled again.
set -eu
cd "$(dirname "$0")"
: "${BLOOD_CC:=clang}" "${ZIG:=zig}"
export BLOOD_CC ZIG CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/bloodscent-windows"
mkdir -p "$CACHE"
export W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; mkdir "$W/cli" "$W/window"

blood build bloodscent.main --target windows-x64 --emit ir -o "$W/cli/ir" & CLI=$!
blood build bloodscent.window.main --target windows-x64 --emit ir -o "$W/window/ir"
wait $CLI

# Blood reads the Unicode command line only when main gets the C runtime's own argument table. Zig's
# startup code passes a copy, which would turn every non-ASCII word and file name into "?".
# So our main starts Blood's with the original table.
cat > "$W/glue.c" <<'EOF'
int _fltused = 0x9875;
char ***__p___argv(void);
int blood_main(int argc, char **argv, char **envp);
int main(int argc, char **argv, char **envp) { (void)argv; return blood_main(argc, *__p___argv(), envp); }
EOF
for p in cli window; do
    grep -q '^define i32 @main(' "$W/$p"/ir/*-entry.ll
    sed -i 's/^define i32 @main(/define i32 @blood_main(/' "$W/$p"/ir/*-entry.ll
    mkdir "$W/$p/obj"
done

# The window library's C code is compiled by Zig, which has the Windows headers.
export CFLAGS="-target x86_64-windows-gnu -O2 -g0 -std=c23 -DWIN32_LEAN_AND_MEAN -DNOMINMAX -DUNICODE -D_UNICODE -DCOBJMACROS -march=x86_64_v3 -w"
export NATIVE=$(cd "$W/window/ir" && find native -type f | LC_ALL=C sort | xargs -r sha256sum | sha256sum)
export FLAGS=$(sed -n 's/^cflags: //p' "$W/cli/ir/MANIFEST.txt")
export TOOLS="$("$BLOOD_CC" --version | head -1) $("$ZIG" version)"
cat > "$W/one.sh" <<'EOF'
set -eu
p=${1%%/*}; f=${1#*/ir/}; obj="$W/$p/obj/$(echo "$f" | tr / _).obj"
case $f in
*.ll) key=$( { cat "$W/$1"; echo "$FLAGS $TOOLS"; } | sha256sum | cut -c1-64) ;;
*) key=$(echo "$f $NATIVE $CFLAGS $TOOLS" | sha256sum | cut -c1-64) ;;
esac
if [ -s "$CACHE/$key" ]; then touch "$CACHE/$key"; cp "$CACHE/$key" "$obj"; exit; fi
cd "$W/$p/ir"
case $f in
*.ll) "$BLOOD_CC" -c $FLAGS "$f" -o "$obj" ;;
*) d=${f%/*}; r=${d%/*}; "$ZIG" cc -c $CFLAGS -I"$r" -I"$r/win" -I"$r/mac" "$f" -o "$obj" ;;
esac
cp "$obj" "$CACHE/$key.$$"; mv "$CACHE/$key.$$" "$CACHE/$key"
EOF
(cd "$W" && { sed -n 's#^native-src: \([^ ]*\).*#window/ir/\1#p' window/ir/MANIFEST.txt; ls -S cli/ir/*.ll window/ir/*.ll; }) | xargs -P "$(nproc)" -n1 sh "$W/one.sh"
find "$CACHE" -type f -mtime +30 -delete

# Three functions that Zig's Windows libraries leave out.
printf 'LIBRARY api-ms-win-core-synch-l1-2-0.dll\nEXPORTS\nWaitOnAddress\nWakeByAddressAll\nWakeByAddressSingle\n' > "$W/synch.def"
"$ZIG" dlltool -m i386:x86-64 -d "$W/synch.def" -l "$W/synch.lib"
# blood0.res holds the manifest: UTF-8, long paths and sharp text on scaled screens. It also names the
# program "blood0", which Task Manager would show, so that part (type 16) is replaced by ours.
VERSION=$(sed -n 's/^ *version: "\(.*\)"/\1/p' package.blood | head -1)
name_it() {
    cat > "$W/$1.rc" <<EOF
1 VERSIONINFO
FILEVERSION $(echo "$VERSION" | tr . ,),0
PRODUCTVERSION $(echo "$VERSION" | tr . ,),0
FILEOS 0x40004
FILETYPE 1
{
  BLOCK "StringFileInfo" { BLOCK "040904B0" {
    VALUE "FileDescription", "$2"
    VALUE "ProductName", "bloodscent"
    VALUE "OriginalFilename", "$3"
    VALUE "FileVersion", "$VERSION"
    VALUE "ProductVersion", "$VERSION"
  } }
  BLOCK "VarFileInfo" { VALUE "Translation", 0x409, 1200 }
}
EOF
    "$ZIG" rc /:no-preprocess "$W/$1.rc" "$W/$1-name.res"
    python3 -I - "$W/$1/ir/blood0.res" "$W/$1.res" <<'EOF'
import struct, sys
b = open(sys.argv[1], 'rb').read(); out = b''; at = 0
while at < len(b):
    data, head = struct.unpack_from('<II', b, at); end = (at + head + data + 3) & ~3
    if b[at + 8:at + 12] != struct.pack('<HH', 0xFFFF, 16): out += b[at:end]
    at = end
open(sys.argv[2], 'wb').write(out)
EOF
}
name_it cli "bloodscent (command line)" bloodscent.exe
name_it window bloodscent bloodscent-window.exe
link() { p=$1 out=$2; shift 2; "$ZIG" cc -target x86_64-windows-gnu -s -Wl,--stack,8388608 "$W/$p"/obj/*.obj "$W/glue.c" "$W/$p.res" "$W/$p-name.res" "$W/synch.lib" "$@" -lws2_32 -lbcrypt -lntdll -o "$out"; }
link cli bloodscent.exe
# dwmapi goes before dcomp: both offer DwmFlush, but dcomp.dll has it only on some versions of Windows.
link window bloodscent-window.exe -Wl,--subsystem,windows -ld3d12 -ldxgi -ldwrite -ldwmapi -ldcomp -limm32 -lshell32 -lshlwapi -lole32 -loleaut32 -ldxguid -luuid -luser32 -lgdi32
ls -l bloodscent.exe bloodscent-window.exe
