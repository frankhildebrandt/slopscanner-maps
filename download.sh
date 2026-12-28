#!/usr/bin/env bash
# Brings every extract in sources.txt up to date and copies what the packages need of them to another folder.
# Usage: ./download.sh <extracts> <sources>
# Keep the folder with the extracts: only the first run loads them completely, all others load just the changes.
# Needs jq, osmium-tool and the Python packages in requirements.txt.
set -euo pipefail

extracts=$1
sources=$2

# The file gets its name only when it is complete, so a broken download is never taken for an extract.
download() {
  curl --fail --silent --show-error --location --retry 5 --retry-all-errors --output "$2.part" "$1"
  mv "$2.part" "$2"
}

# The server keeps the changes of about four months, and pyosmium-up-to-date refuses files older than three.
remove_outdated() {
  find "$extracts" -name '*.osm.pbf' -mtime +85 -delete
}

update() {
  if [[ -f $2 ]]; then
    pyosmium-up-to-date "$2"
  else
    download "$1" "$2"
  fi
}

mkdir -p "$extracts" "$sources"
remove_outdated
download https://download.geofabrik.de/index-v1.json "$sources/index.json"

while read -r source; do
  echo "$source"
  url=$(jq --raw-output --arg id "$source" '.features[].properties | select(.id == $id).urls.pbf' "$sources/index.json")
  update "$url" "$extracts/$source.osm.pbf"
  osmium tags-filter --no-progress --output "$sources/$source.osm.pbf" "$extracts/$source.osm.pbf" w/highway nwr/name
done < sources.txt
