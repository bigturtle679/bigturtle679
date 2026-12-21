import unittest
from xml.etree import ElementTree
from refresh import render, START, END, USER


class ProfileTest(unittest.TestCase):
    def test_refresh(self):
        row = dict(name="demo", private=False, fork=False, archived=False, owner={"login": USER},
                   pushed_at="2026-10-10T12:00:00Z", language="Python")
        rows = [row, dict(row, name="hidden", private=True), dict(row, name=USER), dict(row, fork=True, name="copy")]
        md, svg = render("Intro" + START + END + "Footer", rows, "2026-10-11")
        ElementTree.fromstring(svg)
        self.assertIn("1 public projects", svg)
        self.assertNotIn("hidden", md)
        self.assertIn("[demo]", md)
        self.assertEqual((md, svg), render(md, rows, "2026-10-11"))
        with self.assertRaises(ValueError):
            render(md, [], "2026-10-12")
        with self.assertRaises(ValueError):
            render("no markers", rows, "2026-10-12")
