#!/bin/sh
# The public test files: the documentation of Linux 6.12, about 10,000 text files. Prints the folder.
set -eu
D="${1:-$HOME/.cache/bloodscent-bench}"; F=linux-6.12.tar.xz
mkdir -p "$D"; cd "$D"
[ -f $F ] || curl -fSo $F https://cdn.kernel.org/pub/linux/kernel/v6.x/$F
echo "b1a2562be56e42afb3f8489d4c2a7ac472ac23098f1ef1c1e40da601f54625eb  $F" | sha256sum -c - >&2
[ -d public ] || { mkdir public; tar -xJf $F -C public --strip-components=1 linux-6.12/Documentation; }
echo "$D/public"
