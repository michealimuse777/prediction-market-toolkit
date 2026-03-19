"""
Signal Aggregator — combines multiple strategy signals into a final edge.

Supports configurable weighting and consensus requirements.
"""

import logging
from typing import List, Dict, Optional

logger = logging.getLogger("toolkit.aggregator")


class SignalAggregator:
    """Combines signals from multiple strategies into a final trading edge.

    Supports:
        - Weighted averaging of signal values
        - Minimum consensus requirement (N strategies must agree)
        - Per-strategy weight overrides

    Usage:
        aggregator = SignalAggregator(min_consensus=2)
        edge = aggregator.combine(signals)
    """

    def __init__(
        self,
        weights: Optional[Dict[str, float]] = None,
        min_consensus: int = 1,
    ):
        self.weights = weights or {}
        self.min_consensus = min_consensus

    def combine(self, signals) -> float:
        """Combine signals into a single edge value.

        Args:
            signals: List of Signal objects from strategy runner

        Returns:
            float: Combined edge value. Positive = long, negative = short.
        """
        if not signals:
            return 0.0

        # Count agreeing signals
        long_count = sum(1 for s in signals if s.value > 0)
        short_count = sum(1 for s in signals if s.value < 0)
        max_agreement = max(long_count, short_count)

        # Check consensus
        if max_agreement < self.min_consensus:
            return 0.0

        # Weighted average
        total_weight = 0.0
        weighted_sum = 0.0

        for signal in signals:
            weight = self.weights.get(signal.name, signal.confidence)
            if weight <= 0:
                continue
            weighted_sum += signal.value * weight
            total_weight += weight

        if total_weight == 0:
            return 0.0

        return weighted_sum / total_weight

    def breakdown(self, signals) -> Dict[str, float]:
        """Get per-strategy contribution breakdown.

        Returns:
            Dict mapping strategy name to weighted contribution.
        """
        result = {}
        for signal in signals:
            weight = self.weights.get(signal.name, signal.confidence)
            result[signal.name] = round(signal.value * weight, 4)
        return result
