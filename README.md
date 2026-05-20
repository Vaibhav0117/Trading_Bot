# Binance Futures Testnet Trading Bot (USDT-M)

A robust, highly modular, and production-ready Python command-line bot designed to place orders on the **Binance Futures Testnet (USDT-M)**. Features a dual execution mode (scriptable CLI & interactive step-by-step wizard), strict input validation, custom error mapping, rotating file logging, and automated unit testing.

---

## 🌟 Key Features

1. **Multi-Order Support**:
   - **MARKET**: Executes instantly at the current best market price.
   - **LIMIT**: Places an order at a specific limit price (requires `price` and defaults to `GTC`).
   - **STOP_MARKET (Bonus)**: Triggered when the contract price hits a specific price (requires `stopPrice`).
   - **STOP (Stop-Limit) (Bonus)**: Places a limit order in the order book when the `stopPrice` is reached (requires both `price` and `stopPrice`).
2. **Dual-UX Architecture**:
   - **Direct CLI Mode**: Fully scriptable command line interface with arguments for automation.
   - **Interactive Wizard Mode**: Triggered by running without arguments or via `--interactive`. It guides users step-by-step, validates inputs in real-time, displays styled order previews, and asks for explicit confirmation before placement.
3. **Rigorous Input Validation**: Performs client-side checks for symbols (e.g. uppercase formatting), sides (BUY/SELL), quantities (strictly positive float), and order-type dependencies before sending API requests.
4. **Structured Dual-Logging**: Configures rotating file logs at `logs/trading_bot.log` capturing every request query parameter, signed signature, and response payload, keeping console outputs tidy.
5. **Comprehensive Error Handling**: Detects and translates connection timeouts, bad query parameters, permission issues, or lack of account margin into clear, descriptive user warnings.
6. **Automated Testing Suite**: Full code coverage for signature generation, input validators, and API error mappings using mocked HTTP requests.

---

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py         # Package initialization
│   ├── client.py           # Core Binance REST client (HMAC-SHA256 signing)
│   ├── orders.py           # Orchestrates execution flow and formats outcomes
│   ├── validators.py       # Input parameters validator
│   ├── logging_config.py   # Dual-target file & console logging config
│   └── cli.py              # CLI entry point (argparse & interactive wizard)
├── tests/
│   ├── __init__.py         # Test package initialization
│   ├── test_client.py      # Client mocking and signature unit tests
│   └── test_validators.py  # Validation rules unit tests
├── logs/
│   └── trading_bot.log     # Generated log file (contains API requests & responses)
├── .env.template           # Environment variables template
├── requirements.txt        # Minimal library dependencies
└── README.md               # Extensive project documentation
```

---

## ⚙️ Setup Instructions

### 1. Prerequisites
Ensure you have **Python 3.8+** installed. You can check your version by running:
```bash
python --version
```

### 2. Prepare API Keys
1. Register/Login at the [Binance Futures Testnet](https://testnet.binancefuture.com/).
2. On the dashboard, navigate to the **API Key** tab and generate a new key pair (**API Key** and **Secret Key**).

### 3. Install Dependencies
Initialize a virtual environment and install the required modules:
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1
# (Or on macOS/Linux)
source venv/bin/activate

# Install required packages
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.template` to `.env` and fill in your generated Testnet credentials:
```bash
cp .env.template .env
```
Open the `.env` file and replace the placeholder text:
```ini
BINANCE_API_KEY=your_actual_binance_testnet_api_key
BINANCE_API_SECRET=your_actual_binance_testnet_api_secret
```

---

## 🚀 How to Run Examples

### 1. Interactive Wizard Mode (Recommended)
Simply execute the bot package with **no arguments** to launch the visual menu wizard:
```bash
python -m bot.cli
```
This launches a guided prompt workflow:
* Validates every input immediately.
* Summarizes your order configuration.
* Asks for explicit confirmation (`y/N`) before routing the order.

### 2. Direct CLI Command Mode
For scripting or automated execution, provide direct arguments:

*   **Place a MARKET Buy Order**:
    ```bash
    python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.005
    ```

*   **Place a LIMIT Sell Order**:
    ```bash
    python -m bot.cli --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3200
    ```

*   **Place a STOP_MARKET Order (Bonus Order Type)**:
    ```bash
    python -m bot.cli --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.002 --stop-price 59500
    ```

*   **Place a STOP (Stop-Limit) Order (Bonus Order Type)**:
    ```bash
    python -m bot.cli --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 --price 61000 --stop-price 60500
    ```

---

## 🧪 Running Automated Tests

Run the full automated unit test suite to verify signature algorithms, mock API client requests, and validators:
```bash
python -m unittest discover -s tests
```
The test suite utilizes mock objects to assert network-free, isolated compliance:
* **`test_validators`**: Validates string formatting, parameter requirements, types, and boundary checks.
* **`test_client`**: Confirms signature hashing against official HMAC-SHA256 definitions, parses network payloads, and captures non-200 and DNS/Timeout states correctly.

---

## 📝 Logging System & Deliverables

Every operational event is logged under `logs/trading_bot.log` in the following rotating format:
```
[Timestamp] [LEVEL] [module:line_number] - Message details
```

### Log File Contents
A typical log cycle for order placement captures the full lifecycle:
1. System logging initialization.
2. Order input parameter validation status.
3. Ping connection check to `https://testnet.binancefuture.com/fapi/v1/ping`.
4. Endpoint request path string, excluding secrets.
5. Outgoing API Request parameters string including query parameters and generated `signature`.
6. Raw HTTP response code and payload returned by Binance Futures.
7. Final order confirmation summary and status (e.g. `FILLED` or `NEW`).

*To inspect the sample deliverables, view the generated logs directly at [logs/trading_bot.log](file:///d:/Notes/Trading%20Bot/logs/trading_bot.log).*

---

## 🧠 Architectural & Design Decisions

### 1. Raw HTTP Requests vs. Python-Binance SDK
The bot uses direct `requests` calls instead of wrapping the `python-binance` SDK for the following reasons:
* **Robustness & Dependency Isolation**: Third-party SDKs frequently break or change signatures upon API updates, or introduce bloat.
* **Security & Transparency**: Custom signing (`hmac`, `sha256`) makes authentication flow perfectly auditable, secure, and fast.
* **No Version Discrepancies**: It ensures consistent behavior across various operating systems and Python versions.

### 2. Time Synchronization and Security
Signed requests to Binance must fall within a `recvWindow` (defaulting to 5000ms) of the server clock to prevent replay attacks. We utilize a highly synced local time approach (`int(time.time() * 1000)`) combined with a robust custom `_get_server_time()` endpoint method to assist in troubleshooting local-server clocks synchronization discrepancies.

### 3. Graceful Fallbacks
If dependencies (like `colorama` or `python-dotenv`) are not installed on a running platform, the code falls back gracefully to standard black-and-white print statements and manual user-input prompts for credentials, ensuring that the bot is runnable on any primitive environment.
