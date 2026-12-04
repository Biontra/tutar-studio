import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"studio"))
import benchmark_answers
import studio


class ConversationRouting(unittest.TestCase):
    def test_discount_is_not_a_benchmark(self):
        self.assertIsNone(benchmark_answers.resolve("Yüzde 10 indirim 200 lirada ne eder?"))
        r=studio.answer("example","Yüzde 10 indirim 200 lirada ne eder?",infer=lambda *_: '{"answer":"20 TL indirim, 180 TL ödersin."}')
        self.assertIn("180 TL",r["answer"])
        self.assertEqual(r["tools"],[])

    def test_unverified_score_is_still_blocked(self):
        r=benchmark_answers.guard_model_reply("Bu model %99 test başarısına sahip.",[],"Kling benchmark hakkında bilgi ver")
        self.assertEqual(r,benchmark_answers.NO_DATA)
        self.assertIn("doğrulanmış",benchmark_answers.resolve("Kling 4.0 karakteri koruma oranı kaç?")["answer"])

    def test_natural_character_retention_question(self):
        r=benchmark_answers.resolve("Kling 3.0 karakteri ne kadar koruyor?")
        self.assertEqual(r["tools"][0]["arguments"],{"model":"kling3_0","olcut":"tuttu_yuzde"})

    def test_model_profile_shows_only_documented_scores(self):
        r=benchmark_answers.resolve("Kling 3.0 hakkında ne biliyorsun?")
        self.assertEqual({t["arguments"]["olcut"] for t in r["tools"]},{"tuttu_yuzde","yapti_yuzde"})

    def test_no_fake_repeat(self):
        question="Bana bir örnek senaryo ver"
        r=studio.answer("example",question,infer=lambda *_:json.dumps({"answer":question}))
        self.assertNotEqual(r["answer"],question)
        self.assertEqual(r["tools"],[])

    def test_documented_product_capabilities(self):
        r=studio.answer("example","Bir klibi analiz etmek için ne yükleyeyim?",infer=lambda *_:self.fail("unexpected model call"))
        self.assertIn("referans görselini",r["answer"])

    def test_general_number_without_metrics(self):
        self.assertEqual(benchmark_answers.guard_model_reply("Türkiye’nin 81 ili var.",[],"Türkiye’nin kaç ili var?"),"Türkiye’nin 81 ili var.")

if __name__=="__main__":unittest.main()
