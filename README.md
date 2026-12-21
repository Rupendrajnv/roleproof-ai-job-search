# RoleProof — Open-Source AI Job Search & Application Assistant

**A job search that shows its work.**

[![Tests](https://github.com/Rupendrajnv/roleproof-ai-job-search/actions/workflows/tests.yml/badge.svg)](https://github.com/Rupendrajnv/roleproof-ai-job-search/actions/workflows/tests.yml) [![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)

[Quick start](#try-the-demo-in-under-a-minute) · [Example dashboard](docs/demo.html) · [Architecture](docs/architecture.md) · [Competitive research](docs/competitive-review.md) · [Contributing](CONTRIBUTING.md)

Search employer job boards, evaluate visa sponsorship and relocation wording, match your skills and portfolio to roles, prepare evidence-backed application drafts, and track your job hunt. RoleProof is built for a private, explainable workflow with an optional local AI model.

RoleProof is a local-first job search and application review workspace for people who need to know *why* a role is worth pursuing. Instead of treating a keyword score as an interview prediction, it connects each matched requirement to a confirmed claim or project, separates sponsorship from relocation benefits, and stops unverified application packages before approval.

Version 0.1 is a working Python MVP, not an autonomous bulk application bot. The evidence-based design is particularly useful for international applicants and portfolio-led careers, but the profile schema supports any profession.

## Try the demo in under a minute

Want a quick look before installing? [Download the example dashboard](https://github.com/Rupendrajnv/roleproof-ai-job-search/raw/refs/heads/main/docs/demo.html) and open it locally in your browser. It contains fictional job listings only.

Python 3.10+ is all you need. Clone and run from the repository root:

```bash
git clone https://github.com/Rupendrajnv/roleproof-ai-job-search.git
cd roleproof-ai-job-search
python -m roleproof scan --profile examples/profile.json --jobs examples/jobs.json
python -m roleproof list
python -m roleproof report --out reports/dashboard.html
```

Open `reports/dashboard.html` in your browser. The included candidate, employers, links and job listings are fictional; this proves the workflow without an API key or live network access. The demo dates are fixed, so older demo postings may show a freshness review flag.

## Why this project exists

| Ordinary automation | RoleProof's approach |
|---|---|
| Rank listings by a single keyword score | Show the individual title, location and skill contributions, matched evidence IDs and unresolved gaps |
| Treat visa as a yes/no keyword | Distinguish explicit support, explicit refusal, conditional wording, conflicting wording, unknown and relocation separately |
| Ask a model to write a résumé from scratch | Select confirmed evidence IDs, then render verbatim claims deterministically |
| Present an impressive ATS percentage | Report a transparent coverage heuristic, never pretend to know an employer's ATS or interview probability |
| Apply first and clean up later | Validate the packet, inspect the exact draft, approve its fingerprint, submit yourself, and record the result |
| Pick generic portfolio links | Recommend confirmed portfolio items tied to matched requirements |

This is a design direction, not a claim to outperform every existing tool. See [competitive research](docs/competitive-review.md) and [architecture](docs/architecture.md).

## What works today

- Import jobs from JSON or poll configured public Greenhouse, Lever (US/EU), and Ashby employer boards.
- Canonical URL deduplication, source provenance, observed time, and original-vs-updated posting dates.
- Evidence-first matching and review flags with clearly labelled limitations.
- Conservative work-authorization analysis, with exact wording and source URL.
- Portfolio evidence recommendations, tailored application **notes** and cover-note drafts.
- Research checklist and evidence-specific interview questions rather than invented recruiter discoveries.
- Independent draft-claim validation and version-bound approval, with audit events.
- Manual application tracking and local progression statistics.
- Searchable, filterable standalone HTML dashboard.
- Optional local OpenAI-compatible model that only proposes relevant evidence IDs. The system remains functional without AI.

## Use your own profile

Copy the example files into an ignored local directory, then edit them:

```bash
mkdir -p private
cp examples/profile.json private/candidate.json
cp examples/boards.json private/boards.json
```

Windows users can use Explorer or PowerShell to copy the files.

Enter your target titles, locations, sponsorship need and confirmed evidence. Each entry carries a stable ID, the exact factual statement you want to be allowed to reuse, skills you can substantiate, and an optional portfolio link.

```json
{
  "id": "E101",
  "statement": "Designed the storyboard and animated a 45-second product film in After Effects.",
  "skills": ["After Effects", "Storyboarding", "Motion Graphics"],
  "kind": "portfolio",
  "url": "https://example.com/my-confirmed-project",
  "confirmed": true
}
```

**Only set confirmed to true after checking the statement yourself.** RoleProof verifies consistency, not the real-world truth of what you enter. Unconfirmed entries are never rendered as candidate claims. The skill dictionary can also include target skills you do not yet have, so the system can surface gaps. A posting with explicit structured requirements is more reliable than dictionary inference.

Configure known employer board slugs, using the employer's own published careers URL to confirm the ATS and slug. The example board slugs are placeholders.

```bash
python -m roleproof scan --profile private/candidate.json --boards private/boards.json
python -m roleproof report
```

The public adapters use read-only requests at a modest cadence. They are implemented and fixture-tested; live connectivity is subject to your environment and providers. No LinkedIn login scraping, CAPTCHA bypass or automated submissions are included.

## Review, approve and track

```bash
python -m roleproof list
python -m roleproof show JOB_ID
python -m roleproof export JOB_ID --out private/application-notes.txt
```

Read the entire packet including its source evidence and review hash. A score of 100 still can be blocked or need review.

```bash
python -m roleproof approve JOB_ID --hash EXACT_REVIEW_HASH
```

A review decision with unresolved questions also requires `--acknowledge-review`, used only after personal review. Blocked packets and failed quality checks cannot be approved. Updating job contents or profile evidence and rescanning invalidates an unsubmitted stale approval.

Approval never sends anything to employers. Submit a reviewed application independently on the original employer page. Then record the outcome:

```bash
python -m roleproof track JOB_ID submitted
python -m roleproof track JOB_ID interview
python -m roleproof stats
```

## Optional local model

Use a local OpenAI-compatible chat completions server if desired:

```bash
python -m roleproof scan --profile private/candidate.json --jobs examples/jobs.json \
  --model YOUR_LOCAL_MODEL --endpoint http://127.0.0.1:11434/v1/chat/completions
```

This is opt-in. The local model receives the job text and matching confirmed evidence, and may only select existing evidence IDs. Malformed output falls back to deterministic selection. The application rejects non-loopback model endpoints and redirects. Your chosen local model service has its own privacy properties; verify its configuration. A real model server was not available in the development environment; the HTTP-response path is fixture-tested.

## Roadmap

- Better multilingual requirement extraction with section-level evidence and essential/optional distinction.
- Jurisdiction-specific work authorization evidence from official, dated sources; candidate-specific authorization per country.
- Verified company research and public team-contact discovery, never guessed emails; outreach drafts for human approval.
- Full ATS-readable PDF and DOCX résumé generation backed by candidate evidence.
- First-seen, last-seen and closure checks across completed scans, including stale/reposted indicators without accusing employers of ghost jobs.
- Cross-board deduplication, additional permitted company-board adapters, scheduled runs, and notification opt-in.
- Outcome-based recommendations with sample-size warnings, role/market cohorts, and no exaggerated prediction claims.
- Browser form prefill with approval and clear field-level uncertainty; no bulk auto-submit.
- A benchmark suite to measure false sponsorship positives, unsupported candidate claims, adapter coverage and time saved.

## Privacy

Everything is stored locally. The default pipeline works without a model or remote AI. Public boards receive ordinary GET requests, not the candidate profile. The generated dashboard, SQLite database, candidate config and private application packages contain personal data and should not be committed or shared publicly.

Read [PRIVACY.md](PRIVACY.md) before connecting a model or importing real candidate data.

## Development

```bash
python -m unittest discover -s tests -v
```

No runtime Python packages are required. See [CONTRIBUTING.md](CONTRIBUTING.md) for ways to help.

Released under the MIT license. Employer job text stays subject to the employer's own rights; don't redistribute private data or copy job board content in bulk.
