import os, tempfile, importlib
DB=os.path.join(tempfile.gettempdir(),"apea_test_suite.db")
if os.path.exists(DB): os.remove(DB)
os.environ["DATABASE_PATH"]=DB
from agent import core
from agent.core import *
init_db()

def setup_function():
    with conn() as c:
        for table in ["requests","messages","events","knowledge","approvals","tickets","feedback"]:
            c.execute(f"DELETE FROM {table}")
    init_db()

def test_ambiguous_bug_gathers_context():
    r=create_request("The collection dashboard is showing incorrect numbers.")
    assert r["category"]=="bug"
    assert r["status"]=="needs_information"
    assert len(json.loads(r["questions"]))>=2
    updated=answer_question(r["id"],"Expected ₹10,00,000 but actual is ₹8,50,000. Started yesterday.")
    assert "₹10,00,000" in " ".join(json.loads(updated["context"])["confirmed_facts"])

def test_feature_context_updates_prd_with_confirmed_facts():
    r=create_request("I want to add an Excel export feature to the collection dashboard.")
    answer_question(r["id"],"Managers spend 2 hours preparing monthly reports. Include agent name, customer name, total collection, pending amount and collection date. Success target is under 5 minutes.")
    prd=generate_prd(r["id"])
    for token in ["Managers","2 hours","Agent Name","Customer Name","Total Collection","Pending Amount","Collection Date","under 5 minutes"]:
        assert token.lower() in prd.lower(), token

def test_7pm_restriction_is_not_duplicate():
    create_request("The WhatsApp messages are not being delivered to customers.")
    r=create_request("The system is not allowing agents to call customers after 7 PM. Please fix this.")
    assert r["category"]=="configuration"
    assert r["category"]!="duplicate"

def test_duplicate_similarity_is_only_candidate():
    create_request("The collection dashboard is showing incorrect numbers.")
    r=create_request("The collection dashboard is showing incorrect numbers for a different branch.")
    assert r["category"]=="bug"
    assert json.loads(r["context"])["duplicate_candidates"]

def test_explicit_duplicate_is_classified_duplicate():
    r=create_request("This is already reported in ticket ENG-1234; same issue.")
    assert r["category"]=="duplicate"

def test_ticket_requires_approval_and_is_idempotent():
    r=create_request("Add an Excel export feature to monthly collection reports.")
    generate_prd(r["id"])
    try:create_ticket(r["id"]);assert False,"ticket should require PRD approval"
    except ValueError:pass
    aid=request_approval(r["id"],"prd_approval",{"prd":get_request(r["id"])["prd"]})
    assert review_approval(aid,True,"reviewer")=="approved"
    t1=create_ticket(r["id"]);t2=create_ticket(r["id"])
    assert t1==t2
    assert len(list_tickets(r["id"]))==1

def test_conflicts_preserve_both_positions():
    r=create_request("Add a dashboard refresh setting.")
    record_conflict(r["id"],"Sales","Refresh every 5 minutes","Operations","Refresh every 30 minutes","VP")
    ctx=json.loads(get_request(r["id"])["context"])
    assert len(ctx["conflicts"])==1
    assert ctx["conflicts"][0]["statement_a"]=="Refresh every 5 minutes"
    assert ctx["conflicts"][0]["statement_b"]=="Refresh every 30 minutes"
    assert get_request(r["id"])["status"]=="needs_decision"

def test_failed_resolution_escalates_after_limit():
    r=create_request("The dashboard crashes with an error.")
    result=record_failed_test(r["id"],"AssertionError: totals mismatch",2,2)
    assert result["status"]=="escalated"
    assert get_request(r["id"])["status"]=="escalated"

def test_investigation_does_not_claim_confirmed_root_cause():
    r=create_request("The dashboard shows incorrect totals.")
    result=investigate_bug(r["id"],"HTTP 200; expected 100; actual 85")
    assert result["root_cause_confirmed"] is False
    assert "No production change" in result["report"]

def test_knowledge_and_feedback_persist():
    r=create_request("Dashboard issue")
    add_knowledge("resolved_bug","Dashboard aggregation","A stale cache caused mismatch","dashboard cache")
    assert knowledge_search("dashboard aggregation cache")
    add_feedback(r["id"],4,"Useful","Check cache freshness")
    assert knowledge_search("Check cache freshness")

def test_ticket_status_validation():
    r=create_request("The dashboard is broken.")
    # Bug ticket can be created without PRD.
    tid=create_ticket(r["id"])
    update_ticket(tid,"in_progress","engineer")
    assert list_tickets(r["id"])[0]["status"]=="in_progress"
    try:update_ticket(tid,"made_up");assert False
    except ValueError:pass

def test_api_health_and_role_guard():
    from fastapi.testclient import TestClient
    from agent.api import app
    client=TestClient(app)
    assert client.get("/health").status_code==200
    assert client.post("/requests",json={"description":"Add an Excel export feature"}).status_code==200
    assert client.post("/requests",headers={"X-Role":"guest"},json={"description":"Add an Excel export feature"}).status_code==403
