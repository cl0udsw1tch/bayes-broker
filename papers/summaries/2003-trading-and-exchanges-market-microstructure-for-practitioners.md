---
title: Trading and Exchanges: Market Microstructure for Practitioners
year: 2003
basis: secondary
---

Harris's book is a long, practitioner-oriented account of how trading works: the orders and market structures, the traders and their motives, and how their interplay produces liquidity, spreads and volatility. It is written almost entirely in prose, for industry entrants, business students and regulators, and contains very few equations. It is in this library for the economic reasoning behind the formal models: who loses to whom when a quote is hit, why spreads exist, and why some price moves reverse. The formulas below are compact renderings, in our notation, of arguments the book makes in words.

## Scope

After an introduction and a chapter of trading stories, 27 chapters follow in seven parts:

- the structure of trading: the industry, orders and their properties, market structures, order-driven markets with their precedence rules, and brokers
- the benefits of trade: why people trade and what makes a good market
- speculators: informed traders and market efficiency, order anticipators who profit by predicting others' orders, and bluffers and manipulation
- liquidity suppliers: dealers, bid/ask spreads, block traders, value traders, arbitrageurs and buy-side traders
- the origins of liquidity and volatility
- evaluation: measuring liquidity and transaction costs, and evaluating and predicting performance
- market structure: index and portfolio markets, specialists, internalization and crossing, competition among markets, floor versus automated trading, bubbles and circuit breakers, and insider trading

A recurring taxonomy sorts traders into three kinds. Utilitarian traders trade for benefits other than trading profits, such as investing or hedging. Profit-motivated traders are speculators and dealers. Futile traders expect profits they will not, on average, earn.

## Key results

1. **Trading is a zero-sum game before costs, so speculators profit only at other traders' expense.**

   $$
   \underbrace{q\,(V - p)}_{\text{buyer}} + \underbrace{q\,(p - V)}_{\text{seller}} = 0
   $$

   Here $q$ shares trade at price $p$, and $V$ is the value they turn out to have. Measured against the market average, gains and losses across all traders cancel, and after commissions, spreads and impact they sum to less than zero. Utilitarian traders accept expected trading losses as the price of the benefits they seek, and those losses fund the profits of speculators and dealers.

2. **Dealers set spreads so that what they earn from uninformed traders covers their losses to informed traders plus their ordinary costs.** If a fraction $\pi$ of trades comes from traders who know the direction of the coming value change $\Delta V$, zero expected profit requires

   $$
   (1-\pi)\,\frac{s}{2} + \pi\Big(\frac{s}{2} - \mathbb{E}\,|\Delta V|\Big) - c = 0 \;\Longrightarrow\; \frac{s}{2} = c + \pi\,\mathbb{E}\,|\Delta V|
   $$

   $s$ is the spread and $c$ the dealer's cost per trade. The first term is the transaction-cost component, covering processing, capital and inventory risk. The second is the adverse-selection component. It widens when informed traders are more common or know more, which means more volatile values, and narrows when uninformed volume grows. Dealers also learn from order flow, raising their value estimates after buys and lowering them after sells.

3. **Dealers manage inventory by shifting both quotes together, not by widening them.**

   $$
   a = \hat V - \kappa I + \frac{s}{2}, \qquad b = \hat V - \kappa I - \frac{s}{2}
   $$

   $\hat V$ is the dealer's value estimate, $I$ the inventory (positive when long), and $\kappa > 0$. A dealer who is long lowers both quotes, attracting buyers and discouraging sellers, and does the reverse when short.

4. **A standing limit order is a free option written to the rest of the market.** A buy order at $b$ works like a put struck at $b$: traders who learn first exercise it only when value has fallen below $b$. Its value to them is roughly

   $$
   \mathbb{E}\big[(b - V_{t+\tau})^{+}\big]
   $$

   where $\tau$ is how long the order stands unmonitored. The option is worth more when values are volatile and orders are left longer. So limit-order traders must watch and revise their orders, and they need compensation for writing the option, one reason spreads exist.

5. **Fundamental volatility persists, while transitory volatility reverses, so the two separate across horizons.**

   $$
   p_t = V_t + e_t, \qquad \operatorname{Var}(p_{t+k} - p_t) = k\,\sigma_V^2 + 2\big(\sigma_e^2 - \operatorname{Cov}(e_{t+k}, e_t)\big)
   $$

   $V_t$ is fundamental value, a random walk with variance $\sigma_V^2$ per period, and $e_t$ a stationary transitory deviation with variance $\sigma_e^2$. Fundamental volatility comes from information. Transitory volatility comes from uninformed traders' demands for liquidity and the cost of meeting them, which includes bid–ask bounce and temporary price pressure. It makes short-horizon variance per period exceed long-horizon variance and price changes negatively autocorrelated. Harris treats it as a symptom of illiquidity.

6. **Transaction costs are measured against a benchmark price, and the effective spread is the basic measure.**

   $$
   \text{effective spread} = 2\,d\,(p - m), \qquad \text{cost} = d\,q\,(p - p_{\text{bench}})
   $$

   $d = +1$ for a buy and $-1$ for a sell, $m$ is the quote midpoint when the trade happens, and $p_{\text{bench}}$ is a reference price. The effective spread captures trades inside or outside the quotes. The choice of benchmark matters, because a benchmark set after trading starts already contains part of the order's own impact.

## Where to start

- **Dealers and bid/ask spreads:** the adverse-selection versus cost split explains how option market-makers price their spreads, and when crossing them is worth it.
- **Orders and order-driven markets:** limit orders as options and precedence rules, needed to model fills when quoting option premiums.
- **Volatility:** fundamental versus transitory volatility is the random-walk-plus-noise structure of a Kalman observation model.
- **Order anticipators and bluffers:** signals built on visible order flow attract front-runners and can be faked.
- **Liquidity and transaction cost measurement:** how to benchmark simulated fills in backtests.
