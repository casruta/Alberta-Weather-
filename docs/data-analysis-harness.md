# Government-data analysis harness

A reusable workflow for data-heavy projects using official Government of Canada and Government of Alberta sources. Apply it to briefings, reports, tables, charts, and exploratory analysis. This guide is independent of the repository's topic, folder layout, and plotting library.

## 1. Define the question and verify the evidence

- Identify the decision or question, audience, and requested output. Ask only for missing details that would materially change the result.
- Use official federal or Alberta government datasets and publications only. Record publisher, URL, exact table, series, or page, release or retrieval date, reference period, geography, units, denominator, and status (actual, estimate, preliminary, revised, forecast, or allocation as applicable).
- Keep the original observations or an authorized reproducible retrieval method. Record filters, transformations, assumptions, and formulae. Match periods, populations and definitions before comparison. Keep gaps distinct from zeros, and do not guess. Report contradictions or missing evidence; do not publish an unverified claim.

## 2. Agree on how to present the findings

Before creating or materially redesigning a table, chart, or other presentation:

1. Identify the data structure and the comparison it supports: a time trend, group comparison, distribution, relationship, or exact-value lookup. Account for gaps, changing coverage, sample size, and uncertainty where relevant.
2. Offer two or three viable formats, including a table or plain-language summary when either would work better than a chart. Explain briefly what each option helps the intended audience see and what it obscures. For example, use lines for comparable time series, bars for categories, and tables for exact values or source review.
3. Recommend one, explain why, and ask the user to choose before producing the presentation. If the user already specified the audience and format, proceed without asking again unless the data cannot support that choice. Scoped evidence review may continue while the choice is pending.

Use this short approval brief:

- **Audience and question:**
- **Comparison the data supports and material caveat:**
- **Options and tradeoffs:**
- **Recommendation and decision needed:**

## 3. Build the approved output and make it reproducible

- Save the exact analysis or plotted rows and link them with the methodology. Show units, denominator, time period, price basis or index baseline when relevant, and source notes.
- Reuse the repository's plotting or reporting tools and shared style. For charts, use readable labels and accessible contrast; pair colour with line style, shapes, or direct labels. Do not connect incompatible series or silently mix actuals and forecasts. Include alt text and an accessible data table or CSV.
- For charts published in a GitHub README or a dark-themed site, use a shared dark canvas and matching plot area; avoid white backgrounds. Use one sans-serif font, consistent title/label sizes, ample margins, discreet gridlines and a limited palette. Keep ordinary text at 4.5:1 contrast or higher and essential marks at 3:1 or higher against adjacent backgrounds. Distinguish series with patterns, shapes, or labels as well as colour. Inspect the actual static exports at normal and narrow display widths before publishing; use the repository's theme tokens rather than inheriting renderer defaults.
- Keep the analytical data separate from styling. Use the repository's documented build and existing tests. Where applicable, verify that coverage, labels, source fields, and values agree across outputs, then inspect the rendered result at its intended reading size.

## 4. Review and hand off

- Fix only authorized, evidence-backed issues. Rerun the failing check after each fix, with at most two corrective attempts. Stop if evidence is missing or conflicting, or the fix would require an unapproved change to inputs or methodology or a weaker test.
- Report what changed, what passed, and what remains unverified. Have a human reviewer confirm changed source values or methods against the original publication. Passing tests are not proof that the correct source or methodology was selected.

## Adopt this guide in another repository

Copy the guide into the repository and link to it from its root `AGENTS.md`. Keep these details local instead of changing the guide: the source snapshot and evidence paths, approved scopes and definitions, build and test commands, preferred rendering tools, output locations, and review requirements. Reuse the destination repository's existing checks before adding new ones.
