"""Tells what a package needs, so that maps at its border still lie in it completely.

Usage: python areas.py <index-v1.json> <area> <border.geojson>
Needs `pip install shapely`. The index is https://download.geofabrik.de/index-v1.json, and an area is an id in it.

Writes the outline of the area with a strip of its neighbors around it, and prints every extract in sources.txt that has a
part of it.
"""
import json
import sys
from math import cos, radians
from pathlib import Path

import shapely
from shapely.geometry import mapping, shape

STRIP_KM = 15
KM_PER_DEGREE = 111.2

SOURCES = Path(__file__).with_name("sources.txt")


def main(index, area, border_file):
    with open(index) as file:
        extracts = {extract["properties"]["id"]: extract for extract in json.load(file)["features"]}
    border = with_strip(outline(extracts[area]))
    with open(border_file, "w") as file:
        json.dump({"type": "Feature", "properties": {}, "geometry": mapping(border)}, file)
    print("\n".join(near(SOURCES.read_text().split(), extracts, border)))


def outline(extract):
    return shape(extract["geometry"]).buffer(0)


def with_strip(area):
    """Widens the area by the same distance in all directions, although a degree of longitude is shorter."""
    scale = [KM_PER_DEGREE * cos(radians(area.centroid.y)), KM_PER_DEGREE]
    wide = shapely.transform(area, lambda points: points * scale).buffer(STRIP_KM)
    return shapely.transform(wide, lambda points: points / scale)


def near(names, extracts, border):
    return [name for name in names if outline(extracts[name]).intersects(border)]


if __name__ == "__main__":
    main(*sys.argv[1:])
