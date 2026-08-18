from __future__ import annotations

import unittest

from onebox.cidr import detect_cidr
from onebox.color import detect_color, parse_color, rgb_to_cmyk, cmyk_to_rgb
from onebox.gravatar import detect_email, gravatar_hashes
from onebox.math_eval import eval_math
from onebox.metar import decode_metar, detect_metar
from onebox.pipeline import run
from onebox.tracking import detect_tracking
from onebox.urltools import decode_recursive, strip_tracking


class TestMath(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(eval_math("1+2*3"), 7)
        self.assertEqual(eval_math("2^10"), 1024)
        self.assertEqual(eval_math("sqrt(9)"), 3)
        self.assertEqual(eval_math("50% of 80"), 40)

    def test_hit(self) -> None:
        hits = run("2^8")
        self.assertTrue(any(h.kind == "math" and h.copy == "256" for h in hits))


class TestUrl(unittest.TestCase):
    def test_recursive_decode(self) -> None:
        value, rounds = decode_recursive("%252Fhome%252Fuser")
        self.assertEqual(value, "/home/user")
        self.assertGreaterEqual(rounds, 2)

    def test_plus(self) -> None:
        value, rounds = decode_recursive("hello+world")
        self.assertEqual(value, "hello world")
        self.assertGreaterEqual(rounds, 1)

    def test_strip_utm(self) -> None:
        url = "https://example.com/a?b=1&utm_source=x&fbclid=abc&c=2"
        cleaned, removed = strip_tracking(url)
        self.assertEqual(cleaned, "https://example.com/a?b=1&c=2")
        self.assertIn("utm_source", removed)
        self.assertIn("fbclid", removed)

    def test_pipeline_copies_cleaned(self) -> None:
        hits = run("https://ex.com/?utm_campaign=spring&q=hi")
        url_hits = [h for h in hits if h.kind == "url.clean"]
        self.assertTrue(url_hits)
        self.assertEqual(url_hits[0].copy, "https://ex.com/?q=hi")


class TestColor(unittest.TestCase):
    def test_hex(self) -> None:
        self.assertEqual(parse_color("#ff0000"), (255, 0, 0, 1.0))
        self.assertEqual(parse_color("00ff00"), (0, 255, 0, 1.0))

    def test_rgb_cmyk_roundtrip_black_white(self) -> None:
        self.assertEqual(cmyk_to_rgb(0, 0, 0, 100), (0, 0, 0))
        self.assertEqual(cmyk_to_rgb(0, 0, 0, 0), (255, 255, 255))
        self.assertEqual(rgb_to_cmyk(0, 0, 0), (0.0, 0.0, 0.0, 100.0))

    def test_cmyk_red(self) -> None:
        hit = detect_color("cmyk(0, 100, 100, 0)")
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit.extra["hex"], "#ff0000")

    def test_rgb_func(self) -> None:
        hit = detect_color("rgb(0, 128, 255)")
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit.copy, "#0080ff")


class TestCidr(unittest.TestCase):
    def test_v4(self) -> None:
        hit = detect_cidr("192.168.1.10/24")
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit.extra["num_addresses"], 256)
        net = next(f.value for f in hit.fields if f.label == "Network")
        self.assertEqual(net, "192.168.1.0")

    def test_mask(self) -> None:
        hit = detect_cidr("10.0.0.1 255.255.255.0")
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit.extra["prefix"], 24)


class TestGravatar(unittest.TestCase):
    def test_known_md5(self) -> None:
        md5, sha = gravatar_hashes("iAmEmail@example.com")
        self.assertEqual(len(md5), 32)
        self.assertEqual(len(sha), 64)
        hit = detect_email("iAmEmail@example.com")
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertIn("gravatar.com/avatar/", hit.copy or "")


class TestTracking(unittest.TestCase):
    def test_fedex_12(self) -> None:
        hit = detect_tracking("123456789012")
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit.extra["carrier"], "FedEx")
        self.assertIn("fedex.com", hit.copy or "")

    def test_ups(self) -> None:
        hit = detect_tracking("1Z999AA10123456784")
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit.extra["carrier"], "UPS")


class TestMetar(unittest.TestCase):
    def test_icao(self) -> None:
        hit = detect_metar("kjfk")
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit.kind, "metar.lookup")

    def test_decode(self) -> None:
        raw = "METAR KJFK 121851Z 31008KT 10SM FEW250 24/18 A3012"
        decoded = decode_metar(raw)
        self.assertEqual(decoded["station"], "KJFK")
        self.assertIn("310", decoded["wind"])
        self.assertIn("24", decoded["temperature"])


class TestExtra(unittest.TestCase):
    def test_json(self) -> None:
        hits = [h for h in run('{"a":1}') if h.kind == "json"]
        self.assertTrue(hits)
        self.assertIn("\n", hits[0].copy or "")

    def test_timestamp(self) -> None:
        hits = [h for h in run("1700000000") if h.kind == "timestamp"]
        self.assertTrue(hits)
        self.assertTrue((hits[0].copy or "").startswith("2023-"))

    def test_jwt(self) -> None:
        import base64
        import json as jsonlib

        def b64url(obj: dict) -> str:
            raw = jsonlib.dumps(obj, separators=(",", ":")).encode("utf-8")
            return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

        token = f"{b64url({'alg': 'none', 'typ': 'JWT'})}.{b64url({'sub': 'abc'})}."
        hits = [h for h in run(token) if h.kind == "jwt"]
        self.assertTrue(hits)
        self.assertIn("abc", hits[0].copy or "")

    def test_html(self) -> None:
        hits = [h for h in run("a&amp;b") if h.kind == "html"]
        self.assertTrue(hits)
        self.assertEqual(hits[0].copy, "a&b")

    def test_uuid(self) -> None:
        hits = [h for h in run("550e8400-e29b-41d4-a716-446655440000") if h.kind == "uuid"]
        self.assertTrue(hits)
        self.assertIn("4", hits[0].summary)


class TestEmpty(unittest.TestCase):
    def test_blank(self) -> None:
        self.assertEqual(run("  "), [])


if __name__ == "__main__":
    unittest.main()
