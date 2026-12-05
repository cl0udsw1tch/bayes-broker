---
title: The Econometrics of Financial Markets
year: 1997
basis: secondary
---

Campbell, Lo and MacKinlay wrote this graduate text to teach the methods of financial econometrics and to survey the empirical literature they are applied to. It moves from statistical models of returns to the economic models that restrict them, deriving each test and reviewing the evidence. The evidence comes almost entirely from US markets. For this library it is the reference for variance-ratio tests, bid–ask noise, event studies and the sampling error in option prices.

## Scope

There are twelve chapters and an appendix on instrumental variables and the generalized method of moments (GMM). After an introduction to returns, compounding and market efficiency, the chapters cover:

- predictability: three versions of the random walk; autocorrelation, portmanteau and variance-ratio tests; long-horizon returns; long-range dependence; unit roots
- market microstructure: nonsynchronous trading, the bid–ask spread, and the discreteness of transaction prices
- event studies
- the CAPM and multifactor pricing models, with the size and power of their tests
- present-value relations
- intertemporal equilibrium: the stochastic discount factor, Hansen–Jagannathan bounds and consumption-based pricing
- derivative pricing: Brownian motion, Black–Scholes and the martingale approach, estimating option-model parameters, implied and stochastic volatility, and Monte Carlo pricing of path-dependent options
- fixed income and affine term-structure models
- nonlinearities: ARCH-type volatility models, kernel regression, neural networks and data snooping

Bayesian methods and frequency-domain methods are left out.

## Key results

1. **Under a random walk, the variance of $q$-period returns is $q$ times the one-period variance. The ratio's distance from one is a weighted sum of autocorrelations.**

   $$
   \begin{aligned}
   VR(q) &= \frac{\operatorname{Var}[r_t(q)]}{q\,\operatorname{Var}[r_t]} = 1 + 2\sum_{k=1}^{q-1}\Big(1 - \frac{k}{q}\Big)\rho(k),\\
   \sqrt{nq}\,\big(\overline{VR}(q) - 1\big) &\;\overset{a}{\sim}\; N\!\left(0,\; \frac{2(2q-1)(q-1)}{3q}\right).
   \end{aligned}
   $$

   Here $r_t$ is the one-period log return, $r_t(q) = r_t + \dots + r_{t-q+1}$ is the $q$-period return, and $\rho(k)$ is the lag-$k$ autocorrelation. $\overline{VR}(q)$ is estimated from $nq$ returns using overlapping $q$-period sums, and $\overset{a}{\sim}$ means "is asymptotically distributed as". This null distribution assumes IID increments. A heteroskedasticity-consistent version needs only uncorrelated increments, which suits returns whose variance changes over time. Positive autocorrelation pushes $VR(q)$ above one, and mean reversion pushes it below.

