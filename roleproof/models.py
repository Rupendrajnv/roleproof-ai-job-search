from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalize(s):
    return re.sub(r"\s+", " ", s.casefold()).strip()


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def canonical_url(url):
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ValueError("Posting URL must be HTTP(S)")
    tracking = {"source", "ref", "referrer", "gh_src", "lever-source", "fbclid", "gclid"}
    query = sorted((k,v) for k,v in parse_qsl(parts.query, keep_blank_values=True)
                   if k.casefold() not in tracking and not k.casefold().startswith("utm_"))
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), parts.path.rstrip("/") or "/", urlencode(query), ""))


@dataclass
class Evidence:
    id: str
    statement: str
    skills: list[str]
    kind: str = "experience"
    url: str = ""
    confirmed: bool = False


@dataclass
class Profile:
    name: str
    target_titles: list[str]
    target_locations: list[str]
    needs_sponsorship: bool
    evidence: list[Evidence]
    skill_dictionary: list[str] = field(default_factory=list)
    excluded_locations: list[str] = field(default_factory=list)
    allow_remote: bool = True
    max_age_days: int = 45

    @classmethod
    def from_dict(cls, raw):
        data = dict(raw)
        data["evidence"] = [Evidence(**e) for e in data["evidence"]]
        p = cls(**data)
        ids = [e.id for e in p.evidence]
        if len(ids) != len(set(ids)) or any(not i.strip() for i in ids):
            raise ValueError("Evidence IDs must be nonempty and unique")
        if not p.target_titles or not p.target_locations:
            raise ValueError("At least one target title and location are required")
        if not isinstance(p.needs_sponsorship, bool) or not isinstance(p.allow_remote, bool):
            raise ValueError("Sponsorship and remote preferences must be booleans")
        if any(not e.statement.strip() or not isinstance(e.confirmed, bool) for e in p.evidence):
            raise ValueError("Evidence requires a statement and a boolean confirmation")
        return p


@dataclass
class Job:
    company: str
    title: str
    location: str
    url: str
    description: str
    source: str = "manual"
    source_id: str = ""
    published_at: str = ""
    date_kind: str = "unknown"
    fetched_at: str = field(default_factory=now)
    requirements: list[str] = field(default_factory=list)
    compensation: str = ""

    @property
    def id(self):
        return digest(canonical_url(self.url))[:16]

    @property
    def content_hash(self):
        return digest({"company":self.company,"title":self.title,"location":self.location,
                       "url":canonical_url(self.url),"description":self.description,
                       "requirements":self.requirements,"compensation":self.compensation,
                       "published_at":self.published_at,"date_kind":self.date_kind})

    def to_dict(self):
        return asdict(self)
