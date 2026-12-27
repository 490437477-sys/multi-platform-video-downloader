import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import validate_url  # noqa: E402


class ValidateUrlTests(unittest.TestCase):
    def test_allowed_platforms(self):
        for url in [
            "https://www.facebook.com/share/v/abc/",
            "https://fb.watch/abc/",
            "https://www.youtube.com/watch?v=abc",
            "https://youtu.be/abc",
            "https://www.tiktok.com/@user/video/123",
            "https://www.instagram.com/reel/abc/",
            "https://x.com/user/status/123",
            "https://www.bilibili.com/video/BV123",
            "https://b23.tv/abc",
        ]:
            self.assertEqual(validate_url(url), url)

    def test_rejected(self):
        for url in [
            "https://example.com/video.mp4",
            "https://facebook.com.evil.com/video",
            "ftp://www.youtube.com/watch?v=abc",
            "not a url",
            "",
        ]:
            with self.assertRaises(ValueError):
                validate_url(url)


if __name__ == "__main__":
    unittest.main()
