import unittest
from pathlib import Path

try:
    from selectolax.lexbor import LexborHTMLParser
except ImportError:  # CI runs the tests with the standard library only
    LexborHTMLParser = None

if LexborHTMLParser:
    import profile as profiler

HTML = (Path(__file__).parent / "fixtures" / "home.html").read_text(encoding="utf-8")
BASE = "https://alfa.example/"


@unittest.skipIf(LexborHTMLParser is None, "selectolax is not installed")
class ParseTest(unittest.TestCase):
    def setUp(self):
        self.tree = LexborHTMLParser(HTML)

    def test_find_pages(self):
        p = profiler.find_pages(self.tree, BASE)
        self.assertEqual(p["about_url"], "https://alfa.example/cine-suntem/")
        self.assertEqual(p["team_url"], "https://alfa.example/echipa")
        self.assertEqual(p["donate_url"], "https://alfa.example/sustine/")  # same-site path beats Patreon
        self.assertEqual(p["contact_url"], "https://alfa.example/contact")
        self.assertEqual(p["newsletter_url"], "https://alfa.example/newsletter/")

    def test_find_pages_skips_articles_and_other_sites(self):
        p = profiler.find_pages(self.tree, BASE)
        self.assertNotIn("despre-ce-vorbim", p["about_url"])
        self.assertNotIn("other.example", p["about_url"])

    def test_rss_skips_comment_feed(self):
        self.assertEqual(profiler.find_pages(self.tree, BASE)["rss_url"], "https://alfa.example/feed/")

    def test_patreon_is_the_donation_page_when_nothing_else_is(self):
        tree = LexborHTMLParser('<a href="https://www.patreon.com/alfa">Patreon</a><a href="/">Acasă</a>')
        self.assertEqual(profiler.find_pages(tree, BASE)["donate_url"], "https://www.patreon.com/alfa")

    def test_language_prefix(self):
        tree = LexborHTMLParser('<a href="/ro/about/">About</a>')
        self.assertEqual(profiler.find_pages(tree, BASE)["about_url"], "https://alfa.example/ro/about/")

    def test_social_extraction(self):
        s = profiler.extract_social(self.tree, BASE)
        self.assertEqual(s["facebook"], "https://www.facebook.com/alfa")  # the first profile link; not the share button
        self.assertEqual(s["instagram"], "https://www.instagram.com/alfa.ro/")  # not the bare home page
        self.assertEqual(s["linkedin"], "https://www.linkedin.com/company/alfa")  # not /in/ (a person)
        self.assertEqual(s["x"], "https://x.com/alfa")  # not the tweet intent
        self.assertEqual(s["patreon"], "https://www.patreon.com/alfa")

    def test_donation_methods(self):
        self.assertEqual(profiler.donation_methods([(self.tree, BASE)]), ["patreon", "paypal", "presspay", "stripe"])

    def test_icon_candidates_largest_declared_first(self):
        c = profiler.icon_candidates(self.tree, BASE)
        self.assertEqual(c[0], "https://alfa.example/touch.png")
        self.assertIn("https://alfa.example/favicon.ico", c)

    def test_image_candidates(self):
        self.assertEqual(profiler.image_candidates(self.tree, BASE), ["https://alfa.example/img/og.jpg"])

    def test_feed_dates(self):
        xml = "<rss><item><pubDate>Mon, 02 Nov 2026 10:00:00 +0200</pubDate></item><item><pubDate>Fri, 30 Oct 2026 09:00:00 +0000</pubDate></item></rss>"
        self.assertEqual(max(profiler.feed_dates(xml)), "2026-11-02")


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(LexborHTMLParser is None, "selectolax is not installed")
class DefaultPageTest(unittest.TestCase):
    def test_default_and_parked_pages(self):
        for title in ("Apache HTTP Server Test Page powered by CentOS", "Welcome to nginx!", "403 Forbidden", "Domain is for sale"):
            self.assertTrue(profiler.is_default_page(title), title)

    def test_real_titles(self):
        for title in ("Bihoreanul - ştiri din Oradea şi judeţul Bihor - eBihoreanul.ro", "Recorder", ""):
            self.assertFalse(profiler.is_default_page(title), title)
