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

    def test_known_model_does_not_silently_replace_unknown_variant(self):
        answer = studio.answer("qwen", "Wan 3.0 ve Kling 4.0 arasında genel karakteri koruma farkı kaç yüzde puan?")
        self.assertIn("Kling 4.0", answer["answer"])
        self.assertNotIn("Fark:", answer["answer"])
        self.assertEqual(answer["tools"], [])

    def test_exact_seedance_variant_only(self):
        answer = studio.answer("qwen", "Seedance 2.0 Mini ile Seedance 2.5 ortak komutlarda karakteri koruma farkı kaç yüzde puan?")
        self.assertIn("Seedance 2.5", answer["answer"])
        self.assertEqual(answer["tools"], [])

    def test_difference_is_computed_for_same_metric_only(self):
        question = ("Wan 3.0 ve Grok Video v1.5 Lite: komutu uygulama yüzdesi ve ortak komutlarda "
                    "karakteri koruma oranı için aradaki fark kaç yüzde puan?")
        answer = studio.answer("qwen", question)
        self.assertIn("Komutu uygulama · Fark: 0,9 yüzde puan", answer["answer"])
        self.assertIn("Ortak komutlarda karakteri koruma · Fark: 2,5 yüzde puan", answer["answer"])
        self.assertEqual(len(answer["tools"]), 4)

    def test_one_model_two_different_metrics_not_subtracted(self):
        answer = studio.answer("qwen", "Wan 3.0 için komutu uygulama oranı ve genel karakteri koruma oranı arasındaki fark kaç?")
        self.assertNotIn("Fark:", answer["answer"])
        self.assertEqual(len(answer["tools"]), 2)

    def test_checklist_still_works_if_model_disconnects(self):
        from http.client import RemoteDisconnected
        def offline(*_):
            raise RemoteDisconnected()
        answer = studio.answer("qwen", "Zor seviye el ve parmak kontrolü için bir örnek getir.", infer=offline)
        self.assertEqual(answer["tools"][0]["arguments"], {"kategori":"el-parmak","zorluk":3})
        self.assertEqual(answer["tools"][0]["result"]["id"], "bio-108")
        self.assertEqual(answer["tools"][0]["source"], "validated_input")

    def test_wrong_model_checklist_parameters_are_not_executed(self):
        answer = studio.answer("llama", "Zor seviye el ve parmak kontrolü için bir örnek getir.",
                               infer=lambda *_: '{"tool_calls":[{"name":"kontrol_ornegi_getir","arguments":{"kategori":"yüz-kimlik","zorluk":1}}]}')
        self.assertEqual([t["arguments"] for t in answer["tools"]], [{"kategori":"el-parmak","zorluk":3}])
        self.assertIn("Açık örnek", answer["answer"])
