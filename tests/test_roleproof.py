import json
import tempfile
import unittest
from unittest.mock import patch
from roleproof.selector import select_evidence
from datetime import datetime, timezone
from pathlib import Path
from dataclasses import replace

from roleproof.models import Profile, Job, canonical_url
from roleproof.agents import evaluate, ReviewAgent, WorkAuthAgent
from roleproof.sources import parse_board, fetch_board, html_text
from roleproof.storage import Store
from roleproof.report import html_report

ROOT=Path(__file__).resolve().parents[1]


class RoleProofTests(unittest.TestCase):
    def setUp(self):
        self.profile=Profile.from_dict(json.loads((ROOT/"examples/profile.json").read_text()))
        self.jobs=[Job(**x) for x in json.loads((ROOT/"examples/jobs.json").read_text())]
        self.ready=replace(self.jobs[0],published_at=datetime.now(timezone.utc).isoformat(),date_kind="published")
        self.tmp=tempfile.TemporaryDirectory()
        self.store=Store(Path(self.tmp.name)/"test.sqlite")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_exact_match_and_portfolio_proof(self):
        p=evaluate(self.ready,self.profile)
        self.assertEqual(p["fit"]["score"],100)
        self.assertEqual(p["readiness"],"ready_for_review")
        self.assertTrue(p["quality"]["passed"])
        self.assertEqual([x["id"] for x in p["portfolio"]],["E003"])
        self.assertEqual(p["work_authorization"]["status"],"explicit_yes")

    def test_no_sponsor_is_hard_block_even_with_high_fit(self):
        p=evaluate(self.jobs[1],self.profile)
        self.assertEqual(p["readiness"],"blocked")
        self.assertEqual(p["work_authorization"]["status"],"explicit_no")
        self.assertIn("Cinema 4D",p["fit"]["gaps"])
        self.assertNotIn("E004",[x["evidence_id"] for x in p["draft"]["claims"]])

    def test_unknown_and_conflicting_sponsorship_are_review_flags(self):
        p=evaluate(self.jobs[2],self.profile)
        self.assertEqual(p["work_authorization"]["status"],"unknown")
        self.assertTrue(p["work_authorization"]["relocation_mentions"])
        self.assertEqual(p["readiness"],"review")
        self.assertEqual(WorkAuthAgent().evaluate(self.jobs[3])["status"],"conflicting")

    def test_negated_positive_not_misclassified(self):
        j=replace(self.ready,description="We cannot provide visa sponsorship.")
        self.assertEqual(WorkAuthAgent().evaluate(j)["status"],"explicit_no")

    def test_role_specific_no_sponsor_is_not_positive(self):
        j=replace(self.ready,description="We offer visa sponsorship, but not for this role.")
        self.assertEqual(WorkAuthAgent().evaluate(j)["status"],"explicit_no")

    def test_model_selection_accepts_only_confirmed_matching_ids(self):
        import io
        from roleproof.agents import FitAgent
        fit=FitAgent().evaluate(self.ready,self.profile)
        def response(value):
            return io.BytesIO(json.dumps({"choices":[{"message":{"content":json.dumps(value)}}]}).encode())
        with patch("roleproof.selector.build_opener") as opener:
            opener.return_value.open.return_value=response(["E001","E003"])
            self.assertEqual(select_evidence(self.ready,self.profile,fit,"local-test"),["E001","E003"])
            opener.return_value.open.return_value=response(["E004"])
            with self.assertRaises(ValueError):
                select_evidence(self.ready,self.profile,fit,"local-test")
            with self.assertRaises(ValueError):
                select_evidence(self.ready,self.profile,fit,"local-test","https://example.net/v1/chat/completions")

    def test_conditional_sponsor_not_upgraded_to_yes(self):
        j=replace(self.ready,description="We may provide visa sponsorship on a case-by-case basis.")
        self.assertEqual(WorkAuthAgent().evaluate(j)["status"],"conditional")
        self.assertEqual(evaluate(j,self.profile)["readiness"],"review")

    def test_research_never_claims_a_contact_was_found(self):
        p=evaluate(self.ready,self.profile)
        self.assertIn("not verified contact discoveries",p["strategy"]["note"])
        self.assertTrue(p["strategy"]["interview_prompts"])

    def test_ghost_job_not_claimed_from_missing_date(self):
        p=evaluate(replace(self.jobs[0],published_at="",date_kind="unknown"),self.profile)
        self.assertEqual(p["readiness"],"review")
        self.assertIn("Original posting date unknown",p["fit"]["review"])

    def test_dictionary_limited_has_uncertainty(self):
        p=evaluate(replace(self.ready,requirements=[]),self.profile)
        self.assertEqual(p["fit"]["requirements_origin"],"dictionary")
        self.assertEqual(p["readiness"],"review")

    def test_fabricated_claim_rejected(self):
        p=evaluate(self.ready,self.profile)
        p["draft"]["claims"][0]["statement"]="Invented metric: 500% revenue growth."
        check=ReviewAgent().evaluate(p["draft"],self.ready,self.profile,p["fit"])
        self.assertFalse(check["passed"])

    def test_unknown_evidence_selection_is_not_rendered(self):
        p=evaluate(self.ready,self.profile,["imaginary_id"])
        self.assertEqual(p["draft"]["claims"],[])
        self.assertFalse(p["quality"]["passed"])

    def test_approval_before_tracking_and_stale_hash(self):
        p=evaluate(self.ready,self.profile)
        self.store.save(p)
        with self.assertRaises(ValueError):
            self.store.track(self.ready.id,"submitted")
        with self.assertRaises(ValueError):
            self.store.approve(self.ready.id,"stale")
        self.store.approve(self.ready.id,p["approval_hash"])
        updated=evaluate(replace(self.ready,description=self.ready.description+" Updated."),self.profile)
        self.store.save(updated)
        self.assertEqual(self.store.get(self.ready.id)["status"],"discovered")
        with self.assertRaises(ValueError):
            self.store.approve(self.ready.id,p["approval_hash"])

    def test_explicit_no_cannot_be_approved(self):
        p=evaluate(self.jobs[1],self.profile)
        self.store.save(p)
        with self.assertRaises(ValueError):
            self.store.approve(p["job_id"],p["approval_hash"],acknowledge=True)

    def test_review_requires_acknowledgement(self):
        p=evaluate(self.jobs[2],self.profile)
        self.store.save(p)
        with self.assertRaises(ValueError):
            self.store.approve(p["job_id"],p["approval_hash"])
        self.store.approve(p["job_id"],p["approval_hash"],acknowledge=True)

    def test_funnel_preserves_earlier_stages(self):
        p=evaluate(self.ready,self.profile)
        self.store.save(p)
        self.store.approve(p["job_id"],p["approval_hash"])
        self.store.track(p["job_id"],"submitted")
        self.store.track(p["job_id"],"interview")
        self.store.track(p["job_id"],"rejected")
        stats=self.store.stats()
        self.assertEqual(stats["ever_submitted"],1)
        self.assertEqual(stats["ever_interview_or_offer"],1)
        self.assertEqual(stats["current_statuses"]["rejected"],1)

    def test_canonical_duplicates_preserve_real_query_id(self):
        a="https://example.com/jobs?utm_source=email&id=12"
        b="https://example.com/jobs?id=12"
        self.assertEqual(canonical_url(a),canonical_url(b))
        self.assertNotEqual(canonical_url(b),canonical_url("https://example.com/jobs?id=99"))

    def test_public_source_parsers(self):
        gh={"jobs":[{"id":1,"title":"Animator","location":{"name":"Berlin"},"absolute_url":"https://example.org/jobs/1","updated_at":"2026-12-20T10:00:00Z","content":"&lt;p&gt;After Effects&lt;/p&gt;"}]}
        jobs=list(parse_board("greenhouse","Example",gh))
        self.assertEqual(jobs[0].description,"After Effects")
        self.assertEqual(jobs[0].date_kind,"updated")
        lever=[{"id":"abc","text":"Designer","hostedUrl":"https://example.org/jobs/2","descriptionPlain":"Role","categories":{"location":"London"},"lists":[{"text":"Requirements","content":"<li>Motion Graphics</li>"}]}]
        self.assertIn("Motion Graphics",list(parse_board("lever","Example",lever))[0].description)
        ashby={"jobs":[{"title":"Editor","jobUrl":"https://example.org/jobs/3","location":"Singapore","isListed":True,"descriptionPlain":"Role"},{"title":"Hidden","jobUrl":"https://example.org/jobs/4","isListed":False}]}
        self.assertEqual(len(list(parse_board("ashby","Example",ashby))),1)
        with self.assertRaises(ValueError):
            fetch_board({"type":"greenhouse","slug":"../danger","company":"X"},fetch=lambda url:gh)

    def test_html_escaping_and_no_javascript_links(self):
        p=evaluate(replace(self.ready,title="<script>alert(1)</script>"),self.profile)
        self.store.save(p)
        html=html_report(self.store.list(),self.store.stats())
        self.assertNotIn("<script>alert(1)</script>",html)
        self.assertIn("&lt;script&gt;",html)

    def test_html_removes_executable_text(self):
        self.assertEqual(html_text("<p>Hello</p><script>bad()</script>"),"Hello")


if __name__=="__main__":
    unittest.main()
