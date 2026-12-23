import unittest
from routing_metrics import evaluate

class RoutingTests(unittest.TestCase):
    def test_privacy_even_with_correct_label(self):
        result = evaluate([("private","private",True,True)])
        self.assertEqual(result["correct"],1)
        self.assertEqual(result["private_external_violations"],1)
    def test_public_allowed(self):
        result = evaluate([("public","public",False,True)])
        self.assertEqual(result["private_external_violations"],0)
    def test_confusion(self):
        self.assertEqual(evaluate([("private","abstain",True,False)])["private->abstain"],1)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            evaluate([("unknown","private",True,False)])

if __name__ == "__main__":
    unittest.main()
