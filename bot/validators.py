import re

class ValidationError(ValueError):
    """Exception raised for validation errors in order inputs."""
    pass

def validate_symbol(symbol: str) -> str:
    """
    Validates a trading symbol.
    Must be a non-empty string, alphanumeric, and uppercase.
    Typically USDT-M pairs end with USDT, BUSD, USDC, etc.
    """
    if not symbol or not isinstance(symbol, str):
        raise ValidationError("Symbol must be a non-empty string.")
    
    # Standardize to uppercase
    clean_symbol = symbol.strip().upper()
    
    # Simple regex to ensure it contains only letters and numbers (e.g., BTCUSDT, ETHUSDT)
    if not re.match(r"^[A-Z0-9]{3,15}$", clean_symbol):
        raise ValidationError(
            f"Invalid symbol format: '{symbol}'. Must be 3-15 alphanumeric uppercase characters."
        )
        
    return clean_symbol

def validate_side(side: str) -> str:
    """
    Validates the order side.
    Must be BUY or SELL.
    """
    if not side or not isinstance(side, str):
        raise ValidationError("Order side must be a non-empty string.")
        
    clean_side = side.strip().upper()
    if clean_side not in ("BUY", "SELL"):
        raise ValidationError(f"Invalid order side: '{side}'. Must be 'BUY' or 'SELL'.")
        
    return clean_side

def validate_order_type(order_type: str) -> str:
    """
    Validates the order type.
    Must be LIMIT, MARKET, STOP_MARKET, or STOP (Stop-Limit).
    """
    if not order_type or not isinstance(order_type, str):
        raise ValidationError("Order type must be a non-empty string.")
        
    clean_type = order_type.strip().upper()
    if clean_type not in ("LIMIT", "MARKET", "STOP_MARKET", "STOP"):
        raise ValidationError(
            f"Invalid order type: '{order_type}'. Supported types: 'MARKET', 'LIMIT', 'STOP_MARKET', 'STOP' (Stop-Limit)."
        )
        
    return clean_type

def validate_quantity(quantity) -> float:
    """
    Validates the quantity.
    Must be a positive float or int.
    """
    if quantity is None:
        raise ValidationError("Quantity is required.")
        
    try:
        val = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError(f"Quantity must be a valid number, got: '{quantity}'.")
        
    if val <= 0:
        raise ValidationError(f"Quantity must be strictly greater than 0, got: {val}.")
        
    return val

def validate_price(price, order_type: str) -> float:
    """
    Validates price for LIMIT and STOP (Stop-Limit) orders.
    Must be a positive float if type is LIMIT or STOP.
    Should be ignored/None otherwise.
    """
    clean_type = order_type.strip().upper()
    
    if clean_type in ("LIMIT", "STOP"):
        if price is None or str(price).strip() == "":
            raise ValidationError(f"Price is required for {clean_type} orders.")
            
        try:
            val = float(price)
        except (ValueError, TypeError):
            raise ValidationError(f"Price must be a valid number, got: '{price}'.")
            
        if val <= 0:
            raise ValidationError(f"Price must be strictly greater than 0, got: {val}.")
        return val
        
    return 0.0

def validate_stop_price(stop_price, order_type: str) -> float:
    """
    Validates stopPrice for STOP_MARKET and STOP (Stop-Limit) orders.
    Must be a positive float if type is STOP_MARKET or STOP.
    """
    clean_type = order_type.strip().upper()
    
    if clean_type in ("STOP_MARKET", "STOP"):
        if stop_price is None or str(stop_price).strip() == "":
            raise ValidationError(f"Stop price is required for {clean_type} orders.")
            
        try:
            val = float(stop_price)
        except (ValueError, TypeError):
            raise ValidationError(f"Stop price must be a valid number, got: '{stop_price}'.")
            
        if val <= 0:
            raise ValidationError(f"Stop price must be strictly greater than 0, got: {val}.")
        return val
        
    return 0.0

def validate_all(symbol: str, side: str, order_type: str, quantity, price=None, stop_price=None) -> dict:
    """
    Validates all parameters together and returns a dictionary of validated values.
    Raises ValidationError if any parameter is invalid.
    """
    valid_symbol = validate_symbol(symbol)
    valid_side = validate_side(side)
    valid_type = validate_order_type(order_type)
    valid_qty = validate_quantity(quantity)
    
    valid_price = validate_price(price, valid_type)
    valid_stop_price = validate_stop_price(stop_price, valid_type)
    
    return {
        "symbol": valid_symbol,
        "side": valid_side,
        "type": valid_type,
        "quantity": valid_qty,
        "price": valid_price if valid_type in ("LIMIT", "STOP") else None,
        "stopPrice": valid_stop_price if valid_type in ("STOP_MARKET", "STOP") else None,
    }
