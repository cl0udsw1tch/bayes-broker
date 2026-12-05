import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { PaperCard } from "@/components/papers/paper-card";
import { TagLink } from "@/components/papers/tag-link";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { paperCategoryListSchema, paperListSchema } from "@/lib/api/schemas";
import { backendFetch } from "@/lib/backend";
import { cn } from "@/lib/cn";
import { groupByCategory, tagCounts, tagParamSchema } from "@/lib/papers";

export const metadata: Metadata = { title: "Papers" };

export default function PapersPage({ searchParams }: PageProps<"/papers">) {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-8 px-6 py-12">
      <PageHeader
        title="Papers"
        description="The reading behind the research, by topic. Open a paper for its summary and the paper itself; filter by tag to follow a thread across topics."
      />
      <Suspense fallback={<ListSkeleton />}>
        <PaperLibrary searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

async function PaperLibrary({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const [{ tag: tagParam }, papers, categories] = await Promise.all([
    searchParams,
    backendFetch("/papers", paperListSchema),
    backendFetch("/papers/categories", paperCategoryListSchema),
  ]);
  const tag = tagParamSchema.parse(tagParam);

  if (papers.length === 0) {
    return (
      <Card>
        <CardContent className="text-sm text-fg-muted">
          No papers yet. Import the library with{" "}
          <code className="font-mono text-xs text-fg">bayes-broker-import-papers ../papers --archive</code>.
        </CardContent>
      </Card>
    );
  }

  const shown = tag ? papers.filter((paper) => paper.tags.includes(tag)) : papers;
  // Tags that link papers are the useful filters; single-use ones fold away.
  const counts = tagCounts(papers);
  const shared = counts.filter(([, count]) => count > 1);
  const single = counts.filter(([, count]) => count === 1);
  return (
    <div className="flex flex-col gap-10">
      <nav aria-label="Tags" className="flex flex-col gap-2">
        <div className="flex items-baseline justify-between gap-4">
          <h2 className="font-mono text-xs tracking-wider text-fg-subtle uppercase">Tags</h2>
          {tag && (
            <Link href="/papers" className="text-xs text-fg-muted transition-colors hover:text-fg">
              Clear filter · showing {shown.length} of {papers.length}
            </Link>
          )}
        </div>
        <TagList tags={shared} selected={tag} />
        {single.length > 0 && (
          <details open={single.some(([name]) => name === tag)} className="group">
            <summary className="cursor-pointer list-none text-xs text-fg-subtle transition-colors hover:text-fg">
              <span className="group-open:hidden">+ {single.length} more tags, each on one paper</span>
              <span className="hidden group-open:inline">− Fewer tags</span>
            </summary>
            <TagList tags={single} selected={tag} className="mt-2" />
          </details>
        )}
      </nav>
      {groupByCategory(shown, categories).map((section) => (
        <section key={section.key} aria-labelledby={`category-${section.key}`} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1">
            <h2 id={`category-${section.key}`} className="text-sm font-medium text-fg">
              {section.name} <span className="font-mono text-xs text-fg-subtle">· {section.papers.length}</span>
            </h2>
            {section.description && <p className="text-xs text-pretty text-fg-subtle">{section.description}</p>}
          </div>
          <ul className="grid gap-4 md:grid-cols-2">
            {section.papers.map((paper) => (
              <li key={paper.id}>
                <PaperCard paper={paper} />
              </li>
            ))}
          </ul>
        </section>
      ))}
      {tag && shown.length === 0 && <p className="text-sm text-fg-muted">No papers are tagged {tag}.</p>}
    </div>
  );
}

function TagList({ tags, selected, className }: { tags: [string, number][]; selected?: string; className?: string }) {
  return (
    <ul className={cn("flex flex-wrap gap-1.5", className)}>
      {tags.map(([name, count]) => (
        // The selected tag links back to the unfiltered list.
        <li key={name}>
          <TagLink tag={name} count={count} active={name === selected} href={name === selected ? "/papers" : undefined} />
        </li>
      ))}
    </ul>
  );
}

function ListSkeleton() {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Skeleton className="h-48" />
      <Skeleton className="h-48" />
    </div>
  );
}
