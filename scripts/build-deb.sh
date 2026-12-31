#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
version=$(awk '/^Version:/ {print $2}' package/DEBIAN/control)
name=$(awk '/^Package:/ {print $2}' package/DEBIAN/control)
arch=$(awk '/^Architecture:/ {print $2}' package/DEBIAN/control)
[ -n "$version" ] && [ -n "$name" ] && [ -n "$arch" ]
mkdir -p dist
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
cp -a package/. "$tmp/"
find "$tmp" -type d -name __pycache__ -exec rm -rf {} +
find "$tmp" -type f -name '*.pyc' -delete
chmod 755 "$tmp/DEBIAN/postinst" "$tmp/DEBIAN/prerm" "$tmp/DEBIAN/postrm" "$tmp/usr/bin/dv0-mirror-qwerty"
dpkg-deb --root-owner-group --build "$tmp" "dist/${name}_${version}_${arch}.deb"
(cd dist && sha256sum "${name}_${version}_${arch}.deb" > SHA256SUMS)
