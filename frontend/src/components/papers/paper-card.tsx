import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Card, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import type { Paper } from "@/lib/api/schemas";
import { linkKindLabel, paperByline, readerSources } from "@/lib/papers";

/** Opens the reader when the paper can be shown here, otherwise its first link. */
export function PaperCard({ paper }: { paper: Paper }) {
  const readable = readerSources(paper).length > 0;
  const external = paper.links[0]?.url;

  const card = (
    <Card className="flex h-full flex-col transition-colors group-hover:border-border-strong group-hover:bg-surface-2/50">
      <CardHeader className="flex-1 pb-5">
        <div className="flex items-start justify-between gap-3">
          <CardTitle className="text-base text-pretty">{paper.title}</CardTitle>
          <div className="flex shrink-0 gap-1.5">
            {paper.archived && <Badge variant="accent">Archived</Badge>}
            {!paper.free && <Badge variant="warning">Paywalled</Badge>}
          </div>
        </div>
        <p className="text-xs text-fg-subtle">{paperByline(paper)}</p>
        {paper.covers && <CardDescription className="mt-2 text-pretty">{paper.covers}</CardDescription>}
        {!readable && paper.fallback && <p className="mt-2 text-xs text-pretty text-fg-subtle">{paper.fallback}</p>}
      </CardHeader>
      <CardFooter className="justify-between gap-4 font-mono text-xs text-fg-subtle">
        <span className="truncate">{paper.links.map((link) => linkKindLabel(link.kind)).join(" · ")}</span>
        <span className="shrink-0 text-fg-muted group-hover:text-fg">{readable ? "Read →" : external ? "Open ↗" : ""}</span>
      </CardFooter>
    </Card>
  );

  if (readable) {
    return (
      <Link href={`/papers/${paper.id}`} className="group block h-full rounded-lg">
        {card}
      </Link>
    );
  }
  if (external) {
    return (
      <a href={external} target="_blank" rel="noreferrer" className="group block h-full rounded-lg">
        {card}
      </a>
    );
  }
  return card;
}
