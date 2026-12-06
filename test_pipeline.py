import os
import unittest
from pathlib import Path

from pipeline import run_pipeline
from yt_publisher import build_upload_body, next_us_prime_time_iso


class TestYTFactory(unittest.TestCase):
    def test_youtube_schedule_payload(self):
        ts = next_us_prime_time_iso(days_ahead=1)
        self.assertTrue(ts.endswith("Z"))
        body = build_upload_body(
            title="How a $47B Empire Collapsed",
            description="Full breakdown.",
            tags=["finance", "business"],
            publish_at_iso=ts,
        )
        self.assertEqual(body["status"]["privacyStatus"], "private")
        self.assertEqual(body["status"]["publishAt"], ts)
        self.assertFalse(body["status"]["selfDeclaredMadeForKids"])

    def test_end_to_end_demo_render(self):
        res = run_pipeline(
            topic="Why WeWork Burned $47 Billion in 6 Weeks",
            demo=True,
            publish=False,
        )
        long_mp4 = Path(res["long_mp4"])
        short_mp4 = Path(res["short_mp4"])
        thumb_png = Path(res["thumbnail_png"])

        self.assertTrue(long_mp4.is_file(), "Long-form MP4 missing")
        self.assertTrue(short_mp4.is_file(), "Short MP4 missing")
        self.assertTrue(thumb_png.is_file(), "Thumbnail PNG missing")

        self.assertGreater(os.path.getsize(long_mp4), 50_000)
        self.assertGreater(os.path.getsize(short_mp4), 30_000)
        self.assertGreater(os.path.getsize(thumb_png), 10_000)


if __name__ == "__main__":
    unittest.main()
