import os
import sys
import argparse
from dotenv import load_dotenv

# Try to import colorama for beautiful CLI colors, fallback gracefully if not installed
try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False

# Fallback string coloring if colorama is unavailable
class DummyColor:
    def __getattr__(self, name):
        return ""
if not HAS_COLOR:
    Fore = DummyColor()
    Style = DummyColor()

from bot.logging_config import setup_logging
from bot.client import BinanceFuturesClient
from bot.orders import execute_and_report_order
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    ValidationError
)

def print_header(title: str, color=Fore.CYAN):
    """Prints a styled CLI header."""
    width = 50
    border = "=" * width
    print(f"\n{color}{Style.BRIGHT}{border}")
    print(f"{color}{Style.BRIGHT}{title.center(width)}")
    print(f"{color}{Style.BRIGHT}{border}\n")

def get_env_credentials() -> tuple[str | None, str | None]:
    """Loads environment variables and returns API key and secret."""
    # Search for .env in the current directory
    load_dotenv()
    
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    
    return api_key, api_secret

def prompt_validated_input(prompt_text: str, validator_func, *args) -> str:
    """Repeatedly prompts user for input until it passes validation."""
    while True:
        try:
            user_input = input(prompt_text).strip()
            # Special case to exit
            if user_input.lower() in ("exit", "quit"):
                print(f"{Fore.YELLOW}Exiting process.")
                sys.exit(0)
                
            validated_val = validator_func(user_input, *args)
            return validated_val
        except ValidationError as e:
            print(f"{Fore.RED}Invalid input: {e}. Please try again.")

def validate_cli_side(val: str) -> str:
    """Validates and parses the side choice from CLI input."""
    clean_val = val.strip().upper()
    if clean_val == "1" or clean_val == "BUY":
        return "BUY"
    elif clean_val == "2" or clean_val == "SELL":
        return "SELL"
    raise ValidationError("Choose 1 for BUY or 2 for SELL.")

def validate_cli_type(val: str) -> str:
    """Validates and parses the order type choice from CLI input."""
    clean_val = val.strip().upper()
    if clean_val == "1" or clean_val == "MARKET":
        return "MARKET"
    elif clean_val == "2" or clean_val == "LIMIT":
        return "LIMIT"
    elif clean_val == "3" or clean_val == "STOP_MARKET":
        return "STOP_MARKET"
    elif clean_val == "4" or clean_val in ("STOP", "STOP_LIMIT"):
        return "STOP"
    raise ValidationError("Choose a valid option between 1 and 4.")

def interactive_mode(client: BinanceFuturesClient):
    """Runs a friendly step-by-step interactive prompt wizard to place an order."""
    print_header("BINANCE FUTURES ORDER BUILDER WIZARD")
    print(f"{Fore.YELLOW}Type 'exit' at any prompt to cancel.")

    # 1. Symbol Prompt
    symbol = prompt_validated_input(
        f"{Fore.WHITE}{Style.BRIGHT}Enter Trading Symbol (e.g., BTCUSDT, ETHUSDT): ",
        validate_symbol
    )

    # 2. Side Prompt
    print(f"\nSelect Order Side:")
    print("  1. BUY (Long)")
    print("  2. SELL (Short)")
    side_choice = prompt_validated_input(
        f"{Fore.WHITE}{Style.BRIGHT}Enter choice (1 or 2, or type BUY/SELL): ",
        validate_cli_side
    )

    # 3. Order Type Prompt
    print(f"\nSelect Order Type:")
    print("  1. MARKET")
    print("  2. LIMIT")
    print("  3. STOP_MARKET")
    print("  4. STOP (Stop-Limit)")
    type_choice = prompt_validated_input(
        f"{Fore.WHITE}{Style.BRIGHT}Enter choice (1-4, or type name): ",
        validate_cli_type
    )

    # 4. Quantity Prompt
    quantity = prompt_validated_input(
        f"\n{Fore.WHITE}{Style.BRIGHT}Enter Quantity (e.g. 0.001): ",
        validate_quantity
    )

    # 5. Price Prompt (if LIMIT or STOP)
    price = None
    if type_choice in ("LIMIT", "STOP"):
        price = prompt_validated_input(
            f"{Fore.WHITE}{Style.BRIGHT}Enter Limit Price: ",
            validate_price,
            type_choice
        )

    # 6. Stop Price Prompt (if STOP_MARKET or STOP)
    stop_price = None
    if type_choice in ("STOP_MARKET", "STOP"):
        stop_price = prompt_validated_input(
            f"{Fore.WHITE}{Style.BRIGHT}Enter Trigger (Stop) Price: ",
            validate_stop_price,
            type_choice
        )

    # Confirm placement
    print("\n")
    print_header("CONFIRM YOUR ORDER DETAILS", Fore.YELLOW)
    print(f"  Symbol:     {Fore.GREEN}{symbol}")
    print(f"  Side:       {Fore.GREEN}{side_choice}")
    print(f"  Order Type: {Fore.GREEN}{type_choice}")
    print(f"  Quantity:   {Fore.GREEN}{quantity}")
    if type_choice in ("LIMIT", "STOP"):
        print(f"  Limit Price:{Fore.GREEN}{price}")
    if type_choice in ("STOP_MARKET", "STOP"):
        print(f"  Stop Price: {Fore.GREEN}{stop_price}")
    print("=" * 50)
    
    confirm = input(f"\n{Fore.WHITE}{Style.BRIGHT}Place this order on Binance Futures Testnet? (y/N): ").strip().lower()
    if confirm != "y":
        print(f"\n{Fore.YELLOW}Order cancelled. No request was sent to the exchange.")
        return

    # Execute
    print(f"\n{Fore.CYAN}Sending request to Binance Futures Testnet...")
    success, resp, msg = execute_and_report_order(
        client=client,
        symbol=symbol,
        side=side_choice,
        order_type=type_choice,
        quantity=quantity,
        price=price,
        stop_price=stop_price
    )
    
    if success:
        print(f"\n{Fore.GREEN}{msg}")
    else:
        print(f"\n{Fore.RED}{msg}")

