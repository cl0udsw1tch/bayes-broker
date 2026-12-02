import "server-only";

// The Python backend owns the database; the frontend only ever reads and
// writes through its HTTP API, from the server.
const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

export async function backendFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BACKEND_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) throw new Error(`Backend ${init?.method ?? "GET"} ${path} failed: ${res.status}`);
  return res.json() as Promise<T>;
}

export async function isBackendReachable() {
  try {
    // Short timeout so a hung backend can't stall the page render.
    const res = await fetch(`${BACKEND_URL}/health`, { signal: AbortSignal.timeout(2000) });
    return res.ok;
  } catch {
    return false;
  }
}
