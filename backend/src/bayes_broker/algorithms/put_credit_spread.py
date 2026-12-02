"""Bull put spread. Portable: stdlib only, Python 3.11."""

from __future__ import annotations

from .base import AlgorithmContext
from .credit_spread import CreditSpreadAlgorithm
from .market import OptionChain, OptionRight
from .orders import ComboOrder


class PutCreditSpread(CreditSpreadAlgorithm):
    key = "put_credit_spread"
    name = "Put credit spread"
    description = "Sell an out-of-the-money put vertical; profits if the underlying stays above it."

    def build_entry(self, context: AlgorithmContext, chain: OptionChain) -> ComboOrder | None:
        expiry = self._entry_expiry(context, chain)
        if expiry is None:
            return None
        vertical = self._short_vertical(chain, expiry, OptionRight.PUT)
        return None if vertical is None else ComboOrder(vertical)
