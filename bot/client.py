import hmac
import hashlib
import time
import logging
from urllib.parse import urlencode
import requests

logger = logging.getLogger("trading_bot.client")

class BinanceError(Exception):
    """Base exception for all Binance Client errors."""
    pass

class BinanceAPIError(BinanceError):
    """Exception raised when the Binance API returns a non-200 response."""
    def __init__(self, code, message, http_status):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(f"Binance API Error {code}: {message} (HTTP Status {http_status})")

class BinanceNetworkError(BinanceError):
    """Exception raised when a network issue or timeout occurs."""
    pass

class BinanceFuturesClient:
    """
    Client for interacting with the Binance Futures Testnet API (USDT-M).
    Handles authentication, request signing, and error processing.
    """
    def __init__(self, api_key: str = None, api_secret: str = None, base_url: str = "https://testnet.binancefuture.com"):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        
    def _get_server_time(self) -> int:
        """
        Fetches current server time from Binance in milliseconds.
        Can be used to debug timestamp sync issues.
        """
        url = f"{self.base_url}/fapi/v1/time"
        try:
            logger.debug("Requesting server time: GET %s", url)
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            return data["serverTime"]
        except requests.exceptions.RequestException as e:
            logger.error("Failed to fetch server time: %s", str(e))
            raise BinanceNetworkError(f"Network error checking server time: {e}")

    def ping(self) -> bool:
        """
        Checks connectivity to the Binance Futures Testnet API.
        Returns True if successful, False otherwise.
        """
        url = f"{self.base_url}/fapi/v1/ping"
        try:
            logger.info("Pinging Binance Futures Testnet: GET %s", url)
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                logger.info("Ping successful.")
                return True
            logger.warning("Ping returned status code: %d", response.status_code)
            return False
        except requests.exceptions.RequestException as e:
            logger.error("Ping failed: %s", str(e))
            raise BinanceNetworkError(f"Network error during ping: {e}")

    def _generate_signature(self, query_string: str) -> str:
        """
        Generates HMAC-SHA256 signature for signed endpoints.
        """
        if not self.api_secret:
            raise BinanceError("API Secret Key is missing. Cannot generate signature.")
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def _send_signed_request(self, method: str, path: str, params: dict = None) -> dict:
        """
        Prepares and sends a signed request.
        All signed parameters must be included in the query string.
        """
        if not self.api_key or not self.api_secret:
            raise BinanceError("API Key or API Secret is missing. Authentication required.")

        if params is None:
            params = {}

        # Copy params to avoid mutating original dictionary
        payload = params.copy()
        
        # 1. Inject timestamp in milliseconds
        payload["timestamp"] = int(time.time() * 1000)
        
        # Optional: you can define recvWindow to allow minor clock drifts (e.g. 5000ms)
        if "recvWindow" not in payload:
            payload["recvWindow"] = 5000

        # 2. Serialize parameters to a query string
        query_string = urlencode(payload)

        # 3. Generate HMAC-SHA256 signature
        signature = self._generate_signature(query_string)

        # 4. Construct final URL (signature must be the last parameter)
        full_url = f"{self.base_url}{path}?{query_string}&signature={signature}"
        
        # Setup headers
        headers = {
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/json"
        }

        # Log request (masking sensitive API secrets)
        logger.debug("API Request: %s %s?%s", method, path, query_string)

        try:
            response = requests.request(method, full_url, headers=headers, timeout=15)
            
            # Log raw response details
            logger.debug("API Response Status: %d", response.status_code)
            logger.debug("API Response Payload: %s", response.text)
            
            # Check for API-specific errors
            if response.status_code != 200:
                try:
                    err_json = response.json()
                    code = err_json.get("code")
                    msg = err_json.get("msg")
                    raise BinanceAPIError(code, msg, response.status_code)
                except ValueError:
                    # Non-JSON response
                    raise BinanceAPIError(-1, response.text, response.status_code)

            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error("API Network Request Failure: %s", str(e))
            raise BinanceNetworkError(f"Network error during API call: {e}")

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float = None,
        stop_price: float = None,
        time_in_force: str = "GTC"
    ) -> dict:
        """
        Places a futures order on USDT-M Testnet.
        :param symbol: e.g. 'BTCUSDT'
        :param side: 'BUY' or 'SELL'
        :param order_type: 'LIMIT', 'MARKET', 'STOP_MARKET'
        :param quantity: float quantity of asset to trade
        :param price: float price, required for LIMIT orders
        :param stop_price: float stop price, required for STOP_MARKET orders
        :param time_in_force: 'GTC', 'IOC', 'FOK' (defaults to 'GTC' for limit orders)
        """
        # Build parameter mapping for Binance Futures Order endpoint
        params = {
            "symbol": symbol.upper(),
            "side": side.upper(),
            "type": order_type.upper(),
            "quantity": str(quantity),
        }

        if order_type.upper() == "LIMIT":
            if price is None:
                raise BinanceError("Price is required for LIMIT orders.")
            params["price"] = str(price)
            params["timeInForce"] = time_in_force

        elif order_type.upper() == "STOP_MARKET":
            if stop_price is None:
                raise BinanceError("stopPrice is required for STOP_MARKET orders.")
            params["stopPrice"] = str(stop_price)
            # STOP_MARKET trigger could be based on mark price or last contract price
            params["workingType"] = "CONTRACT_PRICE"

        elif order_type.upper() == "STOP":
            if price is None or stop_price is None:
                raise BinanceError("Both price and stopPrice are required for STOP (Stop-Limit) orders.")
            params["price"] = str(price)
            params["stopPrice"] = str(stop_price)
            params["timeInForce"] = time_in_force
            params["workingType"] = "CONTRACT_PRICE"

        path = "/fapi/v1/order"
        logger.info("Placing %s %s order for %s, Qty: %s", side, order_type, symbol, quantity)
        
        return self._send_signed_request("POST", path, params)
