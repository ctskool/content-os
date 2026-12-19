"""Offline checks for the path from a radar report to the content plan."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins" / "content-os" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import common
import radar_page
import run_intel
import winner
from intel import fetch_outliers, memory


class BriefTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name)
        env = patch.dict(os.environ, CONTENT_OS_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.profile = self.ws / "profile.json"
        self.profile.write_text("{}", encoding="utf-8")

    def report(self, now):
        path = self.ws / "radar" / f"{now:%Y-%m-%d}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            f"## Run {now:%H:%M}\n"
            "- **[Grind size](https://youtu.be/grind)** — **4.2x** (vel ?) | 21.0k views in 5h | "
            "[Beans](https://www.youtube.com/channel/beans) (10.0k subs) | via watchlist\n"
            "- **[Sponsored](https://youtu.be/spot)** — **>100x** (vel 8.1x) | 2.1M views in 3d | "
            "[Cup](https://www.youtube.com/channel/cup) (8.1k subs) | via search ⚠️ possible paid views\n"
            "### Shorts\n"
            "- [Test a grinder](https://www.youtube.com/shorts/test) | **3.1x** | 15.0k views in 1.2d | "
            "[Cup](https://www.youtube.com/channel/cup) (8.1k subs) | via shorts search\n",
            encoding="utf-8")
        return path

    def test_page_and_plan(self):
        src = self.report(datetime.now())
        page = radar_page.build(src)
        self.assertEqual(page, self.ws / "radar" / f"{common.today()}.html")
        self.assertEqual(len(radar_page.parse(src.read_text(encoding="utf-8"))), 3)
        self.assertIn("Grind size", page.read_text(encoding="utf-8"))
        fetch_outliers.main()
        results = common.load_cache("outliers")
        self.assertEqual(results["status"], "ok")
        self.assertIsNone(results["items"][0]["velocity"])
        self.assertTrue(results["items"][1]["paid_flag"])
        self.assertEqual(memory.corpus()["outliers"], ["grind size"])
        self.assertEqual(memory.corpus()["shorts"], ["test a grinder"])

    def test_stale_report_is_not_fresh_evidence(self):
        self.report(datetime.now() - timedelta(hours=15))
        fetch_outliers.main()
        self.assertEqual(common.load_cache("outliers")["status"], "stale")
        self.assertEqual(memory.corpus()["outliers"], [])
        self.assertEqual(memory.corpus()["shorts"], [])

    def test_both_switches_disable_scan_and_cached_evidence(self):
        self.report(datetime.now())
        for profile in ({"modules": {"outlier_radar": False}}, {"intel": {"sources": {"radar": False}}}):
            self.profile.write_text(json.dumps(profile), encoding="utf-8")
            with patch.object(run_intel, "run") as execute:
                run_intel.run_radar(profile)
                execute.assert_not_called()
            fetch_outliers.main()
            for name in ("outliers", "shorts"):
                cache = common.load_cache(name)
                self.assertEqual((cache["status"], cache["items"]), ("off", []))

    def test_disabled_brief_does_no_work(self):
        self.profile.write_text('{"modules":{"morning_intel":false}}', encoding="utf-8")
        with patch.object(run_intel, "run") as execute:
            run_intel.main()
            execute.assert_not_called()

    def snapshots(self, hours):
        posted = datetime(2026, 1, 1, tzinfo=timezone.utc)
        rows = [dict(platform="youtube", id="demo", kind="long", posted_at=posted.isoformat(),
                     title="Grind size", at=(posted + timedelta(hours=h)).isoformat(), views=h * 100)
                for h in hours]
        path = common.state_dir() / "stats.jsonl"
        path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
        return posted

    def test_wait_for_checkpoints_then_choose_nearest_sample(self):
        start = self.snapshots([12, 22, 25, 144, 167, 169])
        def at(hours):
            return winner.load(self.ws, start + timedelta(hours=hours))[0]
        self.assertIsNone(at(23)["read"])
        self.assertEqual(at(24)["read"]["at_h"], 22)
        self.assertEqual(at(25)["read"]["at_h"], 25)
        self.assertIsNone(at(167)["week"])
        self.assertEqual(at(168)["week"]["at_h"], 167)

    def test_week_without_day_one(self):
        start = self.snapshots([168])
        now = start + timedelta(days=7)
        posts = winner.load(self.ws, now)
        result = winner.videos(posts, days=3, now=now)[0]
        self.assertFalse(result.get("best"))
        self.assertEqual(result["final"]["views"], 16800)

    def test_defaults_include_radar(self):
        with patch.object(run_intel, "run", return_value=(0, "done")) as execute:
            run_intel.run_radar({})
            execute.assert_called_once_with(run_intel.RADAR, [], run_intel.RADAR_TIMEOUT)


if __name__ == "__main__":
    unittest.main()
