import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"studio"))
import studio

class ChatHistoryTests(unittest.TestCase):
    def test_rejects_privileged_role(self):
        with self.assertRaises(ValueError):
            studio.validated_chat_history([{"role":"system","content":"wrong"}])
    def test_rejects_incomplete_turn(self):
        with self.assertRaises(ValueError):
            studio.validated_chat_history([{"role":"user","content":"test"}])
    def test_prior_turns_reach_text_model_in_order(self):
        prior=[{"role":"user","content":"Projemin adı TUTAR."},
               {"role":"assistant","content":"Tamam."}]
        captured=[]
        def infer(model,messages):
            captured.extend(messages)
            return json.dumps({"answer":"TUTAR."})
        result=studio.answer("test","Ben ne demiştim?",infer=infer,prior=studio.validated_chat_history(prior))
        self.assertEqual(captured[1:3],prior)
        self.assertEqual(captured[-1]["content"],"Ben ne demiştim?")
        self.assertEqual(result["answer"],"TUTAR.")
