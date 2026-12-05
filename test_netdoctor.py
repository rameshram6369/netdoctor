"""Small tests for the decision logic. Run: python -m unittest -v"""
import unittest
import netdoctor as nd


class Logic(unittest.TestCase):
    def test_all_pass(self):
        res = [(k, True, "x") for k, _ in nd.LAYERS]
        self.assertIsNone(nd.first_failure(res))

    def test_dns_is_first_failure(self):
        res = [("ip", True, ""), ("gateway", True, ""), ("internet", True, ""),
               ("dns", False, ""), ("https", False, "")]
        self.assertEqual(nd.first_failure(res), "dns")

    def test_every_layer_has_advice(self):
        for key, _ in nd.LAYERS:
            self.assertIn(key, nd.ADVICE)

    def test_simulated_gateway_fault(self):
        res = nd.run_checks("gateway")
        self.assertEqual(nd.first_failure(res), "gateway")

    def test_ticket_mentions_cause(self):
        res = nd.run_checks("dns")
        self.assertIn("4. DNS name lookup failed first", nd.ticket_note(res, "dns"))


if __name__ == "__main__":
    unittest.main()
