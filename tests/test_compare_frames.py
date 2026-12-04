import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('frame_comparison', Path(__file__).resolve().parents[1] / 'studio' / 'frame_compare.py')
comparison = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparison)

class CompareFramesTests(unittest.TestCase):
    def sample(self):
        return {name: {'durum': 'gorulmuyor', 'kanit': 'İkinci karede görünmüyor.'} for name in comparison.FIELDS}

    def test_accepts_all_three_observations(self):
        self.assertEqual(comparison.validate(self.sample()), self.sample())

    def test_rejects_missing_field_and_unsupported_conclusion(self):
        bad = self.sample()
        del bad['aksesuar']
        with self.assertRaises(ValueError):
            comparison.validate(bad)
        bad = self.sample()
        bad['sac']['durum'] = 'ayni_kisi'
        with self.assertRaises(ValueError):
            comparison.validate(bad)

    def test_requires_image_evidence(self):
        bad = self.sample()
        bad['kiyafet']['kanit'] = '  '
        with self.assertRaises(ValueError):
            comparison.validate(bad)

    def test_does_not_copy_visible_reference_into_cropped_frame(self):
        result = comparison.color_comparison(comparison.parse_colors("pink, white, blue"), comparison.parse_colors("hidden hidden hidden"))
        self.assertTrue(all(row["durum"] == "gorulmuyor" for row in result.values()))

    def test_marks_changed_accessory_without_changing_other_fields(self):
        result = comparison.color_comparison(comparison.parse_colors("pink white blue"), comparison.parse_colors("pink white red"))
        self.assertEqual([result[k]["durum"] for k in comparison.FIELDS], ["korundu", "korundu", "degisti"])
