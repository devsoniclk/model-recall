import os, tempfile, unittest
from model_recall.cli import main
from model_recall.scan import check, find_refs, read_feed
from model_recall.spec import load, matches, validate

HERE = os.path.dirname(__file__)
FEED = os.path.join(HERE, "..", "examples", "feed.json")
BASE = {"id": "X-1", "issued": "2026-01-01", "publisher": "p", "models": ["org/m@1.*"],
        "severity": "high", "summary": "s", "action": "stop-use"}


class T(unittest.TestCase):
    def test_validate(self):
        self.assertEqual(validate(BASE), [])
        self.assertTrue(validate({**BASE, "severity": "huge"}))
        self.assertIn("action 'upgrade' needs a replacement", validate({**BASE, "action": "upgrade"}))
        self.assertTrue(validate({**BASE, "extra": 1}))

    def test_match(self):
        n = load(BASE)
        self.assertTrue(matches(n, "org/m@1.4")); self.assertTrue(matches(n, "ORG/m:1.0"))
        self.assertFalse(matches(n, "org/m@2.0")); self.assertFalse(matches(n, "org/m"))
        self.assertTrue(matches(load({**BASE, "models": ["org/m"]}), "org/m@9"))

    def test_scan(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "app.py"), "w") as fh:
                fh.write('MODEL = "example-lab/chat-7b@1.1"\nOTHER = "example-lab/chat-7b@1.2"\n')
            hits = check(find_refs(d), read_feed(FEED))
            self.assertEqual([(n.id, r) for n, r, _ in hits], [("EXAMPLE-2026-0001", "example-lab/chat-7b@1.1")])
            self.assertEqual(main(["scan", d, "--feed", FEED]), 1)
            self.assertEqual(main(["scan", d, "--feed", FEED, "--fail-on", "critical"]), 0)

    def test_validate_cli(self):
        self.assertEqual(main(["validate", FEED]), 0)


if __name__ == "__main__":
    unittest.main()
