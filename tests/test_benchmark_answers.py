import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio"))
import studio


class BenchmarkAnswerTests(unittest.TestCase):
    def test_invalid_seedance_metric_cannot_leak_invented_numbers(self):
        guesses = iter([
            {"tool_calls": [{"name": "sonuc_getir", "arguments": {
                "model": "seedance_2_0_mini", "olcut": "hareket-doğruluğu"}}]},
            {"answer": "Raporlanan değer %98,3 (123 kontrol)."},
        ])
        answer = studio.answer("qwen", "Seedance 2.0 Mini’nin hareketi uygulama yüzdesini dipnotta kullanacağım. Raporlanan değeri ve onu oluşturan kontrol sayısını verir misin?",
                               infer=lambda *_: json.dumps(next(guesses)))
        self.assertIn("%95,5", answer["answer"])
        self.assertIn("21/22", answer["answer"])
        self.assertNotIn("98,3", answer["answer"])

    def test_grok_two_metrics_are_looked_up_separately(self):
        answer = studio.answer("qwen", "Grok Video v1.5 Lite için tek satır hazırlıyorum: önce komuta uyma yüzdesi, sonra ortak komutlarda karakteri koruma yüzdesi. İkisini ayrı etiketle.",
                               infer=lambda *_: '{"answer":"İki ölçüt de %89."}')
        self.assertNotIn("%89", answer["answer"])
        self.assertIn("%90,0", answer["answer"])
        self.assertIn("%94,1", answer["answer"])
        self.assertEqual([call["arguments"]["olcut"] for call in answer["tools"]],
                         ["yapti_yuzde", "ortak_komut_tuttu_yuzde"])

    def test_model_cannot_use_an_unresolved_measurement_call(self):
        probe = {"tool_calls": [{"name": "sonuc_getir", "arguments": {
            "model": "wan3_0", "olcut": "tuttu_yuzde"}}]}
        answer = studio.answer("qwen", "Bu klibi nasıl değerlendirebilirim?",
                               infer=lambda *_: json.dumps(probe))
        self.assertEqual(answer["tools"], [])
        self.assertIn("Hangi ölçüt", answer["answer"])

    def test_model_cannot_insert_an_unverified_number_in_free_text(self):
        reply = studio.answer("qwen", "Bu klibi nasıl değerlendirebilirim?",
                              infer=lambda *_: '{"answer":"%98,3 ve 123 kontrol."}')
        self.assertNotIn("98,3", reply["answer"])

    def test_partial_measurement_explains_missing_metric(self):
        reply = studio.answer("qwen", "Wan 3.0 için komutu uygulama oranı ve kare hızı kaç?")
        self.assertIn("%90,9", reply["answer"])
        self.assertIn("Kare hızı için doğrulanmış TUTAR verisi yok", reply["answer"])

    def test_a_failed_lookup_does_not_display_free_numbers(self):
        from unittest.mock import patch
        with patch("araclar.cagir", return_value={"hata": "unavailable"}):
            reply = studio.answer("qwen", "Wan 3.0 karakteri koruma oranı kaç?",
                                  infer=lambda *_: '{"answer":"%999"}')
        self.assertIn("doğrulanmış TUTAR verisi yok", reply["answer"])
        self.assertNotIn("%", reply["answer"])
