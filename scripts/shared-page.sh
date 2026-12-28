#!/usr/bin/env bash
set -euo pipefail

root=${SHARED_PAGE_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}
version_file="$root/scripts/shared-page.version"
target="$root/static/reversi"
source_dirs=(js css images fonts)

usage() { echo 'usage: shared-page.sh sync <tag> | check' >&2; exit 2; }
[[ $# -ge 1 ]] || usage
command=$1
case "$command" in
  sync)
    [[ $# -eq 2 ]] || usage
    tag=$2
    [[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "invalid tag: $tag" >&2; exit 1; }
    ;;
  check)
    [[ $# -eq 1 ]] || usage
    ;;
  *) usage ;;
esac

temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
if [[ -n ${SHARED_PAGE_SOURCE:-} ]]; then
  source_root=$SHARED_PAGE_SOURCE
else
  if [[ $command == sync ]]; then source_tag=$tag
  else
    [[ -f $version_file ]] || { echo "missing $version_file" >&2; exit 1; }
    IFS= read -r source_tag < "$version_file" || true
    [[ $source_tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "invalid tag in $version_file" >&2; exit 1; }
  fi
  archive="$temp/source.tar.gz"
  curl -fsSL --retry 5 --retry-all-errors --max-time 60 "https://github.com/yuta-yoshinaga/reversigo/archive/refs/tags/$source_tag.tar.gz" -o "$archive"
  mkdir "$temp/archive"
  tar -xzf "$archive" -C "$temp/archive"
  source_root=$(find "$temp/archive" -mindepth 1 -maxdepth 1 -type d -print -quit)
fi

public="$source_root/public"
[[ -d $public ]] || { echo "missing source public/: $public" >&2; exit 1; }
for entry in "$public"/.[!.]* "$public"/..?* "$public"/*; do
  [[ -e $entry || -L $entry ]] || continue
  name=${entry##*/}
  if [[ $name != index.html && $name != manifest.json && ! " ${source_dirs[*]} " =~ " $name " ]]; then
    echo "unknown entry in source public/: $name" >&2
    exit 1
  fi
done
for name in "${source_dirs[@]}"; do
  [[ -d "$public/$name" ]] || { echo "missing source public/$name" >&2; exit 1; }
done
[[ -f "$public/index.html" ]] || { echo 'missing source public/index.html' >&2; exit 1; }
if [[ -e "$public/css/theme/fonts" || -L "$public/css/theme/fonts" ]]; then
  echo 'source public/css/theme/fonts already exists; cannot duplicate public/fonts there' >&2
  exit 1
fi

python3 -I - "$public/index.html" <<'PY'
import pathlib
import re
import sys

source_path = pathlib.Path(sys.argv[1])
source = source_path.read_text(encoding="utf-8")
css_source = re.findall(r'''\bhref\s*=\s*["']\./css/([^"']+)["']''', source)
js_source = re.findall(r'''\bsrc\s*=\s*["']\./js/([^"']+)["']''', source)
if not css_source or not js_source:
    raise SystemExit("source index.html must include css/ and js/ paths")
startup = [line.rstrip("\r\n") for line in source.splitlines(keepends=True)
           if line.rstrip("\r\n") == "        Reversi.start('#reversi');"]
if len(startup) != 1:
    raise SystemExit(f"expected exactly one shared page startup line, found {len(startup)}")
PY

stage="$temp/tree"
mkdir -p "$stage"
for name in "${source_dirs[@]}"; do cp -a "$public/$name" "$stage/$name"; done
mkdir -p "$stage/css/theme"
cp -a "$public/fonts" "$stage/css/theme/fonts"

if [[ $command == sync ]]; then
  mkdir -p "$(dirname "$target")"
  rm -rf "$target"
  mkdir -p "$target"
  cp -a "$stage/." "$target/"
  printf '%s\n' "$tag" > "$version_file"
else
  [[ -f $version_file ]] || { echo "missing $version_file" >&2; exit 1; }
  IFS= read -r tag < "$version_file" || true
  [[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "invalid tag in $version_file" >&2; exit 1; }
fi

if ! python3 -I - "$public/index.html" "$root/templates/reversi/index.html" <<'PY'
import pathlib, re, sys
s = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
t = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")
for kind, a, b in (("css", re.findall(r'''\bhref\s*=\s*["']\./css/([^"']+)["']''', s), re.findall(r'''\{\%\s*static\s+["']reversi/css/([^"']+)["']\s*\%\}''', t)),
                   ("js", re.findall(r'''\bsrc\s*=\s*["']\./js/([^"']+)["']''', s), re.findall(r'''\{\%\s*static\s+["']reversi/js/([^"']+)["']\s*\%\}''', t))):
    if a != b:
        print(f"{kind} paths differ (source / template); after sync update templates/reversi/index.html", file=sys.stderr)
        for i in range(max(len(a), len(b))):
            x = a[i] if i < len(a) else "<missing>"
            y = b[i] if i < len(b) else "<missing>"
            if x != y: print(f"  {i + 1}: {x} / {y}", file=sys.stderr)
        raise SystemExit(1)
PY
then
  exit 1
fi
status=0
ln -s "$stage" "$temp/expected"
if [[ -d $target ]]; then ln -s "$target" "$temp/actual"; else mkdir "$temp/empty-actual"; ln -s "$temp/empty-actual" "$temp/actual"; fi
if ! (cd "$temp" && diff -rq -- expected actual) >&2; then status=1; fi
if [[ $status -ne 0 ]]; then exit 1; fi
echo "static/reversi matches reversigo $tag"
