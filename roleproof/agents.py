"""Independent workflow stages. Scores are transparent heuristics, not ATS predictions."""
from __future__ import annotations
from dataclasses import asdict
from datetime import datetime, timezone
import re
from .models import Job, Profile, digest, normalize


def contains(term, text):
    return bool(re.search(r"(?<!\w)" + r"\s+".join(re.escape(w) for w in term.casefold().split()) + r"(?!\w)", text.casefold())) if term.strip() else False


def segments(text):
    return [s.strip(" \t•-") for s in re.split(r"\n+|(?<=[.!?])\s+(?=[A-Z])", text) if s.strip()]


NEGATIVE = [
    r"\b(?:cannot|can not|will not|do not|does not|unable to|not able to)\s+(?:provide\s+|offer\s+|support\s+)?(?:visa |work visa |employment )?sponsor",
    r"\b(?:no|without)\s+(?:visa |employment |work visa )?sponsorship\b",
    r"\b(?:sponsorship|visa sponsorship)\s+(?:is\s+)?(?:not available|unavailable|not offered|not provided|not supported)\b",
    r"\bmust (?:already )?(?:be authorized|have (?:the )?right) to work\b.*\bwithout\b",
]
POSITIVE = [
    r"\b(?:we (?:can|will|do) (?:provide |offer |support )?|we offer |we provide |we support )(?:visa |work visa |employment )?sponsor",
    r"\b(?:visa |work visa |employment )?sponsorship (?:is )?(?:available|provided|offered|supported)\b",
]
CONDITIONAL = [
    r"\b(?:may|might|could) (?:provide |offer |support |consider )?(?:visa |work visa |employment )?sponsor",
    r"\b(?:visa |work visa |employment )?sponsorship (?:may be|might be|could be|is) (?:available|possible|considered|conditional|subject to)\b",
    r"\bsponsorship (?:is )?not guaranteed\b",
]
RELOCATION = [r"\brelocation (?:assistance|support|package)\b", r"\b(?:assist|help|support) with relocation\b"]


class WorkAuthAgent:
    def evaluate(self, job):
        lines = segments(job.description)
        neg = [s for s in lines if any(re.search(p,s,re.I) for p in NEGATIVE)]
        pos = [s for s in lines if any(re.search(p,s,re.I) for p in POSITIVE)]
        reloc = [s for s in lines if any(re.search(p,s,re.I) for p in RELOCATION)]
        neg += [s for s in lines if contains("sponsorship",s) and re.search(r"\bnot (?:available )?for this (?:role|position|job)\b",s,re.I)]
        conditional = [s for s in lines if any(re.search(p,s,re.I) for p in CONDITIONAL)]
        conditional += [s for s in pos if re.search(r"\b(?:if|subject to|case-by-case|depending on|eligible|limited to|only)\b",s,re.I)]
        # Negation and conditions must never be silently upgraded to positive.
        pos = [s for s in pos if s not in neg and s not in conditional]
        state = "conflicting" if neg and (pos or conditional) else "explicit_no" if neg else "conditional" if conditional else "explicit_yes" if pos else "unknown"
        return {"status":state,"evidence":list(dict.fromkeys(neg+pos+conditional)), "relocation_mentions":reloc,
                "source_url":job.url,"observed_at":job.fetched_at,
                "note":"Posting wording only; not legal eligibility or a guarantee. Relocation is not sponsorship."}