2. **Bid–ask bounce makes successive price changes negatively correlated, and that covariance identifies the spread (Roll's model).**

   $$
   P_t = P_t^* + \frac{s}{2}\,I_t, \qquad \operatorname{Cov}[\Delta P_{t-1}, \Delta P_t] = -\frac{s^2}{4}, \qquad s = 2\sqrt{-\operatorname{Cov}[\Delta P_{t-1}, \Delta P_t]} .
   $$

   Here $P_t^*$ is the efficient price and $s$ the spread. $I_t = \pm 1$ with equal probability, independently over time, marks whether a trade is at the ask or the bid. If the efficient price stays fixed, price changes have first-order autocorrelation $-1/2$. The same chapter shows how nonsynchronous trading, where stale prices stand in for current ones, creates spurious autocorrelation and cross-autocorrelation in portfolio returns. It also models discrete transaction prices with an ordered probit.

3. **An event study's abnormal returns are residuals from a model of normal returns. Their sum over the event window, averaged across events, gives an approximately normal test statistic.**

   $$
   \begin{aligned}
   \hat\epsilon^*_{i\tau} &= R_{i\tau} - \hat\alpha_i - \hat\beta_i R_{m\tau}, \qquad \widehat{CAR}_i(\tau_1,\tau_2) = \sum_{\tau=\tau_1}^{\tau_2}\hat\epsilon^*_{i\tau},\\
   \theta_1 &= \frac{\overline{CAR}(\tau_1,\tau_2)}{\Big[\frac{1}{N^2}\sum_{i=1}^{N}\sigma_i^2(\tau_1,\tau_2)\Big]^{1/2}} \;\overset{a}{\sim}\; N(0,1).
   \end{aligned}
   $$

   Here $R_{i\tau}$ is firm $i$'s return at event time $\tau$, $R_{m\tau}$ the market return, and $\hat\alpha_i, \hat\beta_i$ the market-model estimates from a pre-event estimation window. $\overline{CAR}$ is the average cumulative abnormal return over $N$ events. Its variance uses $\sigma_i^2(\tau_1,\tau_2) \approx (\tau_2 - \tau_1 + 1)\,\sigma^2_{\epsilon_i}$, where $\sigma^2_{\epsilon_i}$ is the residual variance, when the estimation window is long. The chapter also covers power, clustered event dates, nonparametric tests, uncertain event dates and cross-sectional regressions of abnormal returns.

4. **The Sharpe–Lintner CAPM implies zero intercepts when excess returns are regressed on the market, and the joint finite-sample test of this is an F test.**

   $$
   \begin{aligned}
   Z_{it} &= \alpha_i + \beta_i Z_{mt} + \epsilon_{it},\\
   J_1 &= \frac{T-N-1}{N}\left[1 + \frac{\hat\mu_m^2}{\hat\sigma_m^2}\right]^{-1}\hat\alpha^{\top}\hat\Sigma^{-1}\hat\alpha \;\sim\; F_{N,\,T-N-1} .
   \end{aligned}
   $$

   Here $Z_{it}$ and $Z_{mt}$ are the excess returns of asset $i$ and the market over $T$ periods, and $\hat\alpha$ is the vector of $N$ estimated intercepts. $\hat\Sigma$ is the residual covariance matrix, and $\hat\mu_m$ and $\hat\sigma_m$ are the sample mean and standard deviation of $Z_{mt}$. The distribution is exact under IID normal errors. The quadratic form measures how much the squared Sharpe ratio of the ex post tangency portfolio exceeds the market's. The book extends the test to the Black zero-beta CAPM, to GMM for non-normal returns, and to multifactor models.

5. **A log-linear approximation to the return identity implies that prices must forecast future dividends, future returns, or both.**

   $$
   \begin{aligned}
   r_{t+1} &\approx k + \rho\,p_{t+1} + (1-\rho)\,d_{t+1} - p_t,\\
   p_t &\approx \frac{k}{1-\rho} + \mathrm{E}_t\sum_{j=0}^{\infty}\rho^{j}\big[(1-\rho)\,d_{t+1+j} - r_{t+1+j}\big].
   \end{aligned}
   $$

   Here $p_t$, $d_t$ and $r_{t+1}$ are the log price, log dividend and log return. $\rho = 1/(1 + e^{\overline{d-p}})$ is slightly below one, where $\overline{d-p}$ is the average log dividend–price ratio, and $k$ is a constant depending on $\rho$. The second line comes from solving the first forward and ruling out rational bubbles. It turns present-value models into linear restrictions, tested with long-horizon regressions, volatility tests and vector autoregressions. It also splits unexpected returns into news about dividends and news about future returns.

6. **When Black–Scholes volatility is estimated from $n$ returns, the estimated option price inherits the sampling error through its sensitivity to variance (the delta method).**

   $$
   \begin{aligned}
   \sqrt{n}\,\big(\hat\sigma^2 - \sigma^2\big) &\;\overset{a}{\sim}\; N\big(0,\; 2\sigma^4\big),\\
   \sqrt{n}\,\big(C(\hat\sigma^2) - C(\sigma^2)\big) &\;\overset{a}{\sim}\; N\!\left(0,\; 2\sigma^4\Big(\frac{\partial C}{\partial \sigma^2}\Big)^2\right).
   \end{aligned}
   $$

   Here $\hat\sigma^2$ is the maximum-likelihood variance estimate from $n$ IID normal log returns, and $C(\sigma^2)$ is the Black–Scholes price as a function of variance. The error depends on the number of returns, not the calendar span they cover. Sampling more finely therefore sharpens the volatility estimate, though not the drift estimate. The chapter also covers implied-volatility estimators, the effect of predictable returns, stochastic volatility, and how many simulated paths Monte Carlo pricing needs.

## Where to start

- **Predictability of asset returns.** Variance ratios and autocorrelation tests check whether a random-walk state equation fits premiums, the underlying and implied volatility at 30-second to 1-minute horizons. Use the heteroskedasticity-consistent version, since intraday variance moves.
- **Market microstructure.** In Roll's model the bounce term $\tfrac{s}{2}I_t$ is pure measurement noise with variance $s^2/4$. This gives a floor for the Kalman filter's observation variance on traded prices. Nonsynchronous trading warns that option and underlying prices can be stale relative to each other.
- **Event-study analysis.** This is the template for measuring abnormal moves in premiums or implied volatility around scheduled announcements.
- **Derivative pricing models.** The sections on estimating parameters, the precision of option-price estimates, implied volatility and stochastic volatility show how uncertainty about $\sigma$ becomes uncertainty about price. That is the same propagation the EKF does through vega.
