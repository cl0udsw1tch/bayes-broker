"""Kalman filter on an option contract's premium: the test Bayesian algorithm.

The model adapts to the data. With only option quotes, the hidden state is the premium
itself (a random walk, or a local linear trend). When the underlying price is available
the state becomes the underlying, plus implied volatility when that is available too,
each a Gaussian random walk with correlated shocks. The premium is then an observation
of the state through the pricing model, linearized with the option's delta and vega (an
extended Kalman filter). Variables missing from the data are left out of the model.

Decision: forecast the premium ``horizon_steps`` ahead. If its MAP (the Gaussian mean)
is above the current premium, buy; if below, close a long, or sell to open when flat.

Portable: stdlib + numpy, Python 3.11.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import ClassVar, Literal
from zoneinfo import ZoneInfo

import numpy as np

from bayes_broker.inference.kalman import (
    Gaussian,
    Matrix,
    Observation,
    Vector,
    predict,
    update,
)
from bayes_broker.inference.kalman import forecast as forecast_states
from bayes_broker.pricing.interface import OptionPricer, PricingInputs
from bayes_broker.pricing.manager import create_pricer

from .analysis import (
    Analysis,
    AnalysisPoint,
    Decision,
    Estimate,
    ForecastPoint,
    StateEstimate,
)
from .base import Algorithm, AlgorithmContext, AlgorithmParameters, Universe
from .market import ContractObservation, OptionChain, OptionContract
from .orders import ComboOrder, Leg, Trade

_DAYS_PER_YEAR = 365.0
_JITTER = 1e-10  # Keeps estimated covariances invertible on flat series.
_NEW_YORK = ZoneInfo("America/New_York")


# ---------------------------------------------------------------------------- config


@dataclass(frozen=True, kw_only=True)
class InstrumentSettings:
    """The contract the algorithm models and trades. Fixed by the configuration."""

    contract: str = "SPY250620C00590000"  # OCC symbol.
    quantity: int = 1  # Contracts per entry.

    def __post_init__(self) -> None:
        OptionContract.from_symbol(self.contract)
        if self.quantity < 1:
            raise ValueError("quantity must be at least 1")


@dataclass(frozen=True, kw_only=True)
class DataSettings:
    source: str = "options_dataset_hist"  # A vendor plugin with historical data.
    use_underlying: bool = True  # Model the underlying jointly when the data has it.
    use_implied_volatility: bool = True  # Model IV jointly when the data has it.


@dataclass(frozen=True, kw_only=True)
class ScheduleSettings:
    """When the algorithm may act: its time-based preconditions."""

    start: date | None = None
    end: date | None = None
    weekdays: tuple[int, ...] = (0, 1, 2, 3, 4)  # Monday is 0.
    session_start: time | None = None  # New York time. None: the whole session.
    session_end: time | None = None
    every_n_bars: int = 1
    min_days_to_expiry: int = 1  # Stop acting this close to expiry.

    def __post_init__(self) -> None:
        if not self.weekdays or any(not 0 <= d <= 6 for d in self.weekdays):
            raise ValueError("weekdays must be values from 0 (Monday) to 6 (Sunday)")
        if self.every_n_bars < 1:
            raise ValueError("every_n_bars must be at least 1")
        if (self.session_start is None) != (self.session_end is None):
            raise ValueError("set both session_start and session_end, or neither")


@dataclass(frozen=True, kw_only=True)
class PriorSettings:
    """The window of history the prior is fitted on: the prior's domain.

    An explicit ``start``/``end`` window is used as-is. Otherwise the prior is fitted
    on the ``lookback_bars`` bars before the current tick.
    """

    start: date | None = None
    end: date | None = None
    lookback_bars: int = 30
    estimator: Literal["sample", "ewma"] = "sample"
    ewma_halflife_bars: int = 10
    variance_inflation: float = 1.0  # Scales the prior covariance P0 relative to Q.

    def __post_init__(self) -> None:
        if (self.start is None) != (self.end is None):
            raise ValueError("set both prior start and end, or neither")
        if self.start is not None and self.end is not None and self.end <= self.start:
            raise ValueError("prior end must be after its start")
        if self.lookback_bars < 3:
            raise ValueError("lookback_bars must be at least 3")
        if self.ewma_halflife_bars < 1 or self.variance_inflation <= 0:
            raise ValueError("ewma_halflife_bars and variance_inflation must be positive")


@dataclass(frozen=True, kw_only=True)
class LikelihoodSettings:
    """Observation model. ``gaussian_estimated`` fits the noise from the prior window
    (the premium's from its bid/ask spread); ``gaussian_fixed`` uses the given stds."""

    model: Literal["gaussian_estimated", "gaussian_fixed"] = "gaussian_estimated"
    premium_std: float = 0.05
    underlying_std: float = 0.05
    volatility_std: float = 0.005


@dataclass(frozen=True, kw_only=True)
class DynamicsSettings:
    """State transition. ``local_linear_trend`` applies to the premium-only model."""

    model: Literal["random_walk", "local_linear_trend"] = "random_walk"
    process_noise_scale: float = 1.0


@dataclass(frozen=True, kw_only=True)
class ForecastSettings:
    horizon_steps: int = 1

    def __post_init__(self) -> None:
        if not 1 <= self.horizon_steps <= 3:
            raise ValueError("horizon_steps must be between 1 and 3")


@dataclass(frozen=True, kw_only=True)
class DecisionSettings:
    threshold_sigmas: float = 0.0  # Act only when the forecast clears price by this many stds.
    allow_sell_to_open: bool = True  # On a sell signal while flat, write the contract.


@dataclass(frozen=True, kw_only=True)
class PricingSettings:
    model: str = "black_scholes"  # A pricing plugin.
    rate: float = 0.04
    dividend_yield: float = 0.013


@dataclass(frozen=True, kw_only=True)
class KalmanFilterParameters(AlgorithmParameters):
    instrument: InstrumentSettings = field(default_factory=InstrumentSettings)
    data: DataSettings = field(default_factory=DataSettings)
    schedule: ScheduleSettings = field(default_factory=ScheduleSettings)
    prior: PriorSettings = field(default_factory=PriorSettings)
    likelihood: LikelihoodSettings = field(default_factory=LikelihoodSettings)
    dynamics: DynamicsSettings = field(default_factory=DynamicsSettings)
    forecast: ForecastSettings = field(default_factory=ForecastSettings)
    decision: DecisionSettings = field(default_factory=DecisionSettings)
    pricing: PricingSettings = field(default_factory=PricingSettings)

    def __post_init__(self) -> None:
        root = OptionContract.from_symbol(self.instrument.contract).underlying
        if root != self.underlying:
            raise ValueError(
                f"underlying {self.underlying!r} doesn't match the contract's {root!r}"
            )


# ----------------------------------------------------------------------------- model


@dataclass(frozen=True)
class _Model:
    """A fitted state-space model: dynamics, prior, and how the state is observed."""

    variables: tuple[str, ...]  # State components, e.g. ("underlying", "volatility").
    transition: Matrix
    process_noise: Matrix
    prior: Gaussian
    measurement_variance: dict[str, float]
    premium: Callable[[Vector, float], float]  # (state, years to expiry) -> premium
    premium_gradient: Callable[[Vector, float], Vector]
    notes: tuple[str, ...]

    def premium_estimate(self, state: Gaussian, years: float) -> Estimate:
        gradient = self.premium_gradient(state.mean, years)
        variance = float(gradient @ state.cov @ gradient)
        return Estimate(self.premium(state.mean, years), float(np.sqrt(max(variance, 0.0))))


class KalmanFilter(Algorithm[KalmanFilterParameters]):
    key = "kalman_filter"
    name = "Kalman filter"
    description = (
        "Gaussian state-space model of an option's premium, jointly with the underlying "
        "and implied volatility when the data has them. Buys when the forecast MAP is "
        "above the premium, sells when below."
    )
    parameters_type = KalmanFilterParameters
    equations: ClassVar[tuple[tuple[str, str], ...]] = (
        ("State", r"x_t = F\,x_{t-1} + w_t,\qquad w_t \sim \mathcal{N}(0,\,Q)"),
        (
            "Observation",
            r"z_t = h(x_t,\,\tau_t) + v_t,\qquad v_t \sim \mathcal{N}(0,\,R),\qquad "
            r"x_t = \begin{pmatrix} S_t \\ \sigma_t \end{pmatrix},\quad "
            r"h(x_t,\tau_t) = \begin{pmatrix} S_t \\ \sigma_t \\ "
            r"\mathrm{BSM}(S_t,\,K,\,\tau_t,\,\sigma_t,\,r,\,q) \end{pmatrix}",
        ),
        (
            "Prior",
            r"\hat{x}_0 = x_{t_0},\qquad Q = \widehat{\mathrm{Cov}}\!\left[\Delta x\right]_"
            r"{\text{prior window}},\qquad P_0 = \lambda\,Q",
        ),
        (
            "Predict",
            r"\hat{x}_{t\mid t-1} = F\,\hat{x}_{t-1},\qquad "
            r"P_{t\mid t-1} = F\,P_{t-1}\,F^{\top} + Q",
        ),
        (
            "Update",
            r"K_t = P_{t\mid t-1} H_t^{\top}\left(H_t P_{t\mid t-1} H_t^{\top} + R\right)^{-1},"
            r"\qquad \hat{x}_t = \hat{x}_{t\mid t-1}"
            r" + K_t\left(z_t - h(\hat{x}_{t\mid t-1})\right)",
        ),
        (
            "Linearization",
            r"H_t = \frac{\partial h}{\partial x}\bigg|_{\hat{x}_{t\mid t-1}} = "
            r"\begin{pmatrix} 1 & 0 \\ 0 & 1 \\ \Delta_t & \mathcal{V}_t \end{pmatrix}",
        ),
        (
            "Forecast (MAP)",
            r"\hat{V}_{t+k} = h_V\!\left(F^{k}\hat{x}_t,\;\tau_t - k\,\delta\right),\qquad "
            r"\sigma^2_{t+k} = J_V\,P_{t+k\mid t}\,J_V^{\top}",
        ),
        (
            "Decision",
            r"\text{buy if } \hat{V}_{t+h} > V_t + \theta\,\sigma_{t+h},\qquad "
            r"\text{sell if } \hat{V}_{t+h} < V_t - \theta\,\sigma_{t+h}",
        ),
    )

    def __init__(self, parameters: KalmanFilterParameters) -> None:
        super().__init__(parameters)
        self._contract = OptionContract.from_symbol(parameters.instrument.contract)
        self._pricer: OptionPricer = create_pricer(parameters.pricing.model)
        self._history: list[ContractObservation] = []
        self._bars = 0
        self._flat_at_step = True
        self._decision_time: datetime | None = None
        self._decision: Decision = "hold"

    # ------------------------------------------------------------------ analysis

    @property
    def contract(self) -> OptionContract:
        return self._contract

    @property
    def data_source(self) -> str:
        return self.parameters.data.source

    def history_start(self, start: date) -> date:
        prior = self.parameters.prior
        earliest = start if prior.start is None else min(start, prior.start)
        # Room for a lookback prior before the first tick (bars are trading days).
        return earliest - timedelta(days=prior.lookback_bars * 7 // 5 + 7)

    def analyze(self, observations: Sequence[ContractObservation], current: datetime) -> Analysis:
        series = sorted(observations, key=lambda o: o.time)
        if not series:
            raise ValueError("no observations to analyse")
        current_index = (
            max(i for i, o in enumerate(series) if o.time <= current)
            if any(o.time <= current for o in series)
            else 0
        )
        window = self._prior_window(series, current_index)
        if len(window) < 3:
            raise ValueError("the prior window needs at least 3 observations")
        model = self._fit(window)
        prior_end_index = series.index(window[-1])
        horizon = self.parameters.forecast.horizon_steps

        posteriors: dict[int, Gaussian] = {prior_end_index: model.prior}
        state = model.prior
        for index in range(prior_end_index + 1, current_index + 1):
            state = predict(state, model.transition, model.process_noise)
            state = update(state, self._observation(model, series[index]))
            posteriors[index] = state

        points: list[AnalysisPoint] = []
        for index, observation in enumerate(series):
            posterior = posteriors.get(index)
            years = self._years(observation.time)
            estimate = model.premium_estimate(posterior, years) if posterior else None
            ahead = self._forecast(model, posterior, observation.time)[-1] if posterior else None
            signal: Decision | None = None
            if ahead is not None and self._preconditions_hold(observation.time, index):
                signal = self._decide(observation.mid, ahead.estimate)
            points.append(
                AnalysisPoint(
                    time=observation.time,
                    price=observation.mid,
                    bid=observation.bid,
                    ask=observation.ask,
                    posterior=estimate,
                    forecast=ahead.estimate if ahead else None,
                    signal=signal,
                )
            )

        now = series[current_index]
        final = posteriors[current_index]
        path = self._forecast(model, final, now.time)
        target = path[horizon - 1].estimate
        state_estimates = [
            StateEstimate(name, Estimate(float(final.mean[i]), float(final.std[i])))
            for i, name in enumerate(model.variables)
            if name != "trend"
        ]
        if "premium" not in model.variables:
            state_estimates.append(
                StateEstimate("premium", model.premium_estimate(final, self._years(now.time)))
            )
        return Analysis(
            points=tuple(points),
            prior_start=window[0].time,
            prior_end=window[-1].time,
            current=now.time,
            current_price=now.mid,
            forecast=tuple(path),
            map_estimate=target.mean,
            decision=self._decide(now.mid, target),
            state=tuple(state_estimates),
            variables=model.variables,
            notes=model.notes,
        )

    # ------------------------------------------------------------------- trading

    def universe(self) -> Universe:
        # Wide enough that the fixed contract is always in the chain the engine streams.
        return Universe(self._contract.underlying, 0, 730, strikes_each_side=1000)

    def observe(self, context: AlgorithmContext, chain: OptionChain) -> None:
        self._flat_at_step = not context.open_trades()
        self._bars += 1
        quote = chain.quote(self._contract)
        if quote is None:
            return
        self._history.append(
            ContractObservation(
                time=context.now,
                bid=quote.bid,
                ask=quote.ask,
                underlying_price=chain.underlying_price,
                implied_volatility=quote.implied_volatility,
                greeks=quote.greeks,
            )
        )
        keep = self.parameters.prior.lookback_bars + 1
        del self._history[:-keep]

    def should_exit(self, context: AlgorithmContext, chain: OptionChain, trade: Trade) -> bool:
        decision = self._decision_now(context)
        is_long = trade.order.legs[0].ratio > 0
        return (is_long and decision == "sell") or (not is_long and decision == "buy")

    def should_enter(self, context: AlgorithmContext, chain: OptionChain) -> bool:
        # "Sell" closes a long; only a step that started flat may open a position, so a
        # sell signal never closes a long and writes the contract in the same step.
        decision = self._decision_now(context)
        if not self._flat_at_step or decision == "hold":
            return False
        return decision == "buy" or self.parameters.decision.allow_sell_to_open

    def build_entry(self, context: AlgorithmContext, chain: OptionChain) -> ComboOrder | None:
        ratio = 1 if self._decision_now(context) == "buy" else -1
        return ComboOrder((Leg(self._contract, ratio),), self.parameters.instrument.quantity)

    def _decision_now(self, context: AlgorithmContext) -> Decision:
        if self._decision_time != context.now:
            self._decision_time = context.now
            self._decision = self._live_decision(context.now)
        return self._decision

    def _live_decision(self, now: datetime) -> Decision:
        ready = len(self._history) > self.parameters.prior.lookback_bars
        if not ready or self._history[-1].time != now or not self._preconditions_hold(now, None):
            return "hold"
        return self.analyze(self._history, now).decision

    # ------------------------------------------------------------------ internals

    def _prior_window(
        self, series: Sequence[ContractObservation], current_index: int
    ) -> list[ContractObservation]:
        prior = self.parameters.prior
        if prior.start is not None and prior.end is not None:
            start, end = prior.start, prior.end
            return [o for o in series[: current_index + 1] if start <= o.time.date() <= end]
        first = max(0, current_index - prior.lookback_bars)
        return list(series[first:current_index])

    def _fit(self, window: Sequence[ContractObservation]) -> _Model:
        p = self.parameters
        notes: list[str] = []
        joint = p.data.use_underlying and all(o.underlying_price is not None for o in window)
        with_iv = (
            joint
            and p.data.use_implied_volatility
            and all(o.implied_volatility is not None for o in window)
        )
        if p.data.use_underlying and not joint:
            notes.append("No underlying price in the data: modelling the premium alone.")
        if joint and p.data.use_implied_volatility and not with_iv:
            notes.append("No implied volatility in the data: volatility held fixed.")
        mids = np.array([o.mid for o in window], dtype=np.float64)
        premium_variance = self._premium_noise(window)

        if not joint:
            return self._premium_only_model(mids, premium_variance, notes)

        if p.dynamics.model == "local_linear_trend":
            notes.append(
                "Local linear trend applies to the premium-only model; using a random walk."
            )
        columns = [[o.underlying_price or 0.0 for o in window]]
        variables: tuple[str, ...] = ("underlying",)
        if with_iv:
            columns.append([o.implied_volatility or 0.0 for o in window])
            variables = ("underlying", "volatility")
        levels = np.array(columns, dtype=np.float64).T
        process_noise = self._increment_covariance(np.diff(levels, axis=0))
        fixed_volatility = None if with_iv else self._fixed_volatility(window)
        measurement = {
            "premium": premium_variance,
            "underlying": self._fixed_or(
                p.likelihood.underlying_std, (1e-4 * float(levels[:, 0].mean())) ** 2
            ),
        }
        if with_iv:
            iv_increments = np.diff(levels[:, 1])
            measurement["volatility"] = self._fixed_or(
                p.likelihood.volatility_std, max(0.25 * float(iv_increments.var()), 1e-8)
            )

        def premium(state: Vector, years: float) -> float:
            return self._pricer.price(self._inputs(state, years, fixed_volatility))

        def premium_gradient(state: Vector, years: float) -> Vector:
            greeks = self._pricer.greeks(self._inputs(state, years, fixed_volatility))
            row = [greeks.delta, greeks.vega] if with_iv else [greeks.delta]
            return np.array(row, dtype=np.float64)

        return _Model(
            variables=variables,
            transition=np.eye(len(variables)),
            process_noise=process_noise,
            prior=Gaussian(levels[-1].copy(), process_noise * p.prior.variance_inflation),
            measurement_variance=measurement,
            premium=premium,
            premium_gradient=premium_gradient,
            notes=tuple(notes),
        )

    def _premium_only_model(
        self, mids: Vector, premium_variance: float, notes: list[str]
    ) -> _Model:
        p = self.parameters
        increments = np.diff(mids)
        level_variance = float(self._increment_covariance(increments[:, None])[0, 0])
        if p.dynamics.model == "local_linear_trend":
            transition = np.array([[1.0, 1.0], [0.0, 1.0]])
            process_noise = np.diag([level_variance, level_variance * 0.01])
            mean = np.array([mids[-1], float(increments.mean())])
            variables: tuple[str, ...] = ("premium", "trend")
            selector = np.array([1.0, 0.0])
        else:
            transition = np.eye(1)
            process_noise = np.array([[level_variance]])
            mean = np.array([mids[-1]])
            variables = ("premium",)
            selector = np.array([1.0])
        return _Model(
            variables=variables,
            transition=transition,
            process_noise=process_noise,
            prior=Gaussian(mean, process_noise * p.prior.variance_inflation),
            measurement_variance={"premium": premium_variance},
            premium=lambda state, years: float(selector @ state),
            premium_gradient=lambda state, years: selector,
            notes=tuple(notes),
        )

    def _observation(self, model: _Model, observation: ContractObservation) -> Observation:
        """The measurements available at this tick, as one stacked observation."""
        years = self._years(observation.time)
        rows: list[tuple[float, Callable[[Vector], float], Callable[[Vector], Vector], float]] = []
        size = len(model.variables)
        joint = "underlying" in model.variables
        if joint and observation.underlying_price is not None:
            rows.append(
                (
                    observation.underlying_price,
                    lambda x: float(x[0]),
                    lambda x: np.eye(size)[0],
                    model.measurement_variance["underlying"],
                )
            )
        if "volatility" in model.variables and observation.implied_volatility is not None:
            rows.append(
                (
                    observation.implied_volatility,
                    lambda x: float(x[1]),
                    lambda x: np.eye(size)[1],
                    model.measurement_variance["volatility"],
                )
            )
        rows.append(
            (
                observation.mid,
                lambda x: model.premium(x, years),
                lambda x: model.premium_gradient(x, years),
                model.measurement_variance["premium"],
            )
        )
        return Observation(
            value=np.array([r[0] for r in rows], dtype=np.float64),
            measure=lambda x: np.array([r[1](x) for r in rows], dtype=np.float64),
            jacobian=lambda x: np.vstack([r[2](x) for r in rows]),
            noise=np.diag([r[3] for r in rows]),
        )

    def _forecast(self, model: _Model, state: Gaussian, start: datetime) -> list[ForecastPoint]:
        steps = self.parameters.forecast.horizon_steps
        path = forecast_states(state, model.transition, model.process_noise, steps)
        points = []
        when = start
        for k, predicted in enumerate(path, start=1):
            when = _next_business_day(when)
            points.append(
                ForecastPoint(when, k, model.premium_estimate(predicted, self._years(when)))
            )
        return points

    def _decide(self, price: float, forecast: Estimate) -> Decision:
        margin = self.parameters.decision.threshold_sigmas * forecast.std
        if forecast.mean > price + margin:
            return "buy"
        if forecast.mean < price - margin:
            return "sell"
        return "hold"

    def _preconditions_hold(self, when: datetime, index: int | None) -> bool:
        schedule = self.parameters.schedule
        local = when.astimezone(_NEW_YORK) if when.tzinfo else when
        day = local.date()
        if schedule.start is not None and day < schedule.start:
            return False
        if schedule.end is not None and day > schedule.end:
            return False
        if local.weekday() not in schedule.weekdays:
            return False
        start, end = schedule.session_start, schedule.session_end
        if start is not None and end is not None and not start <= local.time() <= end:
            return False
        if (self._contract.expiry - day).days < schedule.min_days_to_expiry:
            return False
        bar = self._bars if index is None else index + 1
        return bar % schedule.every_n_bars == 0

    def _premium_noise(self, window: Sequence[ContractObservation]) -> float:
        estimated = float(np.mean([((o.ask - o.bid) / 2) ** 2 for o in window]))
        return self._fixed_or(self.parameters.likelihood.premium_std, max(estimated, 1e-6))

    def _fixed_or(self, std: float, estimated_variance: float) -> float:
        if self.parameters.likelihood.model == "gaussian_fixed":
            return std**2
        return estimated_variance

    def _increment_covariance(self, increments: Matrix) -> Matrix:
        prior = self.parameters.prior
        if prior.estimator == "ewma":
            ages = np.arange(len(increments))[::-1]
            weights = 0.5 ** (ages / prior.ewma_halflife_bars)
            weights /= weights.sum()
            centred = increments - weights @ increments
            covariance = (centred * weights[:, None]).T @ centred
        else:
            covariance = np.atleast_2d(np.cov(increments, rowvar=False))
        scale = self.parameters.dynamics.process_noise_scale
        return np.asarray(covariance * scale + np.eye(len(covariance)) * _JITTER, dtype=np.float64)

    def _fixed_volatility(self, window: Sequence[ContractObservation]) -> float:
        implied = [
            self._pricer.implied_volatility(
                o.mid, self._inputs(np.array([o.underlying_price or 0.0]), self._years(o.time), 0.2)
            )
            for o in window
        ]
        values = [v for v in implied if v is not None]
        return float(np.median(values)) if values else 0.2

    def _inputs(self, state: Vector, years: float, fixed_volatility: float | None) -> PricingInputs:
        volatility = fixed_volatility if fixed_volatility is not None else float(state[1])
        return PricingInputs(
            underlying_price=max(float(state[0]), 1e-6),
            strike=self._contract.strike,
            years_to_expiry=max(years, 0.0),
            volatility=max(volatility, 1e-4),
            right=self._contract.right,
            rate=self.parameters.pricing.rate,
            dividend_yield=self.parameters.pricing.dividend_yield,
        )

    def _years(self, when: datetime) -> float:
        return max((self._contract.expiry - when.date()).days, 0) / _DAYS_PER_YEAR


def _next_business_day(when: datetime) -> datetime:
    following = when + timedelta(days=1)
    while following.weekday() >= 5:
        following += timedelta(days=1)
    return following