class FitAgent:
    def evaluate(self, job: Job, profile: Profile):
        confirmed = [e for e in profile.evidence if e.confirmed]
        profile_terms = list(dict.fromkeys(s.casefold() for e in profile.evidence for s in e.skills if s.strip()))
        terms = list(dict.fromkeys([s.casefold() for s in profile.skill_dictionary if s.strip()]+profile_terms))
        requirements = job.requirements or [t for t in terms if contains(t, job.description)]
        requirements = list(dict.fromkeys(requirements))
        matches, gaps = [], []
        for req in requirements:
            hits = [e.id for e in confirmed if any(normalize(req)==normalize(s) for s in e.skills)]
            if hits:
                matches.append({"requirement":req,"evidence_ids":hits})
            else:
                gaps.append(req)
        title_match = any(contains(t,job.title) or normalize(t)==normalize(job.title) for t in profile.target_titles)
        location_match = any(contains(loc,job.location) for loc in profile.target_locations)
        remote = contains("remote",job.location)
        excluded = any(contains(loc,job.location) for loc in profile.excluded_locations)
        blockers, review = [], []
        if excluded and not location_match:
            blockers.append("Location explicitly outside allowed locations")
        elif excluded:
            review.append("Both target and excluded locations mentioned; verify role location")
        if remote and not profile.allow_remote:
            review.append("Remote location is not a stated preference")
        if not title_match:
            review.append("Title differs from stated targets")
        if not location_match:
            if remote and profile.allow_remote:
                review.append("Remote location eligibility not established")
            elif not job.location.strip():
                review.append("Location not provided")
            else:
                review.append("Location outside target list")
        if not requirements:
            review.append("Insufficient identified requirements; fit is uncertain")
        if not job.requirements:
            review.append("Requirements inferred from a limited skill dictionary; review full posting")
        if job.published_at and job.date_kind=="published":
            try:
                posted = datetime.fromisoformat(job.published_at.replace("Z","+00:00"))
                if posted.tzinfo is None:
                    posted = posted.replace(tzinfo=timezone.utc)
                days=(datetime.now(timezone.utc)-posted).days
                if days > profile.max_age_days:
                    review.append(f"Posting date exceeds {profile.max_age_days} days")
                elif days < 0:
                    review.append("Posting date is in the future; verify source")
            except ValueError:
                review.append("Posting date could not be parsed")
        else:
            review.append("Original posting date unknown")
        contributions = {"title":25 if title_match else 0,
                         "location":15 if location_match else 5 if remote and profile.allow_remote else 0,
                         "skills":round(60*len(matches)/len(requirements)) if requirements else 0}
        return {"score":sum(contributions.values()),"components":contributions,
                "matches":matches,"gaps":gaps,"requirements_origin":"explicit" if job.requirements else "dictionary",
                "blockers":blockers,"review":review,"title_match":title_match,"location_match":location_match,
                "label":"Evidence coverage heuristic (0–100); not an employer ATS score or interview probability."}


class PortfolioAgent:
    def evaluate(self, fit, profile):
        matched = {i for m in fit["matches"] for i in m["evidence_ids"]}
        return [{"id":e.id,"statement":e.statement,"url":e.url,"matched_skills":[m["requirement"] for m in fit["matches"] if e.id in m["evidence_ids"]]}
                for e in profile.evidence if e.confirmed and e.id in matched and e.kind=="portfolio"]


class DraftAgent:
    def create(self, job, profile, fit, selected_ids=None):
        # A selector, even an LLM, can select only from matched confirmed evidence;
        # rendering is deterministic. No generated factual claims.
        match_ids = {i for m in fit["matches"] for i in m["evidence_ids"]}
        requested = set(selected_ids) if selected_ids is not None else match_ids
        claims = [{"evidence_id":e.id,"statement":e.statement,"url":e.url}
                  for e in profile.evidence if e.confirmed and e.id in match_ids & requested]
        cover = "Dear hiring team,\n\n"
        cover += f"I am interested in the {job.title} role at {job.company}.\n\n"
        if claims:
            cover += "Relevant work from my background:\n" + "\n".join("- "+c["statement"] for c in claims) + "\n\n"
        cover += f"Thank you for considering my application.\n\n{profile.name}"
        return {"headline":f"Application notes — {job.title}", "candidate":profile.name,
                "claims":claims,"cover_draft":cover,"missing_requirements":fit["gaps"],
                "job_id":job.id,"job_hash":job.content_hash,
                "profile_hash":digest(asdict(profile))}


