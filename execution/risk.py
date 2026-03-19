"""
Risk Manager — position sizing and drawdown protection.

Implements Kelly Criterion for optimal bet sizing and
automatic trading halts when drawdown exceeds thresholds.
"""

import logging

from config import MAX_RISK_PER_TRADE

logger = logging.getLogger("toolkit.risk")


def kelly_size(bankroll: float, edge: float, odds: float = 1.0) -> float:
    """Full Kelly Criterion: f* = (bp - q) / b

    Uses Half-Kelly for safety (reduces variance).

    Args:
        bankroll: Total available capital
        edge: Estimated edge (0 to 1)
        odds: Decimal odds (1.0 = even money)

    Returns:
        Optimal position size in dollars
    """
    p = 0.5 + edge / 2  # Win probability from edge
    q = 1 - p
    b = odds

    kelly = (b * p - q) / b

    # Half-Kelly for safety
    kelly *= 0.5

    # Cap at max risk per trade
    kelly = max(0, min(kelly, MAX_RISK_PER_TRADE))

    return bankroll * kelly


def position_size(bankroll: float, edge: float) -> float:
    """Simple position sizing — risk proportional to edge.

    Caps at MAX_RISK_PER_TRADE of bankroll.
    """
    risk_fraction = min(edge * 0.5, MAX_RISK_PER_TRADE)
    return bankroll * max(0, risk_fraction)


def max_drawdown_check(
    current_bankroll: float,
    peak_bankroll: float,
    max_drawdown: float = 0.20,
) -> dict:
    """Check if drawdown exceeds the halt threshold.

    Args:
        current_bankroll: Current portfolio value
        peak_bankroll: Historical peak portfolio value
        max_drawdown: Maximum allowed drawdown (default 20%)

    Returns:
        dict with drawdown percentage and should_halt flag
    """
    if peak_bankroll <= 0:
        return {"drawdown": 0, "should_halt": False}

    drawdown = (peak_bankroll - current_bankroll) / peak_bankroll

    return {
        "drawdown": round(drawdown, 4),
        "should_halt": drawdown > max_drawdown,
    }
