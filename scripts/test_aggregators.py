import unittest

from build_data import deduplicate, enrich, platform_link
from contest_filters import excluded
from fetch_aicontest import parse as parse_global
from fetch_openml_competitions import parse as parse_ml


class AggregatorTests(unittest.TestCase):
    def test_submission_filter(self):
        for text in ("短视频创作大赛", "AI 音乐创作赛", "数字插画大赛", "平面设计大赛",
                     "AI Film Awards", "Game Jam", "Kaggle 入门练习赛", "AI Intensive Course"):
            self.assertTrue(excluded(text), text)
        self.assertTrue(excluded("Winter Challenge", "制作一支节日短片"))
        for text in ("短视频理解", "物体目标检测", "音频识别", "AI 视频分类",
                     "工业缺陷检测", "医学影像分割", "AI 游戏智能体", "Image Classification"):
            self.assertFalse(excluded(text), text)
        # Existing feeds still keep their art competitions.
        self.assertEqual(enrich({"id": "old-1", "name": "AI短片大赛"})["type"], "AI创作赛")

    def test_markdown_table(self):
        header = "2026 年 12 月 28 日更新\n## 7 天内截止\n"
        row = ("| 1月2日 07:59 | **[AI 视频理解](https://aicontest.nietzsci.com/contest/example/)**"
               "<br>检测目标 | ₩3,000,000 | [Host](https://www.kaggle.com/competitions/test) | 可以 |\n")
        item, = parse_global(header + row + row.replace("AI 视频理解", "AI 短片大赛"))
        self.assertEqual(item["end"], "2027-01-02")
        self.assertNotIn("deadline", item)
        self.assertIn("07:59", item["description"])
        self.assertEqual(item["organizer"], "Host")
        self.assertEqual(enrich(item)["prize_cny"], 0)
        self.assertEqual(parse_global(header + "## 2028 年 1 月截止\n" + row)[0]["end"], "2028-01-02")

    def test_competition_table_only(self):
        row = ('<tr data-t="medical"><td>Zindi</td><td><a href="https://zindi.africa/competitions/x">'
               'MRI &amp; CT</a><span>entered</span></td><td>$10 000 USD</td>'
               '<td>18 Apr 2027 <span>(117 d)</span></td></tr>')
        practice = row.replace("competitions/x", "competitions/y").replace("$10 000 USD", "practice")
        item, = parse_ml(practice + '<tbody id="tb">' + row + practice + '</tbody>')
        self.assertEqual(item["name"], "MRI & CT")
        self.assertEqual(item["prize"], "$10,000")
        self.assertEqual(item["end"], "2027-04-18")
        self.assertEqual(platform_link(item["official_url"]), platform_link("https://zindi.world/competitions/x"))

    def test_cities_are_distinct(self):
        rows = [dict(id="aicontest-" + city, name=name, official_url="https://luma.com/" + city,
                     sources=[{"name": "全球AI大赛"}])
                for city, name in [("sf", "Agents Hackathon"), ("ldn", "Agents Hackathon London")]]
        self.assertEqual(len(deduplicate(rows)), 2)

    def test_malformed_input_does_not_replace_cache(self):
        for parser in (parse_ml, parse_global):
            with self.assertRaises(ValueError):
                parser("<html>Temporarily unavailable</html>")


if __name__ == "__main__":
    unittest.main()