def main():
    # Initialize standard logging (default console level is INFO)
    logger = setup_logging()
    
    # 1. Parse Command Line Arguments
    parser = argparse.ArgumentParser(
        description="Place orders on Binance Futures Testnet (USDT-M) with strict validations and clean logging.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run in interactive wizard mode (if no arguments are passed, this is the default):
  python -m bot.cli
  
  # Run directly via command-line arguments:
  python -m bot.cli -s BTCUSDT -d BUY -t MARKET -q 0.005
  python -m bot.cli --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3200
  python -m bot.cli --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 59500
  python -m bot.cli --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 --price 61000 --stop-price 60500
"""
    )
    
    parser.add_argument("-s", "--symbol", type=str, help="Trading pair (e.g. BTCUSDT)")
    parser.add_argument("-d", "--side", type=str, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument("-t", "--type", type=str, choices=["LIMIT", "MARKET", "STOP_MARKET", "STOP", "limit", "market", "stop_market", "stop"], help="Order type")
    parser.add_argument("-q", "--quantity", type=str, help="Order quantity")
    parser.add_argument("-p", "--price", type=str, help="Limit price (required for LIMIT and STOP orders)")
    parser.add_argument("-sp", "--stop-price", type=str, help="Stop trigger price (required for STOP_MARKET and STOP orders)")
    parser.add_argument("-i", "--interactive", action="store_true", help="Launch interactive step-by-step order builder")
    
    args = parser.parse_args()

    # 2. Authenticate
    api_key, api_secret = get_env_credentials()
    
    if not api_key or not api_secret:
        print_header("CREDENTIALS WARNING", Fore.RED)
        print("Error: Binance API Key or API Secret is missing in your environment.")
        print("Please create a `.env` file based on `.env.template` containing your details:")
        print("  BINANCE_API_KEY=your_key")
        print("  BINANCE_API_SECRET=your_secret")
        print("\nAlternatively, you can provide them dynamically for this session:")
        
        try:
            api_key = input("Enter Binance Testnet API Key: ").strip()
            api_secret = input("Enter Binance Testnet API Secret: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nAborted.")
            sys.exit(1)
            
        if not api_key or not api_secret:
            print(f"{Fore.RED}Error: Valid credentials are required to run the bot. Exiting.")
            sys.exit(1)

    # 3. Create Binance client
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)

    # 4. Determine Mode: Interactive vs Argument Direct Mode
    # If -i is passed, or if absolutely NO arguments are passed, launch the wizard
    no_args = len(sys.argv) == 1
    if args.interactive or no_args:
        try:
            interactive_mode(client)
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Fore.YELLOW}Wizard aborted by user.")
            sys.exit(0)
    else:
        # Validate that all required CLI values are present
        if not args.symbol or not args.side or not args.type or not args.quantity:
            print(f"{Fore.RED}Error: Missing required arguments. For command line mode, please supply:")
            print("  --symbol, --side, --type, and --quantity")
            print(f"Alternatively, run without arguments for the interactive builder: {Fore.GREEN}python -m bot.cli")
            sys.exit(1)
            
        # Execute
        print(f"\n{Fore.CYAN}Submitting order to Binance Futures Testnet...")
        success, resp, msg = execute_and_report_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price
        )
        
        if success:
            print(f"\n{Fore.GREEN}{msg}")
            sys.exit(0)
        else:
            print(f"\n{Fore.RED}{msg}")
            sys.exit(1)

if __name__ == "__main__":
    main()
