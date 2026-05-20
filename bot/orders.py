import logging
from bot.validators import validate_all, ValidationError
from bot.client import BinanceFuturesClient, BinanceAPIError, BinanceNetworkError, BinanceError

logger = logging.getLogger("trading_bot.orders")

def format_order_summary(params: dict) -> str:
    """Formats a clean, structured summary of the order request."""
    summary_lines = [
        "========================================",
        "          ORDER REQUEST SUMMARY         ",
        "========================================",
        f"  Symbol:     {params['symbol']}",
        f"  Side:       {params['side']}",
        f"  Type:       {params['type']}",
        f"  Quantity:   {params['quantity']}",
    ]
    if params["type"] == "LIMIT":
        summary_lines.append(f"  Price:      {params['price']}")
    elif params["type"] == "STOP_MARKET":
        summary_lines.append(f"  Stop Price: {params['stopPrice']}")
    elif params["type"] == "STOP":
        summary_lines.append(f"  Price:      {params['price']}")
        summary_lines.append(f"  Stop Price: {params['stopPrice']}")
    summary_lines.append("========================================")
    return "\n".join(summary_lines)

def execute_and_report_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    stop_price=None
) -> tuple[bool, dict | None, str]:
    """
    Validates the inputs, executes the order via the client, and returns the result.
    
    Returns:
        tuple (success, response_data, console_message)
    """
    logger.info("Initiating order flow: %s %s %s Qty: %s", side, order_type, symbol, quantity)
    
    # 1. Input Validation
    try:
        validated_params = validate_all(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price
        )
        logger.debug("Parameters successfully validated: %s", validated_params)
    except ValidationError as e:
        err_msg = f"Validation Error: {str(e)}"
        logger.error(err_msg)
        return False, None, err_msg
        
    # 2. Client Connection Check (Ping)
    try:
        client.ping()
    except BinanceNetworkError as e:
        network_err_msg = f"Network Connection Error: Could not reach Binance Futures Testnet.\nDetails: {e}"
        logger.error(network_err_msg)
        return False, None, network_err_msg
        
    # 3. Order Placement
    request_summary = format_order_summary(validated_params)
    
    try:
        response = client.place_order(
            symbol=validated_params["symbol"],
            side=validated_params["side"],
            order_type=validated_params["type"],
            quantity=validated_params["quantity"],
            price=validated_params.get("price"),
            stop_price=validated_params.get("stopPrice")
        )
        
        # 4. Formulate clean execution output
        order_id = response.get("orderId", "N/A")
        status = response.get("status", "UNKNOWN")
        executed_qty = response.get("executedQty", "0.0")
        
        # Calculate Average Price: avgPrice or cummulativeQuoteQty / executedQty if executed
        avg_price = "0.0"
        try:
            cum_quote = float(response.get("cumQuote", 0))
            exec_qty_val = float(executed_qty)
            if exec_qty_val > 0:
                avg_price = f"{cum_quote / exec_qty_val:.5f}".rstrip("0").rstrip(".")
            else:
                avg_price = response.get("avgPrice", "0.0")
        except (ValueError, TypeError, ZeroDivisionError):
            avg_price = response.get("avgPrice", "0.0")
            
        success_lines = [
            request_summary,
            "",
            "----------------------------------------",
            "         ORDER EXECUTION SUCCESS        ",
            "----------------------------------------",
            f"  Order ID:     {order_id}",
            f"  Status:       {status}",
            f"  Executed Qty: {executed_qty}",
            f"  Avg Price:    {avg_price}",
            "----------------------------------------",
            "Success: Order placed successfully on Binance Futures Testnet!",
        ]
        success_msg = "\n".join(success_lines)
        logger.info("Order placed successfully. ID: %s, Status: %s", order_id, status)
        return True, response, success_msg
        
    except BinanceAPIError as e:
        api_err_lines = [
            request_summary,
            "",
            "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
            "          ORDER PLACEMENT FAILED        ",
            "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
            f"  Binance Error Code: {e.code}",
            f"  Error Message:      {e.message}",
            f"  HTTP Status Code:   {e.http_status}",
            "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
        ]
        api_err_msg = "\n".join(api_err_lines)
        logger.error("Binance API error placing order: %s", str(e))
        return False, None, api_err_msg
        
    except BinanceNetworkError as e:
        network_err_lines = [
            request_summary,
            "",
            "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
            "          ORDER PLACEMENT FAILED        ",
            "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
            "  Error Type: Network Connection Failure",
            f"  Details:    {str(e)}",
            "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
        ]
        network_err_msg = "\n".join(network_err_lines)
        logger.error("Network error placing order: %s", str(e))
        return False, None, network_err_msg
        
    except BinanceError as e:
        client_err_msg = f"Client Error: {str(e)}"
        logger.error("Client error placing order: %s", str(e))
        return False, None, client_err_msg
        
    except Exception as e:
        unexpected_err_msg = f"Unexpected Error: {str(e)}"
        logger.critical("Unexpected error: %s", str(e), exc_info=True)
        return False, None, unexpected_err_msg
