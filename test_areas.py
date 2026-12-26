import unittest

from shapely.geometry import box, mapping

from areas import near, with_strip


class AreasTest(unittest.TestCase):
    def test_strip_is_equally_wide_in_all_directions(self):
        west, south, _, _ = with_strip(box(8, 59.9, 9, 60.1)).bounds
        self.assertAlmostEqual(15 / 111.2, 59.9 - south, places=3)
        self.assertAlmostEqual(2 * 15 / 111.2, 8 - west, places=3)

    def test_neighbors_are_taken_only_if_they_are_near(self):
        areas = {"here": box(8, 46, 9, 47), "near": box(9.1, 46, 10, 47), "far": box(9.5, 46, 10, 47)}
        extracts = {name: {"geometry": mapping(area)} for name, area in areas.items()}
        self.assertEqual(["here", "near"], near(list(areas), extracts, with_strip(areas["here"])))


if __name__ == "__main__":
    unittest.main()
