---
title: "Global Policy: Auto-SEO Synchronization & Search Engine Personal Name Exclusion (Rule 019)"
module: "25_BUSINESS_REQUIREMENTS"
category: "GLOBAL-POLICY"
document_type: "POLICY"
product: "PrathamOne EduOS"
edition: "Coaching Institute Edition"
version: "1.0.0"
doc_version: "1.0"
created_date: "2026-12-03"
updated_date: "2026-12-03"
author: "Jawahar R Mallah"
organization: "Smritisys & AITDL Networks"
status: "Approved"
tags: ["seo", "auto-seo", "privacy", "search-exclusion", "prathamone-com", "rule-019"]
entities: ["PublicWebsite", "SeoPolicy"]
api_routes: []
related_modules: ["public-website"]
---

# RULE 019 — Auto-SEO Synchronization & Search Engine Privacy Exclusion Governance

**Product:** PrathamOne EduOS  
**Public Portal:** `https://prathamone.com` (`prathameduos/webone`)  
**Policy Status:** MANDATORY — ALL REPOSITORY WORKFLOWS & CODING AGENTS  

---

## 1. Auto-SEO Synchronization Mandate

Whenever any public webpage (`public/**/*.html`), content catalog (`content/*.json`), or static generator (`scripts/generate-*.mjs`, `scripts/manage-releases.mjs`) on `prathamone.com` is created, edited, or updated:

1. **Automated Tag & Sitemap Generation (`npm run seo:sync` / `node scripts/generate-seo.mjs`):**
   - Automatically injects or refreshes `<link rel="canonical" href="https://prathamone.com/..." />`, `<meta name="robots">`, `<meta name="description">`, OpenGraph (`og:*`), Twitter Cards (`twitter:*`), and Schema.org `@graph` JSON-LD (`WebPage` / `TechArticle` / `BreadcrumbList`) on any newly added or edited indexable page.
   - Rebuilds `public/sitemap.xml` (all indexable canonical URLs) and `public/sitemap-videos.xml` while strictly omitting `noindex` portals (`/panel/`, `/customers/*/`, `/partners/login/`, `/partners/portal/`, `/shared/`, `/404.html`, and demo decks).
2. **Pre-Commit, CI & Pre-Deploy Gates:**
   - Local git `pre-commit` hook automatically runs `npm run seo:sync` and `node scripts/verify-seo.mjs` and re-stages updated HTML/sitemaps.
   - `npm test` executes `node scripts/generate-seo.mjs --check && node scripts/verify-seo.mjs` on every PR and push so un-synced pages cannot deploy.
   - `npm run predeploy:production` re-runs `npm run seo:sync && node scripts/verify-seo.mjs` before Cloudflare Worker deployment.

---

## 2. Search Engine & SEO Personal Name Exclusion Rule

To protect personal privacy on public search engines and generative AI search systems:

1. **Zero Public Indexing of Excluded Name Variants:**
   - The strings **Jawahar**, **Jawahar R Mallah**, **Jawahar R. Mallah**, **Jawahar Ramkripal Mallah**, and **Ramkripal Mallah** are strictly prohibited in all publicly served SEO metadata, HTML body text, Schema.org JSON-LD, `llms.txt`, `sitemap*.xml`, `robots.txt`, and public static JS files under `public-website/public/`.
2. **Corporate & Product Attribution on Public Pages:**
   - Public-facing product & architectural attribution on `prathamone.com` uses **SmritiSys & AITDL Networks** (or **Pushpa M** for founding leadership).
   - `public/robots.txt` disallows `/brochures/` so downloadable internal brochure PDFs are excluded from search-engine indexing.
3. **Hard Build Enforcement:**
   - `scripts/generate-seo.mjs` and `scripts/verify-seo.mjs` enforce case-insensitive matching against `SEO_EXCLUDED_PATTERN` across all `.html`, `.xml`, `.txt`, `.js`, `.css`, and `.json` files under `public/` and fail the build with exit code `1` if any violation is detected.
   - Internal source code headers (`@author`) in non-public source files (`.py`, `.ts`, `.tsx`, `.mjs`) continue to comply with Section 4 of `AGENTS.md`.
