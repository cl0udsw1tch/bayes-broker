"""Iron condor. Portable: stdlib only, Python 3.11."""

from __future__ import annotations

from .base import AlgorithmContext
from .credit_spread import CreditSpreadAlgorithm
from .market import OptionChain, OptionRight
from .orders import ComboOrder


class IronCondor(CreditSpreadAlgorithm):
    key = "iron_condor"
    name = "Iron condor"
    description = (
        "Sell a put vertical and a call vertical; profits if the underlying stays in range."
    )

    def build_entry(self, context: AlgorithmContext, chain: OptionChain) -> ComboOrder | None:
        expiry = self._entry_expiry(context, chain)
        if expiry is None:
            return None
        puts = self._short_vertical(chain, expiry, OptionRight.PUT)
        calls = self._short_vertical(chain, expiry, OptionRight.CALL)
        if puts is None or calls is None:
            return None
        return ComboOrder((*puts, *calls))
