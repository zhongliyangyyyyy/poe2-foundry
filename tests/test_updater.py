import io
import json
import os
import unittest
import urllib.error
from unittest.mock import patch

import updater


class _FakeResp:
    def __init__(self, body: bytes = b"", url: str = ""):
        self._body = body
        self._url = url

    def read(self) -> bytes:
        return self._body

    def geturl(self) -> str:
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestUpdaterFallback(unittest.TestCase):
    def test_api_success(self):
        payload = {
            "tag_name": "v0.9.9",
            "name": "v0.9.9 Release",
            "body": "notes",
            "html_url": "https://github.com/11wonder/poe2-foundry/releases/tag/v0.9.9",
            "published_at": "2026-12-18T00:00:00Z",
            "assets": [
                {
                    "name": "PoE2-Foundry-v0.9.9-all-in-one.zip",
                    "browser_download_url": "https://github.com/11wonder/poe2-foundry/releases/download/v0.9.9/PoE2-Foundry-v0.9.9-all-in-one.zip",
                    "size": 12345678,
                }
            ],
        }
        with patch.object(updater, "get_local_version", return_value="0.1.1"), \
             patch("urllib.request.urlopen", return_value=_FakeResp(json.dumps(payload).encode("utf-8"))):
            res = updater.check_for_update()

        self.assertTrue(res["ok"])
        self.assertEqual(res["source"], "github_api")
        self.assertTrue(res["has_update"])
        self.assertEqual(res["latest_version"], "0.9.9")
        self.assertTrue(res["download_url"].endswith("PoE2-Foundry-v0.9.9-all-in-one.zip"))

    def test_api_403_falls_back_to_web_redirect_and_assets(self):
        def fake_urlopen(req, timeout=12):
            url = req.full_url if hasattr(req, "full_url") else str(req)
            if "api.github.com" in url:
                raise urllib.error.HTTPError(url, 403, "rate limit exceeded", {}, io.BytesIO(b""))
            if url.endswith("/releases/latest"):
                return _FakeResp(b"", url="https://github.com/11wonder/poe2-foundry/releases/tag/v0.2.3")
            if "/releases/expanded_assets/v0.2.3" in url:
                html = (
                    '<a href="/11wonder/poe2-foundry/releases/download/v0.2.3/'
                    'PoE2-Foundry-v0.2.3-all-in-one.zip">zip</a>'
                ).encode("utf-8")
                return _FakeResp(html, url=url)
            raise AssertionError(f"Unexpected URL: {url}")

        with patch.object(updater, "get_local_version", return_value="0.1.1"), \
             patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = updater.check_for_update()

        self.assertTrue(res["ok"])
        self.assertEqual(res["source"], "github_web")
        self.assertTrue(res["has_update"])
        self.assertEqual(res["latest_version"], "0.2.3")
        self.assertEqual(res["asset_name"], "PoE2-Foundry-v0.2.3-all-in-one.zip")
        self.assertEqual(
            res["download_url"],
            "https://github.com/11wonder/poe2-foundry/releases/download/v0.2.3/PoE2-Foundry-v0.2.3-all-in-one.zip",
        )

    def test_api_and_web_fail_never_contacts_mirror(self):
        def fake_urlopen(req, timeout=12):
            url = req.full_url if hasattr(req, "full_url") else str(req)
            if "api.github.com" in url:
                raise urllib.error.HTTPError(url, 403, "rate limit", {}, io.BytesIO(b""))
            if url.startswith("https://github.com/"):
                raise urllib.error.URLError("timed out")
            raise AssertionError(f"Unexpected URL: {url}")

        with patch.object(updater, "get_local_version", return_value="0.1.1"), \
             patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = updater.check_for_update()

        self.assertFalse(res["ok"])
        self.assertFalse(res["can_apply"])

    def test_all_sources_fail(self):
        with patch.object(updater, "get_local_version", return_value="0.1.1"), \
             patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
            res = updater.check_for_update()

        self.assertFalse(res["ok"])
        self.assertEqual(res["current_version"], "0.1.1")
        self.assertIn("GitHub", res["error"])

    def test_github_token_is_never_sent(self):
        with patch.dict(os.environ, {"GITHUB_TOKEN": "ghp_test123"}, clear=False):
            headers = updater._build_api_headers()
        self.assertNotIn("Authorization", headers)

    def test_install_is_disabled(self):
        with self.assertRaises(PermissionError):
            updater.apply_update("https://example.invalid/update.zip")


if __name__ == "__main__":
    unittest.main()
