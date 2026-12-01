def final_price(price, discount_percent):
    """Apply a percentage discount and return the price rounded to cents."""
    return round(price * discount_percent / 100, 2)
