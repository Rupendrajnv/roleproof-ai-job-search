# Architecture

```mermaid
flowchart TD
  Sources[Public company boards / local imports] --> Scout[Normalize and deduplicate]
  Candidate[Confirmed evidence bank] --> Fit[Fit agent]
  Scout --> Fit
  Scout --> Auth[Work authorization agent]
  Fit --> Portfolio[Portfolio agent]
  Fit --> Draft[Draft agent]
  Candidate --> Draft
  Local[Optional local model: evidence IDs only] --> Draft
  Draft --> Review[Independent claim and integrity reviewer]
  Auth --> Gate[Decision gate]
  Review --> Gate
  Portfolio --> Gate
  Fit --> Gate
  Gate --> Research[Research and interview checklist]
  Gate --> Packet[Versioned application packet]
  Packet --> Human[Human review & explicit approval]
  Human --> Manual[Manual employer submission]
  Manual --> Ledger[Outcome event log]
  Ledger --> Stats[Observed funnel analytics]
```

## Responsibilities

| Module | Input | Output |
|---|---|---|
| sources | User-selected boards or fixture JSON | Normalized Job |
| FitAgent | Job + Profile | Components, matched evidence IDs, gaps, blockers and uncertainty |
| WorkAuthAgent | Description | Source wording, status and separate relocation mentions |
| PortfolioAgent | Matches + confirmed portfolio | Relevant proof links |
| DraftAgent | Fit + confirmed evidence, optional ID selector | Candidate evidence notes and cover note |
| ReviewAgent | Packet, original job, original profile | Exact claim, version and rendering checks |
| StrategyAgent | Fit, sponsorship and portfolio | Research checklist and interview preparation prompts |
| Store | Evaluated packets, human approvals and events | Local SQLite state and observed outcome metrics |

The optional model is deliberately constrained to ID selection and has no browser, email, filesystem or submission tools. The review gate does not depend on a model judging its own writing.

## Limitations and safety

- The fit score weights title (25), preferred location (15) and known requirements coverage (60). Dictionary-derived requirements are explicitly flagged as incomplete. It's not an ATS score.
- The sponsorship regex rules are English-only heuristics, not legal advice. A false positive or missed wording is still possible. Treat every visa signal as requiring employer verification.
- Dates on some boards indicate updates, not publication. Missing data must remain unknown. This release does not detect ghost jobs.
- Canonical URL deduplication only; equivalent roles with different URLs may appear separately.
- No authentication backend, multi-user server, automated outreach or auto-apply. The CLI and reports are private local tools.
- Approvals require the exact hash of the current stored application package. Edit the profile and rescan before relying on an existing approval; the CLI cannot detect edits to files that haven't been rescanned.
- No complete ATS-ready résumé PDF/DOCX yet; notes and cover-note output are an MVP.
- Live endpoint calls and a real local LLM require testing in the user's environment. Fixtures cover adapter response parsing and local selection.
