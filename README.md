# Bayes Broker

Research platform for measuring the efficacy of options trading strategies through backtesting and paper trading.

| Part        | Stack                                                          | Status      |
| ----------- | -------------------------------------------------------------- | ----------- |
| `frontend/` | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4  | Scaffolded  |
| `backend/`  | Python 3.12+, FastAPI, SQLAlchemy 2 (async), Alembic; backtests run on QuantConnect | Scaffolded |
| Database    | PostgreSQL 18, owned by the backend (schema and migrations)    | Local setup below |

The backend is the only service that talks to the database. The frontend reads and writes exclusively through the backend's HTTP API, called server-side.

Vendor research (backtesting engines, historical options data, underlying prices, paper trading) and the reasoning behind current choices: [docs/vendors.md](docs/vendors.md).

**Credentials** (database URL, QuantConnect, AWS) live only in the gitignored `backend/.env` and `frontend/.env`, never in global config such as `~/.aws`. AWS CLI work goes through the account-guarded `bayes-broker-aws` wrapper; see [docs/aws.md](docs/aws.md).

## Frontend

### Prerequisites

- Node.js 24+

### Setup

```sh
cd frontend
cp .env.example .env      # BACKEND_URL defaults to http://localhost:8000
npm install
npm run dev
```

The app runs at <http://localhost:3000>. The home page shows whether the backend's `GET /health` is reachable.

### Scripts

| Command             | Purpose              |
| ------------------- | -------------------- |
| `npm run dev`       | Start the dev server |
| `npm run build`     | Production build     |
| `npm run lint`      | ESLint               |
| `npm run typecheck` | TypeScript, no emit  |

### Structure

```
frontend/src/
├── app/                    # Routes (App Router)
│   └── ui/                 # Component showcase at /ui
├── components/
│   ├── layout/             # App shell (header, nav)
│   └── ui/                 # Shared UI component library
└── lib/
    ├── backend.ts          # Server-only client for the Python backend API
    └── cn.ts               # className merge helper
```

### Design system

Dark-only, minimal. All colors are semantic tokens defined in `src/app/globals.css` (`bg`, `surface`, `border`, `fg`, `accent`, `positive`, `negative`, …). The default Tailwind palette is disabled, so `bg-surface` and `text-fg-muted` work but `bg-zinc-900` does not — retheme by editing the tokens, not components.

Components in `src/components/ui/` are dependency-light and server-component friendly; only `Dialog` is a client component, built on the native `<dialog>` element. Variants use `class-variance-authority`. Each component is imported from its own file:

```tsx
import { Button } from "@/components/ui/button";
```

Available: `Badge`, `Button`, `Card`, `Dialog`, `Field`, `Input`, `Kbd`, `Label`, `Select`, `Separator`, `Skeleton`, `Spinner`, `Stat`, `Table`, `Textarea`. See them all at `/ui`.

### Notes

- **Cache Components is on** (`next.config.ts`). Uncached data reads, such as backend API calls, must sit inside a `<Suspense>` boundary or be cached with `"use cache"`; see `src/app/page.tsx` for the pattern.
- Next.js 16 differs from older versions; `frontend/AGENTS.md` points coding agents at the version-matched docs in `node_modules/next/dist/docs/`.

## Database

Local development uses PostgreSQL 18 from Homebrew:

```sh
brew install postgresql@18
brew services start postgresql@18                       # starts now and at login
/opt/homebrew/opt/postgresql@18/bin/createdb bayes_broker
```

Connection URL: `postgresql://<your macOS username>@localhost:5432/bayes_broker` (local trust auth, no password). Homebrew doesn't put `postgresql@18` binaries on `PATH`; add `/opt/homebrew/opt/postgresql@18/bin` to it to use `psql` directly.

## Backend

### Setup

```sh
cd backend
python3 -m venv .venv
.venv/bin/pip install -e . --group dev
cp .env.example .env                                   # set DATABASE_URL; QuantConnect creds optional
.venv/bin/alembic upgrade head                         # creates tables and the configuration row
.venv/bin/bayes-broker-register-user you@example.com "Your Name"
.venv/bin/uvicorn bayes_broker.main:create_app --factory --reload
```

