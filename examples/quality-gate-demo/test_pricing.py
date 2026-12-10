import unittest
from pricing import apply_discount

class PricingTest(unittest.TestCase):
    def test_twenty_percent_off(self):
        self.assertEqual(apply_discount(50, 20), 40)

if __name__ == "__main__":
    unittest.main()
