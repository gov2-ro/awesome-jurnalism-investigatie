import unittest

import common


class IdentityTest(unittest.TestCase):
    def test_plain_domain(self):
        self.assertEqual(common.identity("https://www.Recorder.ro/sustine"), "recorder.ro")
        self.assertEqual(common.identity("https://pressone.ro"), "pressone.ro")

    def test_shared_host_uses_first_path_segment(self):
        self.assertEqual(common.identity("https://www.facebook.com/judecatadeacum/"), "facebook.com/judecatadeacum")
        self.assertEqual(common.identity("https://substack.com/@drepturisistrambe"), "substack.com/@drepturisistrambe")
        self.assertNotEqual(common.identity("https://www.instagram.com/a"), common.identity("https://www.instagram.com/b"))

    def test_substack_subdomain_is_its_own_identity(self):
        self.assertEqual(common.identity("https://nume.substack.com/"), "nume.substack.com")

    def test_domain_of(self):
        self.assertEqual(common.domain_of("HTTPS://WWW.Example.RO/x"), "example.ro")


class ForbiddenTest(unittest.TestCase):
    ROWS = [{"gazda": "blocat.example", "motiv": "termeni"}, {"gazda": "www.alt.example", "motiv": "termeni"}]

    def test_host_and_subdomains(self):
        self.assertEqual(common.forbidden("https://blocat.example/x", self.ROWS)["motiv"], "termeni")
        self.assertIsNotNone(common.forbidden("https://www.blocat.example/", self.ROWS))
        self.assertIsNotNone(common.forbidden("https://sub.blocat.example/", self.ROWS))

    def test_whole_labels_only(self):
        self.assertIsNone(common.forbidden("https://notblocat.example/", self.ROWS))

    def test_www_in_the_list_is_ignored(self):
        self.assertIsNotNone(common.forbidden("https://alt.example/", self.ROWS))

    def test_unlisted_and_empty(self):
        self.assertIsNone(common.forbidden("https://ok.example/", self.ROWS))
        self.assertIsNone(common.forbidden("not a url", self.ROWS))
        self.assertIsNone(common.forbidden("https://blocat.example/", []))

    def test_refuse_raises(self):
        with self.assertRaises(common.ForbiddenHost):
            common.refuse_forbidden("https://blocat.example/", self.ROWS)
        common.refuse_forbidden("https://ok.example/", self.ROWS)


class SplitTest(unittest.TestCase):
    def test_links(self):
        self.assertEqual(common.split_links("https://a.ro https://b.ro\nhttps://c.ro"),
                         ["https://a.ro", "https://b.ro", "https://c.ro"])
        self.assertEqual(common.split_links(""), [])

    def test_list(self):
        self.assertEqual(common.split_list("a, b,,a"), ["a", "b"])
        self.assertEqual(common.split_list(""), [])


class NetworkTest(unittest.TestCase):
    def test_network_of(self):
        self.assertEqual(common.network_of("https://m.facebook.com/x"), "facebook")
        self.assertEqual(common.network_of("https://nume.substack.com/"), "substack")
        self.assertEqual(common.network_of("https://twitter.com/x"), "x")
        self.assertEqual(common.network_of("https://example.ro/"), "")


if __name__ == "__main__":
    unittest.main()
