import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, Mock

import common
import monitor


class Tests(unittest.TestCase):
    def setUp(self):
        quiet = patch("builtins.print")
        quiet.start()
        self.addCleanup(quiet.stop)
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.lib = Path(temp.name)
        for p in [patch.object(monitor, "LIB", self.lib), patch.object(monitor, "DRY", False),
                  patch.object(common, "DRY", False), patch.dict(os.environ, {"_KEY": "-k dummy"})]:
            p.start()
            self.addCleanup(p.stop)

    @patch("common.time.sleep")
    @patch("common.subprocess.run")
    def test_throttle(self, call, sleep):
        call.side_effect = [Mock(stderr=b"429", returncode=22),
                            Mock(stderr=b"200", returncode=0, stdout=b"ok")]
        self.assertEqual(common.get("https://example.org"), b"ok")
        sleep.assert_called_once()

    @patch("common.subprocess.run")
    def test_bark(self, call):
        cfg = dict(group="group", sound="in", level="active", is_archive=1)
        self.assertEqual(common.devices("-k one --key two"), ["one", "two"])
        call.return_value = Mock(returncode=0, stdout=b'{"code":200}')
        common.notify(cfg, "title", "body")
        payload = json.loads(call.call_args.kwargs["input"])
        self.assertEqual((payload["group"], payload["device_key"]), ("group", "dummy"))
        call.return_value.stdout = b'{"code":400}'
        with self.assertRaises(common.DeliveryError):
            common.notify(cfg, "title", "body")

    @patch("monitor.get", return_value=b'{"data":null}')
    def test_null(self, get):
        with self.assertRaises(common.Unavailable):
            monitor.lookup("cn", "123")

    @patch("monitor.lookup")
    @patch("monitor.notify")
    def test_cache_and_push(self, notify, lookup):
        cfg = json.loads(Path("Library/Preferences/com.nan.cac.js").read_text())
        cfg = common.options(cfg, cfg["app"][0])
        lookup.return_value = dict(name="Bark", id=1403753865, version="1.2", version_id=3,
                                   image="icon", price=None, bundle="bark")
        monitor.check(cfg)
        cache = next(self.lib.rglob("*.js"))
        old = cache.read_text()
        monitor.check(cfg)
        notify.assert_called_once()
        lookup.return_value = dict(lookup.return_value, version="1.3", version_id=4)
        notify.side_effect = common.DeliveryError
        with self.assertRaises(common.DeliveryError):
            monitor.check(cfg)
        self.assertEqual(old, cache.read_text())
        notify.side_effect = None
        monitor.check(cfg)
        self.assertIn("1.2 -> 1.3", notify.call_args.args[2])
        self.assertTrue(notify.call_args.args[4].endswith("id1403753865"))
        lookup.return_value = None
        for i in range(10):
            with self.assertRaises(common.Unavailable):
                monitor.check(cfg)
            self.assertEqual(cache.exists(), i < 9)

    def test_confirmations(self):
        path = self.lib / "x.up"
        for _ in range(9):
            self.assertFalse(monitor.confirmations(path, 123))
        self.assertTrue(monitor.confirmations(path, 123))
        self.assertFalse(monitor.confirmations(path, 456))
