#!/usr/bin/env bash
# Downloads everything for one area and builds its package.
# Usage: ./package.sh <area> <package.zip>
# Needs osmium-tool and the Python packages in requirements.txt.
set -euo pipefail

area=$1
package=$2
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Waits longer after every attempt, because the server sometimes refuses connections for a while.
download() {
  curl --fail --silent --show-error --location --retry 7 --retry-all-errors --output "$2" "$1"
}

# Keeps only the part of an extract that lies within the border. One download at a time is enough for the disk and the server.
clip() {
  download "$1" "$work/source.osm.pbf"
  osmium extract --no-progress --strategy smart --polygon "$work/border.geojson" --output "$2" "$work/source.osm.pbf"
  date=$(osmium fileinfo --get header.option.osmosis_replication_timestamp "$work/source.osm.pbf")
}

download https://download.geofabrik.de/index-v1.json "$work/index.json"
python areas.py "$work/index.json" "$area" "$work/border.geojson" > "$work/sources.txt"

mkdir "$work/parts"
number=0
while read -r url; do
  echo "$url"
  number=$((number + 1))
  clip "$url" "$work/parts/$number.osm.pbf"
done < "$work/sources.txt"
rm "$work/source.osm.pbf"

osmium merge --no-progress --output-header "osmosis_replication_timestamp=$date" --output "$work/area.osm.pbf" "$work"/parts/*
python build.py "$work/area.osm.pbf" "$package"
