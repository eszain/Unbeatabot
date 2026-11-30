# Unbeatabot web app

The start of the web app for playing Unbeatabot in a browser. Right now it is a copy of the
[Animate UI](https://animate-ui.com) landing page, to build on.

## Where it comes from

Copied on 2026-11-30 from [imskyleen/animate-ui](https://github.com/imskyleen/animate-ui) at commit
`a878289`, from `apps/v2` (the current animate-ui.com; the repo has no `apps/www` any more). Only the
landing page and what it imports were copied, at the same paths (`app/(home)`, `components/home`,
`components/layout`, `components/docs`, `components/ui`, `demos`, `lib`, `registry`), plus the favicons
and two demo images. Changes from the original:

- `app/layout.tsx`: the docs site's content source, search dialog and changelog script are gone.
- `next.config.mjs`: no MDX, redirects or v1 rewrites.
- `app/global.css`: Tailwind scans the published `@animate-ui/react` package instead of the monorepo
  source, and no longer scans the Vue demos.
- `package.json`: the published `@animate-ui/react` 2.4.6 instead of the workspace package, with the
  versions from the monorepo's catalog.

Animate UI is under the MIT + Commons Clause licence, kept in `LICENSE-animate-ui.md`: it can be used
and changed as part of this app, but its components must not be sold or redistributed on their own.

## Run it

```bash
pnpm install
pnpm dev            # http://localhost:3000
pnpm build && pnpm start
```

The header's Docs, Primitives and Icons links, and "Get started", point at pages that were not copied,
so they 404 (Next.js also prefetches them, which shows as 404s in the console). Like the original,
the page can jump down on load in an automated browser.
