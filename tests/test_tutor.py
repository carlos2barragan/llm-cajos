import unittest
from cajos.chat.tutor import tutoring


class TutorTest(unittest.TestCase):
    def test_modes_and_followup(self):
        for mode in ("pista", "ejemplo", "práctica"):
            question = f"/forja {mode}\nSuma"
            self.assertIn(mode, tutoring(question, []))
            self.assertIn(mode, tutoring("¿Por qué?", [question]))
            self.assertEqual("", tutoring("/normal", [question]))
            self.assertEqual("", tutoring("Hola", [question, "/normal"]))

    def test_normal_chat(self):
        self.assertEqual("", tutoring("Hola", []))
        self.assertEqual("", tutoring("/forja desconocido", []))