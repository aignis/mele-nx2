#!/bin/sh
# Extract /opt/devkitpro from docker.io/devkitpro/devkita64:<tag> without Docker:
# fetch the manifest and layer blobs from the registry and untar them in order.
# Usage: sh fetch_image.sh <tag> <workdir>
set -eu
TAG="${1:-20260219}"
WORK="${2:-/opt/me1-dkp-work}"
REPO=devkitpro/devkita64
mkdir -p "$WORK/blobs" "$WORK/rootfs"
cd "$WORK"
TOKEN=$(curl -fsS "https://auth.docker.io/token?service=registry.docker.io&scope=repository:$REPO:pull" | python3 -c 'import json,sys;print(json.load(sys.stdin)["token"])')
ACCEPT="application/vnd.oci.image.index.v1+json,application/vnd.docker.distribution.manifest.list.v2+json,application/vnd.docker.distribution.manifest.v2+json,application/vnd.oci.image.manifest.v1+json"
curl -fsSL -H "Authorization: Bearer $TOKEN" -H "Accept: $ACCEPT" "https://registry-1.docker.io/v2/$REPO/manifests/$TAG" -o top.json
# multi-arch index -> pick linux/amd64
DIGEST=$(python3 - <<'PY'
import json
d = json.load(open("top.json"))
if "manifests" in d:
    for m in d["manifests"]:
        p = m.get("platform", {})
        if p.get("os") == "linux" and p.get("architecture") == "amd64":
            print(m["digest"]); break
else:
    print("")
PY
)
if [ -n "$DIGEST" ]; then
  curl -fsSL -H "Authorization: Bearer $TOKEN" -H "Accept: $ACCEPT" "https://registry-1.docker.io/v2/$REPO/manifests/$DIGEST" -o manifest.json
else
  cp top.json manifest.json
fi
python3 -c 'import json;[print(l["digest"], l.get("size",0)) for l in json.load(open("manifest.json"))["layers"]]' > layers.txt
echo "layers:"; cat layers.txt
while read -r dg sz; do
  f="blobs/${dg#sha256:}"
  if [ ! -s "$f" ]; then
    echo "fetch $dg ($sz bytes)"
    curl -fsSL -H "Authorization: Bearer $TOKEN" "https://registry-1.docker.io/v2/$REPO/blobs/$dg" -o "$f"
  fi
  echo "$(echo "$dg" | cut -d: -f2)  $f" | sha256sum -c - >/dev/null
  # only what we need: /opt/devkitpro
  tar -xzf "$f" -C rootfs --wildcards 'opt/devkitpro/*' 2>/dev/null || true
done < layers.txt
du -sh rootfs/opt/devkitpro
ls rootfs/opt/devkitpro
