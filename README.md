# Bayes Broker

Research platform for measuring the efficacy of options trading strategies through backtesting and paper trading.

## Repository layout

| Path | What it is | Docs |
| --- | --- | --- |
| `backend/` | Python service (FastAPI, Python 3.12+) that owns the database, runs backtests and paper trading, and talks to every vendor. Built as plugins: database, storage, auth and vendors are each swappable packages. | **[backend/README.md](backend/README.md)** |
| `frontend/` | Next.js 16 app (React 19, TypeScript, Tailwind CSS 4). Talks only to the backend's HTTP API, server-side. | [Frontend](#frontend) below |
| `docs/` | Decisions and setup: vendor research, AWS setup. | [vendors.md](docs/vendors.md), [aws.md](docs/aws.md) |

How the pieces connect:

- **Database:** PostgreSQL 18, owned by the backend. The frontend never touches it.
- **Market data:** Parquet files in S3 (`bayes-broker-market-data`), queried in place with DuckDB.
- **Backtests:** run on the in-house engine or on QuantConnect, depending on the configured vendor.

**Credentials** (database URL, QuantConnect, AWS) live only in the gitignored `backend/.env` and `frontend/.env`, never in global config such as `~/.aws`.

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

## Local Postgres

Local development uses PostgreSQL 18 from Homebrew:

```sh
brew install postgresql@18
brew services start postgresql@18                       # starts now and at login
/opt/homebrew/opt/postgresql@18/bin/createdb bayes_broker
```

Connection URL for `backend/.env`: `postgresql+asyncpg://<your macOS username>@localhost:5432/bayes_broker` (local trust auth, no password). Homebrew doesn't put `postgresql@18` binaries on `PATH`; add `/opt/homebrew/opt/postgresql@18/bin` to it to use `psql` directly.

## Backend

See **[backend/README.md](backend/README.md)**: setup, the plugin architecture, how to add a database, storage backend, auth provider, vendor, feature or algorithm, configuration, and the trading rules.
