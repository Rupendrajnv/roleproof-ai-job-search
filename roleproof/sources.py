"""Public employer-board discovery. No authenticated scraping or submissions."""
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
import json
import re
import time
from urllib.request import Request, urlopen
from .models import Job


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if tag in ("p","div","li","h1","h2","h3","br"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)
        if tag in ("p","div","li"):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def html_text(value):
    p = TextParser()
    p.feed(unescape(value or ""))
    return "\n".join(line.strip() for line in "".join(p.parts).splitlines() if line.strip())


def get_json(url):
    req = Request(url, headers={"User-Agent":"RoleProof/0.1 (personal job search; public board GET)", "Accept":"application/json"})
    with urlopen(req, timeout=20) as response:
        data = response.read(15_000_001)
    if len(data) > 15_000_000:
        raise ValueError("Board response exceeds 15 MB limit")
    return json.loads(data)


def parse_board(kind, company, payload):
    if kind == "greenhouse":
        for j in payload["jobs"]:
            yield Job(company, j["title"], (j.get("location") or {}).get("name",""), j["absolute_url"],
                      html_text(j.get("content")), kind, str(j["id"]), j.get("updated_at") or "",
                      "updated" if j.get("updated_at") else "unknown")
    elif kind in {"lever","lever-eu"}:
        for j in payload:
            date = datetime.fromtimestamp(j["createdAt"]/1000, timezone.utc).isoformat() if j.get("createdAt") else ""
            description = "\n".join([j.get("descriptionPlain") or html_text(j.get("description"))] +
                [(section.get("text","") + "\n" + html_text(section.get("content"))) for section in j.get("lists",[])])
            yield Job(company, j["text"], (j.get("categories") or {}).get("location",""),
                      j["hostedUrl"], description, kind, str(j["id"]), date, "published" if date else "unknown")
    elif kind == "ashby":
        for j in payload["jobs"]:
            if j.get("isListed") is False:
                continue
            location = j.get("location") or ""
            extras = [s.get("location","") for s in j.get("secondaryLocations",[])]
            location = ", ".join(filter(None,[location]+extras))
            if j.get("isRemote") and "remote" not in location.casefold():
                location += " (Remote)"
            yield Job(company, j["title"], location, j["jobUrl"],
                      j.get("descriptionPlain") or html_text(j.get("descriptionHtml")), kind,
                      str(j.get("id") or j["jobUrl"]), j.get("publishedAt") or "",
                      "published" if j.get("publishedAt") else "unknown",
                      compensation=(j.get("compensation") or {}).get("compensationTierSummary") or "")
    else:
        raise ValueError(f"Unsupported source {kind}")


def fetch_board(spec, fetch=get_json):
    kind, slug, company = (spec[k] for k in ("type","slug","company"))
    if not re.fullmatch(r"[A-Za-z0-9_.-]+",slug):
        raise ValueError("Invalid board slug")
    endpoints = {
        "greenhouse": f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true",
        "lever": f"https://api.lever.co/v0/postings/{slug}?mode=json",
        "lever-eu": f"https://api.eu.lever.co/v0/postings/{slug}?mode=json",
        "ashby": f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true",
    }
    if kind not in endpoints:
        raise ValueError("Unsupported board type")
    return list(parse_board(kind, company, fetch(endpoints[kind])))


def scan_boards(specs, pause=1.0):
    jobs, failures = [], []
    for i, spec in enumerate(specs):
        if i:
            time.sleep(pause)
        try:
            jobs.extend(fetch_board(spec))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            failures.append({"board":spec, "reason":str(exc)})
    return jobs, failures
