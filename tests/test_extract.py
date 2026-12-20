import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "backend/src"))
from extract import extract_fallback

D = ("Patiala", "Gaya", "Unnao")

class T(unittest.TestCase):
    def test_brazier_police(self):
        r = extract_fallback("Four members of a family died in Patiala after a coal brazier was lit in a closed room, police said.", D)
        self.assertEqual((r["deaths"], r["district"], r["evidence"]), (4, "Patiala", "official_suspected"))
        self.assertIn("brazier", r["appliance"])
    def test_words_and_geyser(self):
        r = extract_fallback("Two people died in the bathroom of a house in Gaya from a gas geyser.", D)
        self.assertEqual((r["deaths"], r["district"]), (2, "Gaya"))
        self.assertEqual(r["appliance"], "gas geyser")
    def test_no_claims_without_text(self):
        r = extract_fallback("The weather was cold and the market was busy.", D)
        self.assertIsNone(r["deaths"]); self.assertIsNone(r["appliance"]); self.assertIsNone(r["district"])
        self.assertEqual(r["evidence"], "reported_only")
    def test_hindi(self):
        r = extract_fallback("बंद कमरे में अंगीठी जलाकर सोए, तीन की मौत", D)
        self.assertEqual(r["deaths"], 3); self.assertIn("angithi", r["appliance"])
    def test_always_needs_review(self):
        self.assertTrue(extract_fallback("x", D)["needs_review"])

if __name__ == "__main__":
    unittest.main()

