# Competitive research — December 21, 2026

## Scope

The [GitHub job-search topic](https://github.com/topics/job-search) displayed 8,774 public repositories when reviewed. Its first page (sorted by stars) surfaced 20 projects in job discovery, application automation, curated job lists, resume generation, and tracking. This is a focused review of the most relevant projects, not a full code audit or exhaustive review of all 8,774 repositories. Feature descriptions are based on public READMEs and topic summaries; they may change.

## What the strongest projects already do

| Project | Publicly described strength | Product lesson |
|---|---|---|
| [career-ops](https://github.com/career-ops-hq/career-ops) | Broad company map, fit evaluation, legitimacy/repost signals, work-auth blocker, ATS PDFs, research, contact drafts, interview prep, funnel analysis | The closest benchmark. Broad feature count is not enough; focus on auditable candidate claims and domain-specific evidence. |
| [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) | Structured Claude Code search, employer evaluation, CV and cover letter drafting/review, interview preparation | Review stages and portfolio-quality outputs matter. Aim for model-optional functionality and clear provenance. |
| [AIHawk](https://github.com/feder-cr/Jobs_Applier_AI_Agent) | Automated discovery, fit matching, browser application automation | Speed is useful, but an approval-bound workflow reduces unwanted applications. |
| [Dossier](https://github.com/AienTech/dossier) | Self-hosted profile, confirmed profile facts, job sources, tailored PDFs, cover letters, chat refinement and tracking | Truthful drafting is not unique. An explicit claim-to-evidence map and version-bound approvals create a narrower differentiator. |
| [JobOps](https://github.com/DaKheera47/job-ops) | Self-hosted extraction, application pipeline, visa-sponsor providers and reply tracking | Sponsorship awareness and email tracking are established. Preserve the exact posting wording and allow uncertainty. |
| [JobSpy](https://github.com/speedyapply/JobSpy) | Normalized multi-board scraping library | Discovery breadth is a mature specialized area; use public official boards first, grow adapters over time. |
| [FormFilla](https://github.com/AhmadHassan-BTed/FormFilla) | Local deterministic application form matching | Form prefill can be a separate optional layer, rather than the core product. |
| [Tech Jobs with Relocation](https://github.com/AndrewStetsenko/tech-jobs-with-relocation) | Curated international job-search resources | Cross-border search is valuable, but applying a relocation label alone is insufficient. |
| [FreeHire](https://github.com/strelov1/freehire) | Direct company careers search and APIs | Direct employer sources matter more than redundant repost listings. |
| [JobSync](https://github.com/Gsync/jobsync) | Self-hosted search, AI resume review, job matching, tasks, contacts and analytics | Tracking and local-first data are expected capabilities, not differentiators by themselves. |
| [autopilot-jobhunt](https://github.com/tarunlnmiit/autopilot-jobhunt) | Scheduled scanning of employer boards, LLM scoring, alerts and tailored drafts | Recurring scouting is useful; build reliable notifications after validating the ranking. |
| [JobHunter (Hermes)](https://github.com/alabenkhlifa/JobHunter) | Approval-gated application flow, evidence bank, recruiter and salary research, feedback learning | Evidence banks and approval are already competitive features. Differentiate on explicit claim integrity and how the workflow handles country, evidence, gaps and portfolio. |
| [OrbitApply](https://github.com/Orbitumaiopensource/Orbitapply) | Local multi-agent coordination, company research, resume/cover creation and tracking | Agent count alone is not a compelling product benefit. |
| [JobSmith](https://github.com/0miee/jobsmith) | Agent-agnostic resume toolkit, networking, interviews and outcome review | Career workflows should form a feedback loop rather than end at the application. |
| [Job Search Agent](https://github.com/DarwinJavier/job_search_agent) | Multi-agent filtering, tailored documents, keyword checks, tracking | Verifiable checks and clear responsibility for each stage are useful engineering patterns. |

Additional first-page projects included China-specific job search automation (get_jobs, boss-agent-cli), internship and new-grad lists, Auto_job_applier_linkedIn, JobFunnel's aggregation workflow, remote company lists, and a curated list of job boards. Those categories are informative but less direct benchmarks for this product.

## Recommended positioning

**Evidence-first applications for cross-border and portfolio-led careers.**

The combination we want to evaluate is:

1. Every proposed candidate claim carries a confirmed evidence ID.
2. Exact source wording drives explicit, conditional, negative, conflicting or unknown sponsorship findings. Relocation is a different concept.
3. Portfolio items are tied to stated job requirements, not merely appended as generic links.
4. A transparent rule engine is available without a paid AI model.
5. A reviewable package is version-bound; changes require renewed approval.
6. The outcome log separates actual progress from speculative scores.

None of these is asserted to be globally unique, superior to all other products, or guaranteed to improve hiring outcomes. The engineering objective is measurable: fewer unsupported claims, fewer incorrect sponsorship positives, more transparent review, and less wasted candidate time.

## How to establish superiority over time

Run identical fictional or consented test profiles and job descriptions through relevant competitors where their licenses and setup permit. Measure exact-claim fidelity, sponsorship classification precision/recall, requirement capture, poster freshness, deduplication, setup effort, and end-to-end review time. Use an anonymized longitudinal outcome study before claiming increased interview rates. Compare quality and costs, not star counts alone.

## Public adapter references

- [Greenhouse Job Board API](https://developers.greenhouse.io/job-board.html)
- [Lever Postings API](https://github.com/lever/postings-api)
- [Ashby Job Postings API](https://developers.ashbyhq.com/docs/public-job-posting-api)
