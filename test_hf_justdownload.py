import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import hf_justdownload as ext


class AssetNameTest(unittest.TestCase):
    def test_known_platforms(self):
        cases = {
            ("Windows", "AMD64"): "justdownload-windows-amd64.exe",
            ("Windows", "ARM64"): "justdownload-windows-arm64.exe",
            ("Darwin", "arm64"): "justdownload-darwin-arm64",
            ("Darwin", "x86_64"): "justdownload-darwin-amd64",
            ("Linux", "x86_64"): "justdownload-linux-amd64",
            ("Linux", "aarch64"): "justdownload-linux-arm64",
        }
        for (system, machine), want in cases.items():
            self.assertEqual(ext.asset_name(system, machine), want)
            self.assertIn(want, ext.SHA256)

    def test_unknown_platform(self):
        with self.assertRaises(ext.ExtensionError):
            ext.asset_name("Linux", "riscv64")
        with self.assertRaises(ext.ExtensionError):
            ext.asset_name("FreeBSD", "amd64")


class FakeFetch:
    """Serves data for any URL and counts the calls."""

    def __init__(self, data: bytes):
        self.data = data
        self.calls = []

    def __call__(self, url, timeout):
        self.calls.append(url)
        return io.BytesIO(self.data)


class EnsureBinaryTest(unittest.TestCase):
    name = "justdownload-linux-amd64"

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.dir, ignore_errors=True))
        self.good = b"the real binary"
        patcher = mock.patch.dict(ext.SHA256, {self.name: hashlib.sha256(self.good).hexdigest()})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_downloads_checks_and_reuses(self):
        fetch = FakeFetch(self.good)
        log = io.StringIO()
        path = ext.ensure_binary(self.dir, self.name, fetch=fetch, log=log)
        self.assertEqual(path.read_bytes(), self.good)
        self.assertEqual(fetch.calls, [ext.RELEASE_URL + self.name])
        self.assertIn("Downloading justdownload", log.getvalue())

        again = ext.ensure_binary(self.dir, self.name, fetch=fetch, log=log)
        self.assertEqual(again, path)
        self.assertEqual(len(fetch.calls), 1, "a checked binary must not be downloaded again")

    def test_wrong_bytes_are_never_kept(self):
        with self.assertRaises(ext.ExtensionError) as err:
            ext.ensure_binary(self.dir, self.name, fetch=FakeFetch(b"tampered"), log=io.StringIO())
        self.assertIn("it was not run", str(err.exception))
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_a_changed_binary_is_replaced(self):
        (self.dir / self.name).write_bytes(b"changed on disk")
        fetch = FakeFetch(self.good)
        path = ext.ensure_binary(self.dir, self.name, fetch=fetch, log=io.StringIO())
        self.assertEqual(path.read_bytes(), self.good)
        self.assertEqual(len(fetch.calls), 1)

    def test_download_failure(self):
        def fail(url, timeout):
            raise OSError("connection refused")

        with self.assertRaises(ext.ExtensionError) as err:
            ext.ensure_binary(self.dir, self.name, fetch=fail, log=io.StringIO())
        self.assertIn("could not download", str(err.exception))
        self.assertEqual(list(self.dir.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
