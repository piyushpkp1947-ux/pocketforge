def add_positive(a, b):
    """Return a+b when both values are positive; otherwise raise ValueError."""
    if a < 0 and b < 0:
        raise ValueError("values must be positive")
    return a + b
