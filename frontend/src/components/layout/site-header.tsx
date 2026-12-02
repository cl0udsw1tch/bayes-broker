import Link from "next/link";
import { NavLink } from "./nav-link";

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-bg/80 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-6 px-6">
        <Link href="/" className="flex items-center gap-2 font-mono text-sm font-medium tracking-tight">
          <span aria-hidden className="size-2 rounded-full bg-accent shadow-[0_0_12px] shadow-accent/60" />
          bayes_broker
        </Link>
        <nav className="flex items-center gap-1">
          <NavLink href="/">Overview</NavLink>
          <NavLink href="/ui">Components</NavLink>
        </nav>
      </div>
    </header>
  );
}
