from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"studio"))
import studio
import benchmark_answers

class ComparisonContext(unittest.TestCase):
    prev=[{"role":"user","content":"Wan 3.0 ile Grok Video v1.5 Lite arasında ne fark var?"},{"role":"assistant","content":"Wan 3.0 ile Grok Video v1.5 Lite farklı modeller."}]
    def answer(self,q,prior=None):
        return studio.answer("qwen",q,prior=self.prev if prior is None else prior,infer=lambda *_:self.fail("unexpected model call"))
    def test_single_ambiguous_referent(self):
        result=self.answer("Peki onun skoru kaç?")
        self.assertIn("Hangi modeli",result["answer"])
        self.assertIn("Wan 3.0",result["answer"])
        self.assertIn("Grok Video",result["answer"])
        self.assertEqual(result["tools"],[])
    def test_rank_without_metric(self):
        self.assertIn("Hangi ölçüt",self.answer("En iyi hangisi?")["answer"])
        self.assertIn("Hangi modelleri",self.answer("Hangisi daha iyi?",prior=[])["answer"])
        self.assertFalse(self.answer("Wan 3.0 ile Grok Video v1.5 Lite hangisi daha iyi?")["tools"])
    def test_rank_with_same_metric_and_context(self):
        result=self.answer("Ortak komutlarda karakteri korumada hangisi daha iyi?")
        args=[r["arguments"] for r in result["tools"]]
        self.assertEqual({r["model"] for r in args},{"wan3_0","grok_video_v15_lite"})
        self.assertEqual({r["olcut"] for r in args},{"ortak_komut_tuttu_yuzde"})
        self.assertIn("252/275",result["answer"])
        self.assertIn("225/239",result["answer"])
        self.assertIn("yüksek: Grok",result["answer"])
        self.assertIn("farklı sayıda",result["answer"])
    def test_score_followup_with_one_model(self):
        old=[{"role":"user","content":"Wan 3.0 genel karakteri koruma oranı kaç?"},{"role":"assistant","content":"Wan 3.0: %92,1 (281/305)."}]
        self.assertIn("%90,9",self.answer("Peki komutu uygulama oranı kaç?",prior=old)["answer"])
    def test_ranking_includes_sample_count(self):
        r=benchmark_answers.resolve("Komutu uygulama oranına göre en iyi model hangisi?")
        self.assertRegex(r["answer"],r"\(\d+/\d+\)")
        self.assertTrue(all("payda" in x for x in r["tools"][0]["result"]))
    def test_bare_model_names_are_not_a_global_rank(self):
        r=self.answer("Wan ile Grok arasında komutu uygulamada hangisi daha iyi?")
        self.assertFalse(r["tools"])
        self.assertIn("tam sürüm",r["answer"])
    def test_general_comparison_not_routed(self):
        self.assertIsNone(benchmark_answers.resolve("Elma ile muz hangisi daha iyi?"))
