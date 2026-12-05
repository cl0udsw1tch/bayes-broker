import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { PaperReader } from "@/components/papers/paper-reader";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { paperSchema } from "@/lib/api/schemas";
import { BackendError, backendFetch } from "@/lib/backend";
import { linkKindLabel, paperByline, readerSources } from "@/lib/papers";

export default function PaperPage({ params }: PageProps<"/papers/[id]">) {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-8 px-6 py-10">
      <Link href="/papers" className="self-start text-xs text-fg-subtle transition-colors hover:text-fg">
        ← Papers
      </Link>
      <Suspense fallback={<Skeleton className="h-[36rem]" />}>
        <PaperDetail params={params} />
      </Suspense>
    </div>
  );
}

async function PaperDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const paper = await backendFetch(`/papers/${encodeURIComponent(id)}`, paperSchema).catch((error: unknown) => {
    // A malformed id is a 422 from the backend; either way there's no such paper.
    if (error instanceof BackendError && (error.status === 404 || error.status === 422)) notFound();
    throw error;
  });
  const sources = readerSources(paper);

  return (
    <>
      <PageHeader
        title={paper.title}
        description={paperByline(paper)}
        eyebrow={
          <div className="flex gap-1.5">
            {paper.start_here && <Badge variant="accent">Start here</Badge>}
            {paper.archived && <Badge variant="accent">Archived</Badge>}
            {!paper.free && <Badge variant="warning">Paywalled</Badge>}
          </div>
        }
      />
      {paper.covers && <p className="-mt-4 text-sm text-fg-muted">For: {paper.covers}</p>}
      {sources.length > 0 && <PaperReader title={paper.title} sources={sources} />}
      <Card>
        <CardHeader>
          <CardTitle>Links</CardTitle>
          {sources.length === 0 && paper.fallback && <p className="text-sm text-fg-muted">{paper.fallback}</p>}
        </CardHeader>
        <CardContent>
          <ul className="flex flex-col divide-y divide-border/60">
            {paper.links.map((link) => (
              <li key={link.url} className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 py-2.5">
                <div className="flex min-w-0 flex-col gap-0.5">
                  <span className="text-sm text-fg">{linkKindLabel(link.kind)}</span>
                  {link.kind === "course_copy" && (
                    <span className="text-xs text-fg-subtle">A teaching copy on a course page, not an official release.</span>
                  )}
                  {link.note && <span className="text-xs text-fg-subtle">{link.note}</span>}
                </div>
                <a
                  href={link.url}
                  target="_blank"
                  rel="noreferrer"
                  className="max-w-full truncate font-mono text-xs text-fg-muted transition-colors hover:text-fg"
                >
                  {new URL(link.url).host} ↗
                </a>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </>
  );
}
