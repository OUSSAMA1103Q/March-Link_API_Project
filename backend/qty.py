"""Quantity helpers. Stock figures stay non-negative within a small float tolerance."""

QTY_EPS = 1e-9


def as_qty(value):
    return float(value or 0)


def qty_lt(left, right):
    return as_qty(left) + QTY_EPS < as_qty(right)


def qty_neg(value):
    return as_qty(value) < -QTY_EPS


def clamp_qty(value):
    number = as_qty(value)
    if abs(number) <= QTY_EPS:
        return 0.0
    return number
