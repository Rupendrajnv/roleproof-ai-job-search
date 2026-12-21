"""Self-contained private HTML report. All external text is escaped."""
import json
from html import escape
from urllib.parse import urlsplit


def e(value):
    return escape(str(value),quote=True)


def link(url, label):
    p=urlsplit(url)
    if p.scheme not in {"http","https"} or not p.netloc:
        return e(label)
    return f'<a href="{e(url)}" rel="noopener noreferrer" target="_blank">{e(label)}</a>'


def chips(values, cls=""):
    return "".join(f'<span class="chip {e(cls)}">{e(v)}</span>' for v in values) or '<span class="muted">None identified</span>'


def html_report(rows, stats):
    cards=[]
    for row in rows:
        p=json.loads(row["packet"])
        j=p["job"]; f=p["fit"]; a=p["work_authorization"]
        r=p["readiness"]
        reasons=f["blockers"]+f["review"]
        evidence="".join(f'<li><strong>{e(m["requirement"])}</strong> <code>{e(", ".join(m["evidence_ids"]))}</code></li>' for m in f["matches"]) or "<li>No evidence matches identified.</li>"
        proof="".join(f'<li>{e(c["statement"])} <code>{e(c["evidence_id"])}</code> {link(c["url"],"Evidence link") if c["url"] else ""}</li>' for c in p["draft"]["claims"]) or "<li>No confirmed claims.</li>"
        portfolio="".join(f'<li>{link(x["url"],x["statement"])} <span class="muted">{e(", ".join(x["matched_skills"]))}</span></li>' for x in p["portfolio"]) or "<li>No confirmed matching portfolio projects.</li>"
        strategy=p.get("strategy", {})
        checklist="".join(f'<li>{e(x)}</li>' for x in strategy.get("research_checklist",[]))
        prompts="".join(f'<li><code>{e(x["evidence_id"])}</code> {e(x["prompt"])}</li>' for x in strategy.get("interview_prompts",[]))
        cards.append(f'''<article class="job" data-status="{e(r)}" data-stage="{e(row["status"])}" data-search="{e((j["title"]+" "+j["company"]+" "+j["location"]).casefold())}">
        <div class="job-top"><div><p class="company">{e(j["company"])} · {e(j["location"])}</p><h2>{e(j["title"])}</h2></div>
        <div class="score"><b>{f["score"]}</b><small>/100 coverage</small></div></div>
        <div class="tags"><span class="chip {e(r)}">{e(r.replace("_"," "))}</span><span class="chip">{e(row["status"])}</span><span class="chip">Visa: {e(a["status"].replace("_"," "))}</span><span class="chip">{e(j["source"])}</span></div>
        <div class="meter"><i style="width:{f["score"]}%"></i></div>
        <p class="muted">Posting date: {e(j["published_at"][:10] or "Unknown")} ({e(j["date_kind"])}) · Observed {e(j["fetched_at"][:10])}</p>
        <div class="actions">{link(j["url"],"Open original posting ↗")}<span class="muted">ID <code>{e(row["id"])}</code></span></div>
        <details><summary>Evidence and decision notes</summary>
        <h3>Work authorization wording</h3><ul>{''.join(f'<li>{e(x)}</li>' for x in a["evidence"]) or '<li>No recognized explicit wording. Ask the employer.</li>'}</ul>
        <h3>Relocation mentions</h3><ul>{''.join(f'<li>{e(x)}</li>' for x in a["relocation_mentions"]) or '<li>No recognized relocation wording.</li>'}</ul>
        <p class="muted">{e(a["note"])}</p><h3>Review and blockers</h3><ul>{''.join(f'<li>{e(x)}</li>' for x in reasons) or '<li>No automated blockers or review flags.</li>'}</ul>
        <h3>Requirement coverage ({e(f["requirements_origin"])})</h3><ul>{evidence}</ul><h3>Unproven requirements</h3>{chips(f["gaps"],"warn")}
        <h3>Relevant portfolio</h3><ul>{portfolio}</ul>
        <h3>Draft candidate claims</h3><ul>{proof}</ul>
        <h3>Cover note draft</h3><pre>{e(p["draft"]["cover_draft"])}</pre>
        <h3>Research checklist</h3><ul>{checklist}</ul><h3>Interview evidence prompts</h3><ul>{prompts}</ul>
        <h3>Quality gate: {"PASS" if p["quality"]["passed"] else "STOP"}</h3><ul>{''.join(f'<li>{e(x)}</li>' for x in p["quality"]["issues"]) or '<li>Confirmed evidence and exact rendering verified.</li>'}</ul>
        <p class="muted">Review hash</p><code class="hash">{e(p["approval_hash"])}</code>
        </details></article>''')
    total=len(rows); ready=sum(json.loads(r["packet"])["readiness"]=="ready_for_review" for r in rows)
    blocked=sum(json.loads(r["packet"])["readiness"]=="blocked" for r in rows)
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>RoleProof — Job search workspace</title>
    <style>
    :root{{--bg:#f3f4f7;--card:#fff;--ink:#18232e;--muted:#64748b;--line:#e1e6ea;--green:#237a59;--orange:#a7671e;--red:#a93645}}*{{box-sizing:border-box}}
    body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,sans-serif}}main{{max-width:1120px;margin:auto;padding:34px 24px 60px}}
    header{{display:flex;gap:20px;align-items:center;justify-content:space-between;margin-bottom:32px}}.brand{{display:flex;align-items:center;gap:12px;font-size:21px;font-weight:750;letter-spacing:-.7px}}.mark{{width:36px;height:36px;background:#193b36;border-radius:10px;color:white;display:grid;place-items:center;font-weight:900}}h1{{font-size:36px;letter-spacing:-1.5px;line-height:1.15;margin:6px 0 10px}}p{{margin:5px 0 12px}}.muted,small{{color:var(--muted)}}.metrics{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:24px 0}}.metric{{background:var(--card);border:1px solid var(--line);border-radius:13px;padding:17px 20px}}.metric b{{display:block;font-size:29px;letter-spacing:-1px}}.filters{{display:flex;gap:10px;align-items:center;margin:22px 0 14px;flex-wrap:wrap}}input,select{{font:inherit;border:1px solid var(--line);border-radius:8px;padding:10px 12px;background:white;color:var(--ink)}}input{{flex:1;min-width:180px}}.jobs{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;align-items:start}}.job{{padding:20px;border-radius:14px;background:var(--card);border:1px solid var(--line)}}.job-top{{display:flex;justify-content:space-between;gap:12px}}.company{{color:var(--muted);font-size:13px;margin:0 0 4px}}h2{{margin:0 0 8px;font-size:20px;letter-spacing:-.55px;line-height:1.27}}.score{{text-align:right;white-space:nowrap}}.score b{{font-size:30px;line-height:1;color:var(--green)}}.score small{{display:block;font-size:11px}}.chip{{display:inline-block;border-radius:6px;background:#edf0f3;padding:3px 8px;margin:3px 5px 3px 0;font-size:12px;line-height:1.4}}.chip.ready_for_review{{background:#e2f4e9;color:#17633e}}.chip.review,.chip.warn{{background:#fff1d9;color:#835516}}.chip.blocked{{background:#fbe5e8;color:var(--red)}}.meter{{height:5px;border-radius:9px;background:#e9eeed;overflow:hidden;margin:10px 0}}.meter i{{display:block;background:#34846c;height:100%}}.actions{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}}a{{color:var(--green);font-weight:600;text-decoration:none}}a:hover{{text-decoration:underline}}details{{border-top:1px solid var(--line);margin-top:14px;padding-top:11px}}summary{{cursor:pointer;font-weight:600}}h3{{font-size:14px;margin:17px 0 5px}}ul{{padding-left:20px;margin:6px 0}}li{{margin:5px 0}}pre{{white-space:pre-wrap;font:inherit;background:#f6f7f9;border-radius:8px;padding:12px;overflow-wrap:anywhere}}code{{font-size:11px;overflow-wrap:anywhere}}.hash{{display:block;background:#f6f7f9;padding:8px;border-radius:5px}}footer{{margin-top:30px;color:var(--muted);font-size:13px}}@media(max-width:760px){{.jobs{{grid-template-columns:1fr}}.metrics{{grid-template-columns:repeat(2,1fr)}}header{{align-items:start}}h1{{font-size:29px}}}}
    </style></head><body><main><header><div class="brand"><span class="mark">R</span>RoleProof</div><span class="muted">Local workspace · v0.1</span></header>
    <h1>Your shortlist, backed by evidence.</h1><p class="muted">Review fit, eligibility, portfolio proof and application drafts. Scores are heuristics, not ATS results.</p>
    <section class="metrics"><div class="metric"><span class="muted">Tracked</span><b>{total}</b></div><div class="metric"><span class="muted">Ready for review</span><b>{ready}</b></div><div class="metric"><span class="muted">Blocked</span><b>{blocked}</b></div><div class="metric"><span class="muted">Ever submitted</span><b>{stats["ever_submitted"]}</b></div></section>
    <div class="filters"><input id="search" placeholder="Search role, company or location" aria-label="Search job cards"><select id="decision" aria-label="Filter decision"><option value="">All decisions</option><option value="ready_for_review">Ready for review</option><option value="review">Needs review</option><option value="blocked">Blocked</option></select><select id="stage" aria-label="Filter application stage"><option value="">All application stages</option>{''.join(f'<option value="{e(s)}">{e(s.title())}</option>' for s in stats["current_statuses"])}</select><span id="count" class="muted">{total} shown</span></div>
    <section class="jobs">{''.join(cards)}</section><footer>Private report generated from your local RoleProof database. Approval and outcome updates are recorded in the CLI. No automated submission.</footer>
    </main><script>const filters=['search','decision','stage'].map(x=>document.getElementById(x));function apply(){{let n=0;document.querySelectorAll('.job').forEach(j=>{{const show=j.dataset.search.includes(filters[0].value.toLowerCase())&&(!filters[1].value||j.dataset.status===filters[1].value)&&(!filters[2].value||j.dataset.stage===filters[2].value);j.hidden=!show;if(show)n++}});document.getElementById('count').textContent=n+' shown'}}filters.forEach(f=>f.addEventListener('input',apply));</script></body></html>'''
