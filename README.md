# Bayes Broker

Research platform for measuring the efficacy of options trading strategies through backtesting and paper trading.

| Part        | Stack                                                          | Status      |
| ----------- | -------------------------------------------------------------- | ----------- |
| `frontend/` | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4  | Scaffolded  |
| `backend/`  | Python — strategy research; backtests run on QuantConnect (LEAN) cloud | Not started |
| Database    | PostgreSQL 18, owned by the backend (schema and migrations)    | Local setup below |

The backend is the only service that talks to the database. The frontend reads and writes exclusively through the backend's HTTP API, called server-side.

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

To be defined.
