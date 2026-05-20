import unittest
from unittest.mock import patch, MagicMock
import hmac
import hashlib
from urllib.parse import parse_qs, urlparse
import requests

from bot.client import (
    BinanceFuturesClient,
    BinanceAPIError,
    BinanceNetworkError,
    BinanceError
)

class TestBinanceFuturesClient(unittest.TestCase):
    def setUp(self):
        self.api_key = "test_api_key"
        self.api_secret = "test_api_secret"
        self.client = BinanceFuturesClient(
            api_key=self.api_key,
            api_secret=self.api_secret,
            base_url="https://testnet.binancefuture.com"
        )

    def test_client_initialization(self):
        self.assertEqual(self.client.api_key, self.api_key)
        self.assertEqual(self.client.api_secret, self.api_secret)
        self.assertEqual(self.client.base_url, "https://testnet.binancefuture.com")

    def test_generate_signature(self):
        query_string = "symbol=LTCUSDT&side=BUY&type=LIMIT&quantity=1&price=100&timestamp=1499827319559"
        expected_sig = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        
        sig = self.client._generate_signature(query_string)
        self.assertEqual(sig, expected_sig)

    @patch("requests.get")
    def test_ping_success(self, mock_get):
        # Mocking requests.get to return a successful ping response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        result = self.client.ping()
        self.assertTrue(result)
        mock_get.assert_called_once_with("https://testnet.binancefuture.com/fapi/v1/ping", timeout=10)

    @patch("requests.get")
    def test_ping_network_failure(self, mock_get):
        # Mock requests.get to throw connection timeout
        mock_get.side_effect = requests.exceptions.Timeout("Connection timed out")

        with self.assertRaises(BinanceNetworkError):
            self.client.ping()

    @patch("requests.request")
    def test_send_signed_request_success(self, mock_request):
        # Mock successful signed response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 123456789, "status": "NEW"}
        mock_request.return_value = mock_response

        params = {"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quantity": "0.001"}
        result = self.client._send_signed_request("POST", "/fapi/v1/order", params)

        self.assertEqual(result["orderId"], 123456789)
        self.assertEqual(result["status"], "NEW")
        
        # Verify the HTTP request structure
        mock_request.assert_called_once()
        args, kwargs = mock_request.call_args
        
        # Ensure headers and method are correct
        self.assertEqual(args[0], "POST")
        self.assertEqual(kwargs["headers"]["X-MBX-APIKEY"], self.api_key)
        self.assertEqual(kwargs["timeout"], 15)
        
        # Ensure signature is present in the full URL query parameters
        full_url = args[1]
        parsed_url = urlparse(full_url)
        query_params = parse_qs(parsed_url.query)
        
        self.assertIn("timestamp", query_params)
        self.assertIn("signature", query_params)
        self.assertEqual(query_params["symbol"][0], "BTCUSDT")

    @patch("requests.request")
    def test_send_signed_request_api_error(self, mock_request):
        # Mock response returning a Binance error (HTTP 400)
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.json.return_value = {"code": -2015, "msg": "Invalid API-key, IP, or permissions for action."}
        mock_request.return_value = mock_response

        with self.assertRaises(BinanceAPIError) as context:
            self.client._send_signed_request("POST", "/fapi/v1/order", {"symbol": "BTCUSDT"})
            
        self.assertEqual(context.exception.code, -2015)
        self.assertEqual(context.exception.http_status, 400)
        self.assertIn("Invalid API-key", context.exception.message)

    @patch("requests.request")
    def test_place_order_market(self, mock_request):
        # Mock requests.request to return valid order response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 9999, "status": "FILLED"}
        mock_request.return_value = mock_response

        # Execute
        response = self.client.place_order(
            symbol="BTCUSDT",
            side="SELL",
            order_type="MARKET",
            quantity=0.05
        )

        self.assertEqual(response["orderId"], 9999)
        self.assertEqual(response["status"], "FILLED")

        # Verify correct params reached the request
        args, kwargs = mock_request.call_args
        full_url = args[1]
        query_params = parse_qs(urlparse(full_url).query)
        
        self.assertEqual(query_params["symbol"][0], "BTCUSDT")
        self.assertEqual(query_params["side"][0], "SELL")
        self.assertEqual(query_params["type"][0], "MARKET")
        self.assertEqual(query_params["quantity"][0], "0.05")
        self.assertNotIn("price", query_params)

    @patch("requests.request")
    def test_place_order_limit(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 8888, "status": "NEW"}
        mock_request.return_value = mock_response

        response = self.client.place_order(
            symbol="BTCUSDT",
            side="BUY",
            order_type="LIMIT",
            quantity=0.01,
            price=61200.5,
            time_in_force="FOK"
        )

        args, kwargs = mock_request.call_args
        query_params = parse_qs(urlparse(args[1]).query)

        self.assertEqual(query_params["type"][0], "LIMIT")
        self.assertEqual(query_params["price"][0], "61200.5")
        self.assertEqual(query_params["timeInForce"][0], "FOK")

    @patch("requests.request")
    def test_place_order_stop_market(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 7777, "status": "NEW"}
        mock_request.return_value = mock_response

        response = self.client.place_order(
            symbol="ETHUSDT",
            side="SELL",
            order_type="STOP_MARKET",
            quantity=1.2,
            stop_price=3150.0
        )

        args, kwargs = mock_request.call_args
        query_params = parse_qs(urlparse(args[1]).query)

        self.assertEqual(query_params["type"][0], "STOP_MARKET")
        self.assertEqual(query_params["stopPrice"][0], "3150.0")
        self.assertEqual(query_params["workingType"][0], "CONTRACT_PRICE")

    @patch("requests.request")
    def test_place_order_stop(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 6666, "status": "NEW"}
        mock_request.return_value = mock_response

        response = self.client.place_order(
            symbol="BTCUSDT",
            side="BUY",
            order_type="STOP",
            quantity=0.005,
            price=61000.0,
            stop_price=60500.0,
            time_in_force="GTC"
        )

        args, kwargs = mock_request.call_args
        query_params = parse_qs(urlparse(args[1]).query)

        self.assertEqual(query_params["type"][0], "STOP")
        self.assertEqual(query_params["price"][0], "61000.0")
        self.assertEqual(query_params["stopPrice"][0], "60500.0")
        self.assertEqual(query_params["timeInForce"][0], "GTC")

if __name__ == "__main__":
    unittest.main()
