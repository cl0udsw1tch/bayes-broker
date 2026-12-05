import type { Metadata } from "next";
import { Suspense } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { PaperCard } from "@/components/papers/paper-card";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { paperListSchema, type Paper } from "@/lib/api/schemas";
import { backendFetch } from "@/lib/backend";

export const metadata: Metadata = { title: "Papers" };

export default function PapersPage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-8 px-6 py-12">
      <PageHeader
        title="Papers"
        description="The reading behind the research. Open a paper to read it here, or follow its link when it can't be shown."
      />
      <Suspense fallback={<ListSkeleton />}>
        <PaperLibrary />
      </Suspense>
    </div>
  );
}

async function PaperLibrary() {
  const papers = await backendFetch("/papers", paperListSchema);
  if (papers.length === 0) {
    return (
      <Card>
        <CardContent className="text-sm text-fg-muted">
          No papers yet. Import a list with{" "}
          <code className="font-mono text-xs text-fg">bayes-broker-import-papers papers.json --archive</code>.
        </CardContent>
      </Card>
    );
  }
  return (
    <div className="flex flex-col gap-10">
      <Section title="Start here" papers={papers.filter((p) => p.start_here)} />
      <Section title="Library" papers={papers.filter((p) => !p.start_here)} />
    </div>
  );
}

function Section({ title, papers }: { title: string; papers: Paper[] }) {
  if (papers.length === 0) return null;
  return (
    <section className="flex flex-col gap-4">
      <h2 className="font-mono text-xs tracking-wider text-fg-subtle uppercase">
        {title} <span className="text-fg-subtle/60">· {papers.length}</span>
      </h2>
      <ul className="grid gap-4 md:grid-cols-2">
        {papers.map((paper) => (
          <li key={paper.id}>
            <PaperCard paper={paper} />
          </li>
        ))}
      </ul>
    </section>
  );
}

function ListSkeleton() {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Skeleton className="h-40" />
      <Skeleton className="h-40" />
    </div>
  );
}
