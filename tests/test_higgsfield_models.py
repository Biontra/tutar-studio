import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio"))
import araclar
import studio


class HiggsfieldModelTests(unittest.TestCase):
    def setUp(self):
        rows = [
            ("WAN-3.0", 9), ("Cinema Studio 4.0", 35), ("Seedance 2.5", 35),
            ("Kling 4.0", 20), ("Wan 3.0 Turbo", 99), ("Wan 3.0.1", 89),
        ]
        html = "<table>" + "".join(
            f"<tr><td>{model}</td><td>720p</td><td>5 s</td><td>{credits}</td><td>—</td></tr>"
            for model, credits in rows
        ) + "</table>"
        fetch = patch("urllib.request.urlopen", side_effect=lambda *a, **kw: io.BytesIO(html.encode()))
        fetch.start()
        self.addCleanup(fetch.stop)
        self.args = {"seconds": 5, "resolution": "720p", "count": 3}

    def test_panel_filters_unknown_models_and_versions(self):
        data = araclar.higgsfield_prices(self.args)
        self.assertEqual(data["prices"], [{"model": "Wan 3.0", "per_clip": 9.0, "total": 27.0}])

    def test_panel_reports_no_exact_match(self):
        self.assertIn("hata", araclar.higgsfield_prices(dict(self.args, seconds=10)))

    def test_chat_uses_the_same_price_filter(self):
        for phrase in ("", "wAn-3.0 için"):
            with self.subTest(phrase=phrase):
                reply = studio.answer("unused", f"Higgsfield {phrase} 5 saniye 720p 3 klip kaç kredi?")
                self.assertIn("Wan 3.0: 9 kredi/klip, 27 kredi toplam", reply["answer"])
                self.assertEqual(len(reply["tools"][0]["result"]["prices"]), 1)

    def test_chat_never_substitutes_a_model(self):
        for phrase in ("Cinema Studio", "Cinema Studio 4.0", "Seedance 2.5", "Seedance 2.0 Mini",
                       "Kling 4.0", "Kling 3.0", "Wan 3.0 Turbo", "Some Unknown Model"):
            with self.subTest(phrase=phrase):
                reply = studio.answer("unused", f"Higgsfield {phrase} 5 saniye 720p kaç kredi?")
                self.assertIn("bulunamadı", reply["answer"])
                self.assertNotIn("kredi/klip", reply["answer"])
                self.assertNotIn("prices", reply["tools"][0]["result"])

    def test_chat_reports_unavailable_member_of_a_comparison(self):
        reply = studio.answer("unused", "Higgsfield Wan 3.0 ile Seedance 2.0 Mini 5 saniye 720p kaç kredi?")
        self.assertIn("Wan 3.0: 9 kredi/klip", reply["answer"])
        self.assertIn("Seedance 2.0 Mini için bu ayarlarda doğrulanmış bir fiyat bulunamadı", reply["answer"])


if __name__ == "__main__":
    unittest.main()
