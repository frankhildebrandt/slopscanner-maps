"""Builds the package that lets the app find hiking routes without a network.

Usage: python build.py <extract.osm.pbf> <package.zip>
Needs `pip install osmium`. The app reads the package with PackedPlaces.kt and PackedTrails.kt.

date.txt       The day up to which the data reaches, like 2026-12-27.
names.txt      One name per line: name, then latitude and longitude of every place called so, separated by tabs.
rules.jsonl    One set of tags per line that tells who may walk where and how difficult it is. The first set is empty.
trails/<x>_<y> The trails of one square cell. Each is its number of points, the line of its rules, the steps from point to
               point, the number of points with rules of their own, and for each of them its index and the line of its rules.
               A step is twice the way east, plus 1 if other trails are joined there, and then the way north. The first one
               starts at the south-west corner of the cell. Trails that cross without a joint are bridges or tunnels.
               All numbers are zigzag varints.

All positions are whole numbers, in parts of a degree. Apps in use read these files from the latest release, so whatever they
could not understand needs another file name there.
"""
import json
import sys
import zipfile
from collections import defaultdict
from math import cos, hypot, radians

import osmium
from osmium.index import IdSet

PARTS_PER_DEGREE = 100_000
OSM_PARTS = 10_000_000 // PARTS_PER_DEGREE
CELL = 5_000

METERS_PER_PART = 1.112
MAX_BEND = 1.0
SAME_PLACE = 300.0

WALKABLE = {
    "path", "footway", "track", "bridleway", "steps", "pedestrian", "cycleway", "unclassified", "service", "residential",
    "living_street", "tertiary", "secondary", "road", "via_ferrata",
}
KINDS = (
    "place", "natural", "water", "waterway", "tourism", "historic", "mountain_pass", "railway", "public_transport", "aerialway",
    "boundary",
)
NAME_KEYS = ("name", "alt_name", "loc_name", "name:de", "name:fr", "name:it", "name:rm")

# Everything that TrailInfo.kt in the app understands, except for highway, which only matters if it closes a trail or needs gear.
RULE_KEYS = (
    "construction", "sac_scale", "via_ferrata_scale", "access", "foot", "oneway:foot", "foot:forward", "foot:backward",
    "access:forward", "access:backward", "access:conditional", "foot:conditional", "foot:forward:conditional",
    "foot:backward:conditional", "access:forward:conditional", "access:backward:conditional", "opening_hours", "seasonal",
)
SPECIAL_HIGHWAYS = {"construction", "via_ferrata"}
GATE_KEYS = ("barrier", "foot", "access", "foot:conditional", "access:conditional")

LICENSE = """This database is made from OpenStreetMap data. © OpenStreetMap contributors, https://www.openstreetmap.org/copyright
It is available under the Open Database License (ODbL) 1.0: https://opendatacommons.org/licenses/odbl/1-0/
State of the data: {date}
"""


def main(extract, package):
    rules = Rules()
    marks = Marks(shared_nodes(extract), gates(extract, rules))
    places, cells = defaultdict(list), defaultdict(bytearray)
    collect(extract, marks, rules, places, cells)
    date = date_of(extract)
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as file:
        file.writestr("LICENSE.txt", LICENSE.format(date=date))
        file.writestr("date.txt", date[:10])
        file.writestr("rules.jsonl", "".join(f"{line}\n" for line in rules.lines))
        file.writestr("names.txt", "".join(f"{name}\t{positions(found)}\n" for name, found in sorted(places.items())))
        for (x, y), trails in sorted(cells.items()):
            file.writestr(f"trails/{x}_{y}", bytes(trails))


class Rules:
    """Every set of tags that restricts or describes trails, kept once."""

    def __init__(self):
        self.lines = {"{}": 0}

    def number(self, tags):
        found = {key: tags[key] for key in RULE_KEYS if key in tags}
        if tags.get("highway") in SPECIAL_HIGHWAYS:
            found["highway"] = tags["highway"]
        return self.lines.setdefault(json.dumps(found, ensure_ascii=False, sort_keys=True), len(self.lines))


class Marks:
    """What is special about single nodes: whether trails are joined there, and the rules of a gate."""

    def __init__(self, shared, gates):
        self.shared = shared
        self.gates = gates

    def has(self, node):
        return self.shared.get(node) or node in self.gates


def date_of(extract):
    with osmium.io.Reader(extract) as reader:
        return reader.header().get("osmosis_replication_timestamp") or "unknown"


def shared_nodes(extract):
    """The places where trails meet. They have to stay, because that is how the app recognizes trails as connected."""
    seen, shared = IdSet(), IdSet()
    for way in osmium.FileProcessor(extract, osmium.osm.WAY):
        if is_trail(way):
            for node in way.nodes:
                (shared if seen.get(node.ref) else seen).set(node.ref)
    return shared


def gates(extract, rules):
    """The rules at single nodes, for example at a gate that is locked in winter."""
    nodes = osmium.FileProcessor(extract, osmium.osm.NODE).with_filter(osmium.filter.KeyFilter(*GATE_KEYS))
    numbers = {node.id: rules.number(node.tags) for node in nodes}
    return {node: number for node, number in numbers.items() if number}


