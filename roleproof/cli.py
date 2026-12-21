from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from .agents import evaluate, FitAgent
from .models import Job, Profile
from .sources import scan_boards
from .storage import Store
from .report import html_report
from .selector import select_evidence


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(value,encoding="utf-8")


def pretty(obj):
    print(json.dumps(obj,indent=2,ensure_ascii=False))


def main(argv=None):
    ap=argparse.ArgumentParser(prog="roleproof",description="Evidence-first, local job search")
    ap.add_argument("--db",default="data/roleproof.sqlite",help="Local SQLite file")
    sub=ap.add_subparsers(dest="command",required=True)
    run=sub.add_parser("scan",help="Import, evaluate and store jobs from a local file or public employer boards")
    run.add_argument("--profile",required=True)
    source=run.add_mutually_exclusive_group(required=True)
    source.add_argument("--jobs",help="JSON file of job postings")
    source.add_argument("--boards",help="JSON file of employer board configurations")
    run.add_argument("--model",help="Optional local OpenAI-compatible model for evidence selection; sends relevant data locally")
    run.add_argument("--endpoint",default="http://127.0.0.1:11434/v1/chat/completions")
    sub.add_parser("list",help="List tracked jobs and decision scores")
    show=sub.add_parser("show",help="Read the full evidence packet")
    show.add_argument("job_id")
    pack=sub.add_parser("export",help="Export evidence-backed application notes and cover draft")
    pack.add_argument("job_id"); pack.add_argument("--out",required=True)
    approve=sub.add_parser("approve",help="Approve a reviewed application packet (no external submission)")
    approve.add_argument("job_id"); approve.add_argument("--hash",required=True)
    approve.add_argument("--acknowledge-review",action="store_true")
    track=sub.add_parser("track",help="Manually record an application outcome")
    track.add_argument("job_id")
    track.add_argument("status",choices=["submitted","interview","rejected","offer","withdrawn"])
    rep=sub.add_parser("report",help="Generate a private, standalone HTML dashboard")
    rep.add_argument("--out",default="reports/dashboard.html")
    sub.add_parser("stats",help="Show local funnel outcomes")
    args=ap.parse_args(argv)
    store=None
    try:
        store=Store(args.db)
        if args.command=="scan":
            profile=Profile.from_dict(read(args.profile))
            if args.jobs:
                jobs=[Job(**j) for j in read(args.jobs)]
                failures=[]
            else:
                jobs,failures=scan_boards(read(args.boards))
            processed=set()
            for job in jobs:
                if job.id in processed:
                    continue
                processed.add(job.id)
                selected=None
                if args.model:
                    try:
                        selected=select_evidence(job,profile,FitAgent().evaluate(job,profile),args.model,args.endpoint)
                    except (OSError,ValueError,KeyError,TypeError) as exc:
                        print(f"Local model unavailable/invalid, using deterministic selection for {job.id}: {exc}",file=sys.stderr)
                packet=evaluate(job,profile,selected)
                store.save(packet)
                print(f'{job.id}  {packet["fit"]["score"]:3}  {packet["readiness"]:16}  {job.company} — {job.title}')
            for f in failures:
                print("Board failed: "+json.dumps(f),file=sys.stderr)
            print(f"Processed {len(processed)} unique canonical URLs; {len(failures)} board errors.")
            return 1 if failures else 0
        if args.command=="list":
            for row in store.list():
                p=json.loads(row["packet"]); j=p["job"]
                print(f'{row["id"]}  {p["fit"]["score"]:3}  {p["readiness"]:16}  {row["status"]:12}  {j["company"]} — {j["title"]}')
        elif args.command=="show":
            pretty(json.loads(store.get(args.job_id)["packet"]))
        elif args.command=="export":
            p=json.loads(store.get(args.job_id)["packet"])
            lines=[p["draft"]["headline"],"="*40,"Candidate: "+p["draft"]["candidate"],
                   "Original posting: "+p["job"]["url"],"Decision: "+p["readiness"],"", "CONFIRMED RELEVANT CLAIMS (not a complete resume)"]
            lines += [f'- {c["statement"]} [{c["evidence_id"]}]' + (f' ({c["url"]})' if c["url"] else "") for c in p["draft"]["claims"]]
            lines += ["","UNPROVEN REQUIREMENTS", *["- "+g for g in p["fit"]["gaps"]],
                      "", "REVIEW FLAGS", *["- "+x for x in p["fit"]["blockers"]+p["fit"]["review"]],
                      "","COVER NOTE DRAFT",p["draft"]["cover_draft"],"",
                      "Review packet hash: "+p["approval_hash"]]
            write(args.out,"\n".join(lines)+"\n")
            print("Wrote "+args.out)
        elif args.command=="approve":
            store.approve(args.job_id,args.hash,args.acknowledge_review)
            print("Approved locally. Nothing submitted.")
        elif args.command=="track":
            store.track(args.job_id,args.status)
            print("Recorded outcome locally. Nothing submitted.")
        elif args.command=="report":
            write(args.out,html_report(store.list(),store.stats()))
            print("Wrote "+args.out)
        elif args.command=="stats":
            pretty(store.stats())
        return 0
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(f"RoleProof: {exc}",file=sys.stderr)
        return 1
    finally:
        if store:
            store.close()
