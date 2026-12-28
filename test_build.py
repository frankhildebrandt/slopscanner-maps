import json
import tempfile
import unittest
import zipfile
from collections import defaultdict
from pathlib import Path

from build import add_trail, main, varint

MAP = """<osm version="0.6">
  <node id="1" version="1" lat="46.00000" lon="8.04000"/>
  <node id="2" version="1" lat="46.00000" lon="8.04500"/>
  <node id="3" version="1" lat="46.00000" lon="8.06000"/>
  <node id="4" version="1" lat="46.01000" lon="8.02000"><tag k="name" v="Oberdorf/Dessus"/><tag k="place" v="village"/></node>
  <node id="5" version="1" lat="46.01100" lon="8.02000"><tag k="name" v="Oberdorf"/><tag k="railway" v="station"/></node>
  <node id="6" version="1" lat="46.02000" lon="8.02000"><tag k="name" v="Bakery"/><tag k="shop" v="bakery"/></node>
  <node id="7" version="1" lat="45.99000" lon="8.21000"/>
  <node id="8" version="1" lat="45.98000" lon="8.21000"/>
  <node id="9" version="1" lat="45.97000" lon="8.21000"><tag k="barrier" v="gate"/><tag k="access" v="private"/></node>
  <node id="10" version="1" lat="45.98000" lon="8.20500"/>
  <node id="11" version="1" lat="45.96000" lon="8.21000"/>
  <way id="1" version="1"><nd ref="1"/><nd ref="2"/><nd ref="3"/><tag k="highway" v="path"/></way>
  <way id="2" version="1"><nd ref="1"/><nd ref="4"/><tag k="highway" v="motorway"/></way>
  <way id="3" version="1"><nd ref="7"/><nd ref="8"/><nd ref="9"/><nd ref="11"/><tag k="highway" v="path"/><tag k="sac_scale" v="hiking"/></way>
  <way id="4" version="1"><nd ref="10"/><nd ref="8"/><tag k="highway" v="construction"/><tag k="construction" v="path"/></way>
</osm>"""


def numbers(*values):
    return b"".join(bytes(varint(value)) for value in values)


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            extract, package = Path(folder, "map.osm"), Path(folder, "map.zip")
            extract.write_text(MAP)
            main(str(extract), str(package))
            with zipfile.ZipFile(package) as file:
                cls.files = {name: file.read(name) for name in file.namelist()}

    def test_names_have_their_places_and_a_station_is_no_second_one(self):
        self.assertEqual("Dessus\t4601000\t802000\nOberdorf\t4601000\t802000\n", self.files["names.txt"].decode())

    def test_straight_trail_keeps_only_its_ends_and_lies_in_the_cell_where_it_starts(self):
        self.assertEqual(numbers(2, 0, 8000, 0, 4000, 0, 0), self.files["trails/160_920"])

    def test_joints_and_gates_stay_although_the_trail_is_straight(self):
        straight = numbers(4, 2, 2000, 4000, 1, -1000, 0, -1000, 0, -1000, 1, 2, 1)
        closed = numbers(2, 3, 1000, 3000, 1001, 0, 0)
        self.assertEqual(straight + closed, self.files["trails/164_919"])

    def test_rules_are_the_tags_that_matter(self):
        rules = [json.loads(line) for line in self.files["rules.jsonl"].decode().splitlines()]
        self.assertEqual(
            [{}, {"access": "private"}, {"sac_scale": "hiking"}, {"construction": "path", "highway": "construction"}], rules,
        )

    def test_nothing_else_is_in_the_package(self):
        self.assertEqual(
            {"LICENSE.txt", "date.txt", "names.txt", "rules.jsonl", "trails/160_920", "trails/164_919"}, set(self.files),
        )

    def test_license_is_named(self):
        self.assertIn("Open Database License", self.files["LICENSE.txt"].decode())


class CutTest(unittest.TestCase):
    def test_a_trail_is_joined_where_it_is_cut_at_a_border(self):
        cells = defaultdict(bytearray)
        add_trail(cells, [(4990, 10, False, 0), (5010, 10, False, 0), (5030, 10, False, 0)], 0)
        self.assertEqual(numbers(2, 0, 9980, 10, 41, 0, 0), cells[0, 0])
        self.assertEqual(numbers(2, 0, 21, 10, 40, 0, 0), cells[1, 0])


if __name__ == "__main__":
    unittest.main()
