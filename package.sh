#!/usr/bin/env bash
# Builds the package of one area from the folder that download.sh has filled.
# Usage: ./package.sh <folder> <area> <package.zip>
# Needs osmium-tool and the Python packages in requirements.txt.
set -euo pipefail

folder=$1
area=$2
package=$3
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

python areas.py "$folder/index.json" "$area" "$work/border.geojson" > "$work/sources.txt"

mkdir "$work/parts"
while read -r source; do
  echo "$source"
  osmium extract --no-progress --strategy smart --polygon "$work/border.geojson" \
    --output "$work/parts/$source.osm.pbf" "$folder/$source.osm.pbf"
done < "$work/sources.txt"

date=$(osmium fileinfo --get header.option.osmosis_replication_timestamp "$folder/dach.osm.pbf")
osmium merge --no-progress --output-header "osmosis_replication_timestamp=$date" --output "$work/area.osm.pbf" "$work"/parts/*
python build.py "$work/area.osm.pbf" "$package"
