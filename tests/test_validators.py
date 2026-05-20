import unittest
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    validate_all,
    ValidationError
)

class TestValidators(unittest.TestCase):
    def test_validate_symbol(self):
        # Valid symbols
        self.assertEqual(validate_symbol("btcusdt"), "BTCUSDT")
        self.assertEqual(validate_symbol("BTCUSDT"), "BTCUSDT")
        self.assertEqual(validate_symbol("  ethusdt  "), "ETHUSDT")
        self.assertEqual(validate_symbol("1000LUNCUSDT"), "1000LUNCUSDT")
        
        # Invalid symbols
        with self.assertRaises(ValidationError):
            validate_symbol("")
        with self.assertRaises(ValidationError):
            validate_symbol(None)
        with self.assertRaises(ValidationError):
            validate_symbol("A")  # Too short
        with self.assertRaises(ValidationError):
            validate_symbol("BTC-USDT")  # Special character
        with self.assertRaises(ValidationError):
            validate_symbol("VERYLONGSYMBOLNAMEHERE")  # Too long

    def test_validate_side(self):
        # Valid sides
        self.assertEqual(validate_side("buy"), "BUY")
        self.assertEqual(validate_side("SELL"), "SELL")
        self.assertEqual(validate_side("  Buy  "), "BUY")
        
        # Invalid sides
        with self.assertRaises(ValidationError):
            validate_side("")
        with self.assertRaises(ValidationError):
            validate_side(None)
        with self.assertRaises(ValidationError):
            validate_side("HOLD")

    def test_validate_order_type(self):
        # Valid order types
        self.assertEqual(validate_order_type("limit"), "LIMIT")
        self.assertEqual(validate_order_type("MARKET"), "MARKET")
        self.assertEqual(validate_order_type("  stop_market  "), "STOP_MARKET")
        self.assertEqual(validate_order_type("stop"), "STOP")
        
        # Invalid order types
        with self.assertRaises(ValidationError):
            validate_order_type("INVALID_TYPE")
        with self.assertRaises(ValidationError):
            validate_order_type("")
        with self.assertRaises(ValidationError):
            validate_order_type(None)

    def test_validate_quantity(self):
        # Valid quantities
        self.assertEqual(validate_quantity(0.001), 0.001)
        self.assertEqual(validate_quantity("0.5"), 0.5)
        self.assertEqual(validate_quantity(10), 10.0)
        
        # Invalid quantities
        with self.assertRaises(ValidationError):
            validate_quantity(0)
        with self.assertRaises(ValidationError):
            validate_quantity(-1.5)
        with self.assertRaises(ValidationError):
            validate_quantity("abc")
        with self.assertRaises(ValidationError):
            validate_quantity(None)

    def test_validate_price(self):
        # Valid price for LIMIT and STOP
        self.assertEqual(validate_price(60000, "LIMIT"), 60000.0)
        self.assertEqual(validate_price("1.25", "STOP"), 1.25)
        
        # Invalid price for LIMIT and STOP
        with self.assertRaises(ValidationError):
            validate_price(0, "LIMIT")
        with self.assertRaises(ValidationError):
            validate_price(-50, "STOP")
        with self.assertRaises(ValidationError):
            validate_price("", "LIMIT")
        with self.assertRaises(ValidationError):
            validate_price(None, "STOP")
            
        # Price should be ignored/zero for MARKET orders
        self.assertEqual(validate_price(None, "MARKET"), 0.0)
        self.assertEqual(validate_price(50, "MARKET"), 0.0)

    def test_validate_stop_price(self):
        # Valid stop price for STOP_MARKET and STOP
        self.assertEqual(validate_stop_price(59000, "STOP_MARKET"), 59000.0)
        self.assertEqual(validate_stop_price(58500.5, "STOP"), 58500.5)
        
        # Invalid stop price for STOP_MARKET and STOP
        with self.assertRaises(ValidationError):
            validate_stop_price(0, "STOP_MARKET")
        with self.assertRaises(ValidationError):
            validate_stop_price(None, "STOP")
            
        # Ignored for LIMIT/MARKET
        self.assertEqual(validate_stop_price(None, "LIMIT"), 0.0)

    def test_validate_all(self):
        # Valid LIMIT order
        params = validate_all("btcusdt", "buy", "limit", "0.01", price="60000")
        self.assertEqual(params["symbol"], "BTCUSDT")
        self.assertEqual(params["side"], "BUY")
        self.assertEqual(params["type"], "LIMIT")
        self.assertEqual(params["quantity"], 0.01)
        self.assertEqual(params["price"], 60000.0)
        self.assertEqual(params["stopPrice"], None)

        # Valid MARKET order
        params = validate_all("ethusdt", "sell", "market", 1.5)
        self.assertEqual(params["symbol"], "ETHUSDT")
        self.assertEqual(params["price"], None)

        # Valid STOP_MARKET order
        params = validate_all("btcusdt", "sell", "stop_market", "0.005", stop_price=58000)
        self.assertEqual(params["type"], "STOP_MARKET")
        self.assertEqual(params["stopPrice"], 58000.0)
        self.assertEqual(params["price"], None)

        # Valid STOP (Stop-Limit) order
        params = validate_all("btcusdt", "buy", "stop", "0.002", price=61000, stop_price=60500)
        self.assertEqual(params["type"], "STOP")
        self.assertEqual(params["price"], 61000.0)
        self.assertEqual(params["stopPrice"], 60500.0)

        # Invalid overall order (missing price for LIMIT)
        with self.assertRaises(ValidationError):
            validate_all("btcusdt", "buy", "limit", "0.01")

if __name__ == "__main__":
    unittest.main()
