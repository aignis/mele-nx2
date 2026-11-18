#!/bin/sh
# Install the extracted devkitPro tree into /opt/devkitpro and add the [ounce] packages
# (libounce, ouncevk, libkaihen) from https://pkg.ouncebrew.org without pacman: download
# the repo db, verify each package's detached signature with the [ounce] key (fingerprint
# pinned as in ounce-devkit's install.sh) and its sha256 from the db, then unpack it.
set -eu
WORK=/opt/me1-dkp-work
REPO_URL=https://pkg.ouncebrew.org
FPR=DFEAE7FA965D1E6C0D41D4D75DB9FDBFA4A4DE29
PKGS="libounce ouncevk libkaihen"

if [ ! -d /opt/devkitpro/devkitA64 ]; then
  rm -rf /opt/devkitpro
  mv "$WORK/rootfs/opt/devkitpro" /opt/devkitpro
fi
command -v zstd >/dev/null || { apt-get update -qq || true; apt-get install -y -qq zstd >/dev/null; }

cd "$WORK"
mkdir -p ounce && cd ounce
curl -fsSL -o ounce.gpg "$REPO_URL/ounce.gpg"
export GNUPGHOME="$WORK/ounce/gnupg"; mkdir -p "$GNUPGHOME"; chmod 700 "$GNUPGHOME"
gpg -q --import ounce.gpg
gpg --with-colons --fingerprint | grep -q "fpr:::::::::$FPR:" || { echo "ounce key fingerprint mismatch"; exit 1; }
curl -fsSL -o ounce.db "$REPO_URL/ounce.db"
rm -rf db && mkdir db && tar -xf ounce.db -C db
for p in $PKGS; do
  d=$(ls -d db/"$p"-[0-9]* | head -1)
  file=$(awk '/^%FILENAME%/{getline;print;exit}' "$d/desc")
  sha=$(awk '/^%SHA256SUM%/{getline;print;exit}' "$d/desc")
  ver=$(awk '/^%VERSION%/{getline;print;exit}' "$d/desc")
  deps=$(awk '/^%DEPENDS%/{f=1;next} /^%/{f=0} f&&NF' "$d/desc" | tr '\n' ' ')
  echo "$p $ver -> $file (depends: $deps)"
  [ -s "$file" ] || curl -fsSL -o "$file" "$REPO_URL/$file"
  [ -s "$file.sig" ] || curl -fsSL -o "$file.sig" "$REPO_URL/$file.sig"
  echo "$sha  $file" | sha256sum -c - >/dev/null
  gpg -q --verify "$file.sig" "$file"
  tar --zstd -xf "$file" -C / --exclude=.PKGINFO --exclude=.BUILDINFO --exclude=.MTREE --exclude=.INSTALL
done
ls /opt/devkitpro/libounce /opt/devkitpro | head -40
ls /opt/devkitpro/switch2vars.sh /opt/devkitpro/libounce/switch2_rules
