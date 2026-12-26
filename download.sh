#!/usr/bin/env bash
# Downloads every extract in sources.txt once and keeps only what the packages need of it.
# Usage: ./download.sh <folder>
# Needs jq and osmium-tool.
set -euo pipefail

folder=$1

# Waits longer after every attempt, because the server sometimes refuses connections for a while.
download() {
  curl --fail --silent --show-error --location --retry 7 --retry-all-errors --output "$2" "$1"
}

mkdir -p "$folder"
download https://download.geofabrik.de/index-v1.json "$folder/index.json"

while read -r source; do
  echo "$source"
  url=$(jq --raw-output --arg id "$source" '.features[].properties | select(.id == $id).urls.pbf' "$folder/index.json")
  download "$url" "$folder/whole.osm.pbf"
  osmium tags-filter --no-progress --output "$folder/$source.osm.pbf" "$folder/whole.osm.pbf" w/highway nwr/name
  rm "$folder/whole.osm.pbf"
done < sources.txt
