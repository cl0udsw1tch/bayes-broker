# Paper library

The source of truth for the app's **Papers** tab. The backend imports this folder into
Postgres; archived PDFs live in the object store (`papers/<id>.pdf`), not here.

```
papers/
├── library.json        Categories (in display order) and papers
└── summaries/          One markdown summary per paper
```

## Import

```sh
cd backend
.venv/bin/bayes-broker-import-papers ../papers --archive
```

Categories are matched by `key` and papers by title and year, so re-importing revises
them rather than duplicating them. The import overwrites every field, so edit this
folder rather than the database. `--archive` copies each paper's PDF from its preferred
official source into the object store, skipping papers that already have a copy.
Teaching copies (`course_copy` links) are never copied; the reader shows them from
their source.

## `library.json`

- `categories`: `{key, name, description}` in display order. Keys are kebab-case.
- `papers`:
  - `title`, `authors`, `year`, `journal`
  - `covers`: what we read the paper for
  - `free`, `start_here`
  - `links`: `{kind, url, note?}` in order of preference. The kinds are `arxiv`, `author`, `working_paper`, `repository`, `publisher`, `course_copy`, `abstract`, `summary` and `derivation`.
  - `fallback`: where to look when no link has the paper
  - `category`: a category key
  - `tags`: kebab-case topics, reusing existing ones where they fit

## Summaries

`summaries/<year>-<title-slug>.md`. Front matter names the paper; the body is markdown with
`$inline$` and `$$display$$` LaTeX (KaTeX):

```
---
title: Volatility is Rough
year: 2018
basis: paper
---
```

`basis` is `paper` when the summary was checked against the paper's text, `secondary`
when it was written from the literature because the text wasn't available.

Each summary has these sections:
- an opening paragraph: the question and the answer
- `## Setting`: notation, every symbol defined
- `## Key results`: numbered, each a bold claim, its equation and an explanation
- optionally `## Why it holds`
- `## In practice`

Write in your own words, and quote nothing longer than a short phrase.