def is_trail(way):
    kind = way.tags.get("highway")
    return kind in WALKABLE or kind == "construction" and way.tags.get("construction") in WALKABLE


def collect(extract, marks, rules, places, cells):
    """Sorts everything in the extract into places by name and trails by cell."""
    for thing in osmium.FileProcessor(extract).with_locations().with_areas():
        if thing.is_way() and is_trail(thing):
            add_trail(cells, marked(thin(points_of(thing.nodes), marks), marks), rules.number(thing.tags))
        elif "name" in thing.tags and any(kind in thing.tags for kind in KINDS):
            if position := position_of(thing):
                for name in names_of(thing.tags):
                    add_place(places[name], position)


def points_of(nodes):
    return [(round(n.location.x / OSM_PARTS), round(n.location.y / OSM_PARTS), n.ref) for n in nodes if n.location.valid()]


def position_of(thing):
    """The middle of a thing as longitude and latitude. A closed way comes again as an area, so it is left out here."""
    if thing.is_node():
        return round(thing.location.x / OSM_PARTS), round(thing.location.y / OSM_PARTS)
    if thing.is_way() and not thing.is_closed():
        points = points_of(thing.nodes)
        return points[len(points) // 2][:2] if points else None
    if thing.is_area():
        points = [point for ring in thing.outer_rings() for point in points_of(ring)]
        xs, ys = [x for x, _, _ in points], [y for _, y, _ in points]
        return ((min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2) if points else None
    return None


def names_of(tags):
    """Several languages or spellings can stand in one name, like in Biel/Bienne."""
    values = [tags[key] for key in NAME_KEYS if key in tags]
    return {" ".join(part.split()) for value in values for part in value.replace("/", ";").split(";")} - {""}


def add_place(found, position):
    """The platforms of a station or the parts of a stream are one place."""
    if all(distance(position, other) > SAME_PLACE for other in found):
        found.append(position)


def distance(a, b):
    return hypot((a[0] - b[0]) * width_at(a[1]), a[1] - b[1]) * METERS_PER_PART


def width_at(y):
    """How much shorter a step to the east is than one to the north."""
    return cos(radians(y / PARTS_PER_DEGREE))


def positions(found):
    return "\t".join(f"{y}\t{x}" for x, y in found)


def thin(points, marks):
    """Leaves out points that hardly bend a trail (Douglas-Peucker)."""
    if len(points) < 2:
        return []
    kept = {0, len(points) - 1} | {index for index, (_, _, ref) in enumerate(points) if marks.has(ref)}
    stops = sorted(kept)
    open_parts = list(zip(stops, stops[1:]))
    while open_parts:
        start, end = open_parts.pop()
        between = range(start + 1, end)
        if not between:
            continue
        furthest = max(between, key=lambda index: bend(points[index], points[start], points[end]))
        if bend(points[furthest], points[start], points[end]) > MAX_BEND:
            kept.add(furthest)
            open_parts += [(start, furthest), (furthest, end)]
    return [points[index] for index in sorted(kept)]


def marked(points, marks):
    """Tells for each point whether it is a joint and which rules it has. Nodes at the same position become one point."""
    found = []
    for x, y, ref in points:
        joined, gate = bool(marks.shared.get(ref)), marks.gates.get(ref, 0)
        if found and found[-1][:2] == (x, y):
            _, _, was_joined, last_gate = found.pop()
            joined, gate = joined or was_joined, gate or last_gate
        found.append((x, y, joined, gate))
    return found


def bend(point, start, end):
    """How many meters a point is away from the straight line between two others."""
    width = width_at(start[1])
    x, y = (point[0] - start[0]) * width, point[1] - start[1]
    to_x, to_y = (end[0] - start[0]) * width, end[1] - start[1]
    square = to_x * to_x + to_y * to_y
    share = min(max((x * to_x + y * to_y) / square, 0), 1) if square else 0
    return hypot(x - share * to_x, y - share * to_y) * METERS_PER_PART


def add_trail(cells, points, rule):
    """Cuts a trail wherever it enters another cell. Both parts are joined at the point there."""
    part = points[:1]
    for start, end in zip(points, points[1:]):
        if cell_of(start) != cell_of(part[0]):
            joint = (*start[:2], True, start[3])
            write(cells, part[:-1] + [joint], rule)
            part = [joint]
        part.append(end)
    if len(part) > 1:
        write(cells, part, rule)


def cell_of(point):
    return point[0] // CELL, point[1] // CELL


def write(cells, points, rule):
    cell = cell_of(points[0])
    out = cells[cell]
    out += varint(len(points)) + varint(rule)
    last_x, last_y = cell[0] * CELL, cell[1] * CELL
    for x, y, joined, _ in points:
        out += varint((x - last_x) * 2 + joined) + varint(y - last_y)
        last_x, last_y = x, y
    gates = [(index, gate) for index, (_, _, _, gate) in enumerate(points) if gate]
    out += varint(len(gates))
    for index, gate in gates:
        out += varint(index) + varint(gate)


def varint(value):
    """Small numbers take one byte, whatever their sign."""
    rest = value * 2 if value >= 0 else -value * 2 - 1
    out = bytearray()
    while rest > 127:
        out.append(rest & 127 | 128)
        rest >>= 7
    out.append(rest)
    return out


if __name__ == "__main__":
    main(*sys.argv[1:])
