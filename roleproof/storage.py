"""Local SQLite storage, approval history, and funnel analytics."""
import json
import sqlite3
from pathlib import Path
from .models import now

STATUSES = ("discovered", "approved", "submitted", "interview", "rejected", "offer", "withdrawn")
TRANSITIONS = {
    "discovered":{"withdrawn"},
    "approved":{"submitted","withdrawn"},
    "submitted":{"interview","rejected","offer","withdrawn"},
    "interview":{"rejected","offer","withdrawn"},
    "rejected":set(), "offer":{"withdrawn"}, "withdrawn":set(),
}


class Store:
    def __init__(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        with self.db:
            self.db.executescript("""
              CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, packet TEXT NOT NULL, approval_hash TEXT,
                status TEXT NOT NULL DEFAULT 'discovered', updated TEXT NOT NULL
              );
              CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL,
                event TEXT NOT NULL, detail TEXT NOT NULL, at TEXT NOT NULL
              );
            """)

    def close(self):
        self.db.close()

    def event(self, job_id, event, detail):
        self.db.execute("INSERT INTO events(job_id,event,detail,at) VALUES (?,?,?,?)",
                        (job_id,event,detail,now()))

    def save(self, packet):
        job_id = packet["job_id"]
        raw=json.dumps(packet,ensure_ascii=False)
        with self.db:
            old=self.db.execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
            if old:
                previous=json.loads(old["packet"])
                changed = previous["approval_hash"] != packet["approval_hash"]
                # Preserve real-world outcomes after submission. Invalidate stale approvals.
                status = "discovered" if changed and old["status"]=="approved" else old["status"]
                approval = None if changed else old["approval_hash"]
                self.db.execute("UPDATE jobs SET packet=?,approval_hash=?,status=?,updated=? WHERE id=?",
                                (raw,approval,status,now(),job_id))
                if changed:
                    self.event(job_id,"updated","Application packet changed; any prior approval is stale")
            else:
                self.db.execute("INSERT INTO jobs (id,packet,updated) VALUES (?,?,?)",(job_id,raw,now()))
                self.event(job_id,"discovered","New posting")

    def get(self, job_id):
        row=self.db.execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
        if row is None:
            raise ValueError("Unknown job ID: "+job_id)
        return dict(row)

    def list(self):
        rows=self.db.execute("SELECT * FROM jobs").fetchall()
        return sorted([dict(r) for r in rows],
                      key=lambda r:(json.loads(r["packet"])["readiness"]=="blocked",-json.loads(r["packet"])["fit"]["score"]))

    def approve(self, job_id, expected_hash, acknowledge=False):
        with self.db:
            # Serialize concurrent approval/update writers for a consistent check.
            self.db.execute("BEGIN IMMEDIATE")
            row=self.get(job_id)
            p=json.loads(row["packet"])
            if row["status"] not in {"discovered","approved"}:
                raise ValueError("Only an unsubmitted application can be approved")
            if expected_hash != p["approval_hash"]:
                raise ValueError("Packet hash changed or doesn't match the reviewed packet")
            if p["readiness"]=="blocked" or not p["quality"]["passed"]:
                raise ValueError("Blocked or failed-quality applications cannot be approved")
            if p["readiness"]=="review" and not acknowledge:
                raise ValueError("Unresolved gaps or eligibility: review them and pass --acknowledge-review if appropriate")
            self.db.execute("UPDATE jobs SET status='approved',approval_hash=?,updated=? WHERE id=?",
                            (expected_hash,now(),job_id))
            self.event(job_id,"approved",expected_hash + (" (review acknowledged)" if acknowledge else ""))

    def track(self, job_id, status):
        if status not in STATUSES:
            raise ValueError("Unknown status")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.get(job_id)
            if status not in TRANSITIONS[row["status"]]:
                raise ValueError(f"Transition {row['status']} → {status} not allowed")
            if status=="submitted" and row["approval_hash"]!=json.loads(row["packet"])["approval_hash"]:
                raise ValueError("Review and approve the current packet first")
            self.db.execute("UPDATE jobs SET status=?,updated=? WHERE id=?",(status,now(),job_id))
            self.event(job_id,status,"Manually recorded by user; no external submission performed")

    def stats(self):
        stages={s:0 for s in STATUSES}
        for row in self.list():
            stages[row["status"]]+=1
        # Count ever-reached stages rather than only the latest status.
        counts=dict(self.db.execute("SELECT event,COUNT(DISTINCT job_id) FROM events GROUP BY event"))
        submitted=counts.get("submitted",0)
        progressed=self.db.execute("SELECT COUNT(DISTINCT job_id) FROM events WHERE event IN ('interview','offer')").fetchone()[0]
        return {"current_statuses":stages,"ever_submitted":submitted,
                "ever_interview_or_offer":progressed,
                "progression_rate":round(progressed/submitted*100,1) if submitted else None}
