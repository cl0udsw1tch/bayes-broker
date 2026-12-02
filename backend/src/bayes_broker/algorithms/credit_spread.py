"""Shared machinery for short-premium spread algorithms. Portable: stdlib only, Python 3.11."""

from __future__ import annotations

from abc import ABC
from dataclasses import dataclass
from datetime import date

from .base import Algorithm, AlgorithmContext, AlgorithmParameters, Universe
from .market import OptionChain, OptionRight
from .orders import Leg, Trade


@dataclass(frozen=True, kw_only=True)
class CreditSpreadParameters(AlgorithmParameters):
    target_dte: int = 45
    min_dte: int = 30
    max_dte: int = 60
    short_delta: float = 0.16
    wing_width: float = 5.0
    take_profit: float = 0.5  # Fraction of the credit received.
    stop_loss: float = 2.0  # Multiple of the credit received.
    exit_dte: int = 21


class CreditSpreadAlgorithm(Algorithm[CreditSpreadParameters], ABC):
    """Sells premium in vertical spreads and manages every trade the same way.

    Subclasses decide which verticals to open; exits are shared: take profit at a
    fraction of the credit, stop out at a multiple of it, or leave before expiry.
    """

    parameters_type = CreditSpreadParameters

    def universe(self) -> Universe:
        # From 0 DTE, not min_dte: open trades age toward expiry and must stay in
        # the chain to be marked and closed. min_dte only gates new entries.
        p = self.parameters
        return Universe(p.underlying, 0, p.max_dte, strikes_each_side=40)

    def should_exit(self, context: AlgorithmContext, chain: OptionChain, trade: Trade) -> bool:
        pnl = trade.unrealized_pnl(chain)
        credit = -trade.entry_price
        if pnl is None or credit <= 0:
            return False
        days_left = (trade.order.nearest_expiry - context.now.date()).days
        return (
            pnl >= self.parameters.take_profit * credit
            or pnl <= -self.parameters.stop_loss * credit
            or days_left <= self.parameters.exit_dte
        )

    def _entry_expiry(self, context: AlgorithmContext, chain: OptionChain) -> date | None:
        today = context.now.date()
        expiry = chain.nearest_expiry(today, self.parameters.target_dte)
        if expiry is None:
            return None
        days = (expiry - today).days
        return expiry if self.parameters.min_dte <= days <= self.parameters.max_dte else None

    def _short_vertical(
        self, chain: OptionChain, expiry: date, right: OptionRight
    ) -> tuple[Leg, Leg] | None:
        """Short leg at the target delta, long wing ``wing_width`` further out of the money."""
        short = chain.closest_to_delta(expiry, right, self.parameters.short_delta)
        if short is None:
            return None
        direction = -1 if right is OptionRight.PUT else 1
        wing = chain.offset_strike(short, direction * self.parameters.wing_width)
        if wing is None:
            return None
        return Leg(short.contract, -1), Leg(wing.contract, 1)
