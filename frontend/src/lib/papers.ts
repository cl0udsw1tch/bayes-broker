import { z } from "zod";
import type { Paper, PaperCategory } from "@/lib/api/schemas";

/** Somewhere the reader can frame the paper's PDF from. */
export type ReaderSource = { key: string; label: string; url: string };

const LINK_KINDS: Record<string, string> = {
  arxiv: "arXiv",
  author: "Author's copy",
  working_paper: "Working paper",
  repository: "Repository",
  publisher: "Publisher",
  course_copy: "Course copy",
  abstract: "Abstract",
  summary: "External summary",
  derivation: "Derivation",
};

export function linkKindLabel(kind: string): string {
  return LINK_KINDS[kind] ?? kind.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
}

/** Our archived copy first (served by the backend, so it always frames), then the PDFs the links lead to. */
export function readerSources(paper: Paper): ReaderSource[] {
  const sources: ReaderSource[] = paper.archived
    ? [{ key: "archive", label: "Archived copy", url: `/api/papers/${paper.id}/pdf` }]
    : [];
  paper.links.forEach((link, index) => {
    if (link.pdf_url) sources.push({ key: `link-${index}`, label: linkKindLabel(link.kind), url: link.pdf_url });
  });
  return sources;
}

/** "Avellaneda and Lee", "Cont, Kukanov and Stoikov". */
export function formatAuthors(authors: string[]): string {
  if (authors.length <= 2) return authors.join(" and ");
  return `${authors.slice(0, -1).join(", ")} and ${authors.at(-1)}`;
}

export function paperByline(paper: Paper): string {
  return [formatAuthors(paper.authors), paper.journal, String(paper.year)].filter(Boolean).join(" · ");
}

/** A tag from the URL: kebab-case, as the backend stores them; anything else is ignored. */
export const tagParamSchema = z
  .string()
  .regex(/^[a-z0-9]+(-[a-z0-9]+)*$/)
  .optional()
  .catch(undefined);

export function tagHref(tag: string): string {
  return `/papers?tag=${encodeURIComponent(tag)}`;
}

/** Tags by how many papers carry them, then alphabetically. */
export function tagCounts(papers: Paper[]): [tag: string, count: number][] {
  const counts = new Map<string, number>();
  for (const tag of papers.flatMap((p) => p.tags)) counts.set(tag, (counts.get(tag) ?? 0) + 1);
  return [...counts].sort(([a, x], [b, y]) => y - x || a.localeCompare(b));
}

export type CategorySection = { key: string; name: string; description: string | null; papers: Paper[] };

/** Papers grouped by category in the library's order; uncategorized papers last. Empty sections are dropped. */
export function groupByCategory(papers: Paper[], categories: PaperCategory[]): CategorySection[] {
  const sections: CategorySection[] = categories.map((c) => ({ ...c, papers: [] }));
  const other: CategorySection = { key: "other", name: "Other", description: null, papers: [] };
  for (const paper of papers) {
    (sections.find((s) => s.key === paper.category) ?? other).papers.push(paper);
  }
  return [...sections, other].filter((s) => s.papers.length > 0);
}
