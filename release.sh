#!/usr/bin/env bash
# Builds the package of every area in areas.txt and publishes them together as the release of this month.
# Does nothing if there already is one, so it can run every day and makes up for days on which it failed.
# Usage: ./release.sh
# Needs macOS, gh, jq, osmium-tool and Python.
set -Eeuo pipefail
cd "$(dirname "$0")"

extracts="$HOME/Library/Application Support/slopscanner-maps"
version=$(date +%Y-%m)

warn() {
  osascript -e 'display notification "Mehr steht in ~/Library/Logs/slopscanner-maps.log" with title "Kartenpakete nicht gebaut"'
}

# A new environment every time still works after Homebrew has replaced Python.
prepare_python() {
  python3 -m venv "$work/python"
  export PATH="$work/python/bin:$PATH"
  pip install --quiet --disable-pip-version-check --requirement requirements.txt
}

trap warn ERR
released=$(gh release list --json tagName --jq '.[].tagName')
if grep --quiet --line-regexp "$version" <<< "$released"; then exit; fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

prepare_python
./download.sh "$extracts" "$work/sources"
mkdir "$work/packages"
while read -r area; do
  ./package.sh "$work/sources" "$area" "$work/packages/$area.zip"
done < areas.txt
gh release create "$version" "$work"/packages/*.zip --target "$(git rev-parse HEAD)" --title "$version" --notes-file release-notes.md
