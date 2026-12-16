"""Offline tests for size labels and release asset matching."""

import unittest
from unittest.mock import Mock, patch

import installer


def _asset(name, size=1024):
    return {
        "name": name,
        "size": size,
        "browser_download_url": f"https://github.com/example/demo/releases/download/v1/{name}",
    }


class FormatBytesTests(unittest.TestCase):
    def test_reports_unknown_or_nonpositive_sizes(self):
        for value in (None, 0, -1):
            with self.subTest(value=value):
                self.assertEqual(installer.format_bytes(value), "—")

    def test_binary_unit_boundaries(self):
        cases = (
            (1, "1 B"),
            (1023, "1023 B"),
            (1024, "1 KB"),
            (1024**2, "1 MB"),
            (3 * 1024**3 // 2, "1.5 GB"),
            (1024**4, "1.0 TB"),
        )
        for size, expected in cases:
            with self.subTest(size=size):
                self.assertEqual(installer.format_bytes(size), expected)


class ReleaseAssetTests(unittest.TestCase):
    def _probe(self, assets):
        response = Mock(status_code=200)
        response.json.return_value = {"tag_name": "v1", "name": "Example release", "assets": assets}
        # Replace both the API request and header builder so this stays local
        # and cannot read any credentials from the test environment.
        with patch.object(installer, "_release_headers", return_value={}), patch.object(
            installer.requests, "get", return_value=response
        ):
            return installer.probe_release(
                {"full_name": "example/demo", "name": "Demo"}, profile={"arch": "arm64"}
            )

    def test_prefers_explicit_apple_silicon_archive(self):
        native = _asset("demo-macos-arm64.zip", size=4096)
        result = self._probe([
            _asset("demo-windows-arm64.zip"),
            _asset("demo-macos-intel.dmg"),
            _asset("demo-macos-universal.dmg"),
            native,
        ])

        self.assertTrue(result["compatible"])
        self.assertEqual(result["asset_name"], native["name"])
        self.assertEqual(result["asset_size"], 4096)
        self.assertEqual(result["install_method"], "zip")
        self.assertEqual(result["tag_name"], "v1")

    def test_generic_archive_without_platform_hint_is_not_selected(self):
        result = self._probe([_asset("demo.zip")])

        self.assertFalse(result["compatible"])
        self.assertEqual(result["asset_name"], "demo.zip")
        self.assertNotIn("install_method", result)


if __name__ == "__main__":
    unittest.main()