The API runs at <http://localhost:8000> (interactive docs at `/docs`). Until real authentication exists, requests identify the user with an `X-User-Id` header; that lives in one dependency (`api/deps.py:get_current_user`), so swapping in real auth touches nothing else.

Checks: `.venv/bin/ruff check src migrations`, `.venv/bin/ruff format src migrations`, `.venv/bin/mypy` (strict).

### Structure

```
backend/src/bayes_broker/
├── algorithms/          # Algorithm interface + implementations. Stdlib-only, Python 3.11:
│                        #   uploaded verbatim into vendor runtimes (QuantConnect).
├── engine/              # In-house backtest engine (OOP). BacktestSimulation replays option
│                        #   chains through an algorithm; LocalBacktestEngine drives it from a
│                        #   vendor's MarketData feed. Collaborators: Portfolio, FillModel, StepContext.
├── vendors/             # Every external API call lives here.
│   ├── ports.py         #   Contracts: BacktestEngine, PaperTradingEngine, MarketData (+ ChainFeed)
│   ├── catalog.py       #   VendorCatalog: the one place a vendor id becomes an engine
│   ├── quantconnect/    #   Implemented: REST client, backtest engine, LEAN runtime host
│   ├── unimplemented.py #   Placeholder engine for data vendors not built yet
│   └── brokers.py       #   Stubs: paper trading on QuantConnect, Alpaca, IBKR, Tradier, tastytrade
├── backtesting/         # Feature modules, each with models / repository / service / schemas / router
├── paper_trading/
├── configuration/       #   App-wide settings row (vendor choices, default cash)
├── users/
├── health/
├── algorithm_catalog/   # Algorithm discovery + parameter validation (no database)
├── db/                  # Declarative base, Database, UnitOfWork
└── api/                 # Dependency wiring and error → HTTP status mapping
```

### Rules the layout enforces

- **Database queries only in `repository.py`.** Services get repositories through a `UnitOfWork` (one transaction per `async with`) and never see a session.
- **External API calls only in `vendors/`.** Services depend on the ports in `vendors/ports.py` and get implementations from `VendorCatalog`, so they never import a concrete vendor.
- **No transaction stays open across a vendor call.** Backtests and paper deployments run as background tasks that take short transactions between vendor calls.
- **Algorithms never import a vendor SDK.** They talk to `AlgorithmContext`; each engine adapts its own runtime to it (see `vendors/quantconnect/runtime/main.py`).

### Extending

- **New algorithm:** subclass `Algorithm` (or `CreditSpreadAlgorithm`) in `algorithms/`, declare `key`, `name`, `description` and a frozen `parameters_type` dataclass, implement `universe` / `build_entry` / `should_exit`, and add it to `ALGORITHMS`. The API picks it up, including a JSON schema for its parameters.
- **New data vendor:** a vendor doesn't need to be a class. Write a module under `vendors/` with an async generator `feed(request: ChainRequest) -> AsyncIterator[ChainSnapshot]` and a `Coverage` describing what it serves (tickers, dates, interval, quotes vs trades, intraday windows). In `catalog.py`, wrap it as `MarketData(name, coverage, feed)` (bind credentials with `functools.partial`), return `LocalBacktestEngine(market_data)` from the catalog's `match`, and mark its `VendorInfo` `implemented=True`.
- **New engine vendor** (runs backtests itself, like QuantConnect) or **paper broker:** implement `BacktestEngine` / `PaperTradingEngine` from `vendors/ports.py` and wire it the same way. A new enum member also needs an Alembic migration for the widened CHECK constraint.

### Known gaps

- QuantConnect's API needs the paid Researcher tier, so `vendors/quantconnect` hasn't been exercised against the live API; its response models follow the docs and may need adjusting.
- Background runs are in-process (`BackgroundTasks`): a server restart strands runs in `queued`/`running`. A job queue (e.g. arq) is the fix once that matters.
- The local engine has no margin or buying-power model (position limits come from `max_open_trades`), settles expiries as cash at intrinsic value, and fills orders against the snapshot that triggered them. It runs in the API process, so long intraday replays should move to a worker.
- Authentication is a placeholder header (see Setup).
