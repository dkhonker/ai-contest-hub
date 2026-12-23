"""Run with python -m unittest discover -s scripts."""
import unittest

from build_data import deduplicate, platform_link
from fetch_mlcontests import parse_date


def contest(cid, name, url, source="ML Contests", **fields):
    return dict(id=cid, name=name, official_url=url, sources=[{"name": source}], **fields)


class DedupTests(unittest.TestCase):
    def test_platform_routes(self):
        cases = {
            "https://kaggle.com/c/ABC-123/data?ref=ml#tab": "kaggle:abc-123",
            "https://www.codabench.org/competitions/12305/#/pages-tab": "codabench:12305",
            "https://tianchi.aliyun.com/competition/entrance/532537/information": "tianchi:532537",
            "https://zindi.world/competitions/example/data": "zindi:example",
            "https://www.drivendata.org/competitions/297/whats-up-docs/": "drivendata:297",
            "https://www.datafountain.cn/competitions/1176/ranking": "datafountain:1176",
        }
        for url, expected in cases.items():
            with self.subTest(url=url):
                key, canonical = platform_link(url)
                self.assertEqual(key, expected)
                self.assertEqual(platform_link(canonical), (key, canonical))
        for bad in (None, "https://kaggle.com/competitions/", "https://kaggle.com.example/c/x",
                    "https://codabench.org/competitions/12x", "https://example.org/competitions/a"):
            self.assertIsNone(platform_link(bad))

    def test_quantum_competition(self):
        url = "https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation"
        ml = contest("ml", "Optimise Quantum Circuits", url, deadline="2027-01-13",
                     organizer="Google Quantum AI", tags=["Kaggle", "agents"])
        cn = contest("ca", "Google Quantum AI｜可验证量子电路编译打榜", url + "/overview",
                     "CheckAgent", deadline="2027-01-14", tags=["Kaggle", "量子"], prize="US$150,000")
        for rows in ([ml, cn, ml], [cn, ml]):
            result, = deduplicate(rows)
            self.assertEqual(result["name"], cn["name"])
            self.assertEqual(result["aliases"], [ml["name"]])
            self.assertEqual(result["official_url"], url)
            self.assertEqual(result["organizer"], ml["organizer"])
            self.assertEqual(result["deadline"], "2027-01-14")
            self.assertEqual(result["prize"], "$150,000")
            self.assertCountEqual(result["tags"], ["Kaggle", "agents", "量子"])
            self.assertEqual(len(result["sources"]), 2)
            self.assertEqual(result["merged_ids"], [rows[1]["id"]])

    def test_different_ids_win_over_identical_titles(self):
        root = "https://www.kaggle.com/competitions/"
        rows = [contest("one", "Same long title", root + "track-a"),
                contest("two", "Same long title", root + "track-b"),
                contest("three", "Same long title 2027", root + "track-c"),
                contest("four", "中文标题", root + "track-b/data", "CheckAgent")]
        result = deduplicate(rows)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[1]["merged_ids"], ["four"])

    def test_legacy_matching_and_first_party_dates(self):
        url = "https://tianchi.aliyun.com/competition/entrance/532537"
        rows = [contest("a", "Sample challenge", url, "阿里云天池", deadline="2027-02-15"),
                contest("b", "Sample-challenge", None, "Other"),
                contest("c", "中文题目", url + "/introduction", "CheckAgent", deadline="2027-02-14")]
        result, = deduplicate(rows)
        self.assertEqual(result["deadline"], "2027-02-15")
        self.assertEqual(len(result["sources"]), 3)
        more = [contest("x", "First", "https://example.com/a?ref=x"),
                contest("y", "Second", "http://www.example.com/a/", "Other")]
        self.assertEqual(len(deduplicate(more)), 1)

    def test_timezone(self):
        self.assertEqual(parse_date("2027-01-13T23:59:00Z"), "2027-01-14")
        self.assertEqual(parse_date("2027-01-13T10:00:00+08:00"), "2027-01-13")
        self.assertEqual(parse_date("13 Jan 2027"), "2027-01-13")


if __name__ == "__main__":
    unittest.main()
