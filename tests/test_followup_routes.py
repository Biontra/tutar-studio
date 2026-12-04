import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"studio"))
import studio
import chat_replies

class FollowupRoutes(unittest.TestCase):
    def answer(self,q,prior=()):
        return studio.answer("qwen",q,prior=prior,infer=lambda *_:self.fail("unexpected model call"))
    def test_conversion_variants(self):
        for q,a in [("İki buçuk saat kaç dakika?","150 dakika."),("1 saat 45 dakika kaç dakika eder?","105 dakika."),("2,25 saat kaç dk?","135 dakika."),("Yarım gün kaç saat?","12 saat.")]:
            self.assertEqual(self.answer(q)["answer"],a)
        self.assertIsNone(chat_replies.everyday("Bir klip 5 saniye olursa kaç kredi?"))
    def test_plate_variants(self):
        for q,a in [("Türkiye’nin plaka kodu 34 olan ili hangisi?","İstanbul"),("06 nerenin plakası?","Ankara"),("81 plaka hangi il?","Düzce")]:
            self.assertIn(a,self.answer(q)["answer"])
        self.assertIn("değil",self.answer("99 nerenin plakası?")["answer"])
    def test_followup_remembers_unambiguous_model(self):
        prior=[{"role":"user","content":"Wan 3.0’ın genel karakteri koruma oranı kaç?"},{"role":"assistant","content":"Wan 3.0 · Genel karakteri koruma: %92,1 (281/305)."}]
        r=self.answer("Peki komutu uygulama oranı kaç?",prior)
        self.assertEqual(r["tools"][0]["arguments"],{"model":"wan3_0","olcut":"yapti_yuzde"})
    def test_followup_does_not_guess_between_two_models(self):
        prior=[{"role":"user","content":"Wan 3.0 ile Kling 3.0 arasında karakteri koruma farkı kaç?"},{"role":"assistant","content":"Bu iki model farklı sonuçlar aldı."}]
        r=self.answer("Peki komutu uygulama oranı kaç?",prior)
        self.assertFalse(r["tools"]);self.assertIn("Hangi",r["answer"])
    def test_audio_purpose_and_scenario(self):
        self.assertIn("sesini",self.answer("Sen klip yüklediğimde içindeki konuşmayı da analiz eder misin?")["answer"])
        self.assertIn("analiz etmez",self.answer("Bir video yüklesem müziğini dinler misin?")["answer"])
        self.assertIn("Klip olmadan",self.answer("Klibi yüklemedim ama hangi saniyede ceket değişti?")["answer"])
        self.assertIn("karşılaştırmak",self.answer("TUTAR Studio neden yapıldı?")["answer"])
        r=self.answer("Yüzü önce görünen sonra kapüşonla gizlenen bir karakter için iki cümlelik özgün test senaryosu yaz.")
        self.assertIn("yüzünü örter",r["answer"]);self.assertFalse(r["tools"])