class ReviewAgent:
    def evaluate(self, draft, job, profile, fit):
        matched = {i for m in fit["matches"] for i in m["evidence_ids"]}
        valid = {e.id:e for e in profile.evidence if e.confirmed}
        issues = []
        seen = set()
        for claim in draft["claims"]:
            i = claim["evidence_id"]
            if i not in valid or i not in matched:
                issues.append(f"Unconfirmed or unmatched claim: {i}")
            elif claim["statement"] != valid[i].statement or claim["url"] != valid[i].url:
                issues.append(f"Claim differs from source evidence: {i}")
            if i in seen:
                issues.append(f"Duplicate claim: {i}")
            seen.add(i)
        if not draft["claims"]:
            issues.append("No confirmed relevant evidence selected")
        if draft["job_hash"] != job.content_hash or draft["profile_hash"] != digest(asdict(profile)):
            issues.append("Job or profile changed; regenerate draft")
        expected = DraftAgent().create(job,profile,fit,seen)
        if draft != expected:
            issues.append("Draft content differs from verified deterministic rendering")
        return {"passed":not issues,"issues":issues,
                "checks":["confirmed evidence IDs","verbatim claims","source links","job/profile version","draft integrity"],
                "note":"Automated checks supplement human review; they do not authenticate evidence."}


class StrategyAgent:
    """Generate a specific research and interview checklist; no guessed contacts."""
    def evaluate(self, job, profile, fit, authorization, portfolios):
        checks = ["Confirm the original posting is still accepting applications.",
                  "Read the company careers and team pages before writing outreach.",
                  "Find the publicly listed hiring manager, team lead, or recruiter; verify the role and organization before contacting them.",
                  "Ask for a referral only after confirming the role is relevant."]
        if profile.needs_sponsorship and authorization["status"]!="explicit_yes":
            checks.insert(1,"Ask whether this exact role supports the work authorization you require; don't infer it from relocation benefits.")
        if fit["gaps"]:
            checks.append("Check whether the listed gaps are mandatory: "+", ".join(fit["gaps"])+".")
        stories = [{"evidence_id":p["id"],"prompt":"Explain the brief, your contribution, decisions, trade-offs, and actual outcome.",
                    "portfolio_url":p["url"]} for p in portfolios]
        for m in fit["matches"]:
            if not any(m["evidence_ids"][0]==s["evidence_id"] for s in stories):
                stories.append({"evidence_id":m["evidence_ids"][0],
                                "prompt":"Prepare a concrete example demonstrating "+m["requirement"]+".",
                                "portfolio_url":""})
        return {"research_checklist":checks,"interview_prompts":stories[:8],
                "note":"These are suggested research actions, not verified contact discoveries or employer facts."}


def evaluate(job, profile, selected_ids=None):
    auth = WorkAuthAgent().evaluate(job)
    fit = FitAgent().evaluate(job,profile)
    if profile.needs_sponsorship:
        if auth["status"]=="explicit_no":
            fit["blockers"].append("Posting explicitly rules out sponsorship")
        elif auth["status"]!="explicit_yes":
            fit["review"].append("Work authorization unresolved: verify with employer")
    portfolios = PortfolioAgent().evaluate(fit,profile)
    draft = DraftAgent().create(job,profile,fit,selected_ids)
    review = ReviewAgent().evaluate(draft,job,profile,fit)
    readiness = "blocked" if fit["blockers"] else "review" if fit["review"] or fit["gaps"] or not review["passed"] else "ready_for_review"
    strategy=StrategyAgent().evaluate(job,profile,fit,auth,portfolios)
    packet={"job":job.to_dict(),"job_id":job.id,"fit":fit,"work_authorization":auth,
            "portfolio":portfolios,"draft":draft,"quality":review,"strategy":strategy,"readiness":readiness}
    # Fetch timestamps are not part of approval identity, but the job's contents,
    # candidate evidence, draft and evaluation decisions are.
    packet["approval_hash"]=digest({"job_id":job.id,"fit":fit,"authorization_status":auth["status"],
                                   "authorization_evidence":auth["evidence"],"draft":draft,"quality":review,
                                   "readiness":readiness})
    return packet
