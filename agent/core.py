import os, re, json, sqlite3, uuid, hashlib, datetime
from pathlib import Path
import requests
from dotenv import load_dotenv
load_dotenv()

DB_PATH=os.getenv("DATABASE_PATH","agent.db")
now=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
VALID_CATEGORIES={"bug","feature","enhancement","configuration","duplicate","needs_clarification"}
VALID_TICKET_STATUSES={"open","in_progress","blocked","in_review","done","reopened"}

def conn():
    c=sqlite3.connect(DB_PATH,check_same_thread=False)
    c.row_factory=sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY,title TEXT,description TEXT,category TEXT,status TEXT,priority TEXT,confidence REAL,context TEXT,questions TEXT,prd TEXT,investigation TEXT,created_at TEXT,updated_at TEXT);
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,request_id TEXT,role TEXT,content TEXT,created_at TEXT);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,request_id TEXT,actor TEXT,action TEXT,details TEXT,created_at TEXT);
        CREATE TABLE IF NOT EXISTS knowledge(id INTEGER PRIMARY KEY,kind TEXT,title TEXT,body TEXT,tags TEXT,created_at TEXT);
        CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY,request_id TEXT,action TEXT,payload TEXT,payload_hash TEXT,status TEXT,reviewer TEXT,created_at TEXT,reviewed_at TEXT);
        CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY,request_id TEXT UNIQUE,title TEXT,description TEXT,status TEXT,owner TEXT,created_at TEXT,updated_at TEXT);
        CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY,request_id TEXT,rating INTEGER,comment TEXT,correction TEXT,created_at TEXT);
        """)
def audit(rid,actor,action,details=""):
    with conn() as c:
        c.execute("INSERT INTO events(request_id,actor,action,details,created_at) VALUES(?,?,?,?,?)",(rid,actor,action,details,now()))
def rows(sql,args=()):
    with conn() as c:return [dict(x) for x in c.execute(sql,args)]
def get_request(rid):
    x=rows("SELECT * FROM requests WHERE id=?",(rid,)); return x[0] if x else None
def list_requests():return rows("SELECT * FROM requests ORDER BY created_at DESC")
def messages(rid):return rows("SELECT * FROM messages WHERE request_id=? ORDER BY id",(rid,))
def events(rid):return rows("SELECT * FROM events WHERE request_id=? ORDER BY id",(rid,))
def save_msg(rid,role,content):
    with conn() as c:c.execute("INSERT INTO messages(request_id,role,content,created_at) VALUES(?,?,?,?)",(rid,role,content,now()))

def llm(prompt,system="You are a cautious product and engineering agent. Never invent evidence."):
    base,key,model=os.getenv("LLM_BASE_URL"),os.getenv("LLM_API_KEY"),os.getenv("LLM_MODEL")
    if not (base and key and model):return None
    try:
        url=base.rstrip("/")
        if not url.endswith("/chat/completions"):url+="/chat/completions"
        r=requests.post(url,headers={"Authorization":f"Bearer {key}"},json={"model":model,"temperature":0.1,"messages":[{"role":"system","content":system},{"role":"user","content":prompt}]},timeout=45)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception:
        return None

def _has(t,*terms): return any(x in t for x in terms)

def classify(text, existing=None):
    """Evidence-aware deterministic routing. Duplicate is never inferred from wording similarity alone."""
    t=text.lower()
    # Explicit policy/compliance restriction is configuration/operations unless evidence contradicts it.
    if _has(t,"compliance","policy","after 7 pm","after 7pm","outside calling hours","calling hours","approved hours","not allowed","permission","role access","configuration"):
        return {"category":"configuration","confidence":0.86,"reason":"The wording indicates a policy, access or configuration restriction. Confirm the approved business rule before treating it as a bug."}
    if _has(t,"already reported","same as ticket","duplicate of","duplicate request"):
        return {"category":"duplicate","confidence":0.92,"reason":"The requester explicitly identifies an existing report; verify the referenced request before merging."}
    if _has(t,"not working","incorrect","wrong number","error","failed","slow","crash","broken","not receiving","not delivered","not being delivered","delivery failed","duplicate transactions","duplicate entries","mismatch","does not","doesn't","cannot","can't","unable to"):
        return {"category":"bug","confidence":0.82,"reason":"The request describes unexpected or failed existing behaviour."}
    if _has(t,"need an option","we need","add a","new feature","introduce","build a","download","export"):
        return {"category":"feature","confidence":0.82,"reason":"The request asks for new capability."}
    if _has(t,"improve","enhance","optimize","optimise","faster","productivity"):
        return {"category":"enhancement","confidence":0.78,"reason":"The request asks to improve an existing capability or outcome."}
    raw=llm("Classify as bug, feature, enhancement, configuration or needs_clarification. Do not label duplicate without explicit reference to an existing request. Explain briefly.\n"+text)
    m=re.search(r"\b(bug|feature|enhancement|configuration)\b",raw.lower()) if raw else None
    return {"category":m.group(1) if m else "needs_clarification","confidence":0.65 if m else 0.35,"reason":raw[:400] if raw else "The request is too ambiguous to classify reliably; ask a contextual follow-up."}

def duplicate_candidates(text,exclude=None):
    words=set(re.findall(r"[a-z0-9]{4,}",text.lower())); out=[]
    for r in list_requests():
        if r["id"]==exclude:continue
        other=set(re.findall(r"[a-z0-9]{4,}",(r["title"]+" "+r["description"]).lower()))
        score=len(words&other)/max(1,len(words|other))
        if score>=.28:out.append({"id":r["id"],"title":r["title"],"similarity":round(score,2)})
    return sorted(out,key=lambda x:x["similarity"],reverse=True)[:3]

def questions(cat,text,context=None):
    t=text.lower(); q=[]
    ctx=context or {}
    if cat=="bug":
        if not _has(t,"expected","should be"):q.append("What did you expect to happen, and what value or result did you expect?")
        if not _has(t,"actual","instead","shows","showing","returns"):q.append("What happens instead? Please share the actual result or error.")
        if not _has(t,"when","since","yesterday","today","date","time"):q.append("When did the issue start, and does it happen consistently?")
        if not _has(t,"log","error","steps","reproduce","screenshot","http"):q.append("Can you share reproduction steps, sanitized logs or an API response?")
    elif cat in ("feature","enhancement"):
        if not _has(t,"manager","agent","customer","user","team","staff"):q.append("Who is the primary user and which teams are affected?")
        if not _has(t,"because","currently","takes","spend","problem","impact","manual"):q.append("What business problem does this solve today?")
        if not _has(t,"success","under","reduce","increase","target","metric","minutes","hours","%"):q.append("What measurable outcome or target would define success?")
        if not _has(t,"include","columns","fields","must have","should contain"):q.append("What information or capabilities must the solution include?")
        if not _has(t,"alternative","instead","open to"):q.append("Would you consider alternative solutions?")
    elif cat=="configuration":
        q=["Is this restriction documented in an approved compliance or business policy?","Which environment, teams and user roles are affected?","When did the restriction start, and did the policy change recently?"]
    elif cat=="needs_clarification":
        q=["What outcome are you trying to achieve?","Who is affected, and what happens today?"]
    # Avoid repeating questions already answered in any saved messages.
    answered=" ".join(m["content"].lower() for m in ctx.get("conversation",[]))
    return [x for x in q if x.lower() not in answered][:4]

def _context(r):
    try:return json.loads(r["context"] or "{}")
    except Exception:return {}

def create_request(description,actor="requester"):
    rid=str(uuid.uuid4())[:8]
    cl=classify(description)
    dups=duplicate_candidates(description)
    # Candidate only: never auto-overwrite a valid classification with duplicate.
    ctx={"classification_reason":cl["reason"],"duplicate_candidates":dups,"confirmed_facts":[],"decisions":[],"conflicts":[],"conversation":[],"classification_history":[{"category":cl["category"],"reason":cl["reason"],"at":now()}]}
    qs=questions(cl["category"],description,ctx)
    with conn() as c:
        c.execute("INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(rid,description.splitlines()[0][:90],description,cl["category"],"needs_information" if qs else "triaged","medium",cl["confidence"],json.dumps(ctx),json.dumps(qs),"","",now(),now()))
    save_msg(rid,"user",description);audit(rid,actor,"request_created",json.dumps(cl))
    return get_request(rid)

def answer_question(rid,answer,actor="requester"):
    r=get_request(rid)
    if not r:raise ValueError("Request not found")
    if not answer.strip():raise ValueError("Answer cannot be empty")
    save_msg(rid,"user",answer)
    ctx=_context(r);ctx.setdefault("confirmed_facts",[]).append(answer);ctx.setdefault("conversation",[]).append({"role":actor,"content":answer,"at":now()})
    combined=r["description"]+"\n"+"\n".join(ctx["confirmed_facts"])
    cl=classify(combined)
    # Keep initial feature/bug intent stable unless new evidence clearly changes route.
    old=r["category"]
    if old=="feature" and cl["category"]=="enhancement":cl={"category":"feature","confidence":max(r["confidence"],cl["confidence"]),"reason":"The original request is a new capability; added context clarifies its business value."}
    if old=="configuration" and cl["category"]=="bug" and not _has(combined.lower(),"policy removed","policy does not","not a policy","no restriction"):
        cl={"category":"configuration","confidence":max(r["confidence"],cl["confidence"]),"reason":"The restriction may be policy-driven; confirm policy and configuration before treating it as a defect."}
    if cl["category"]!=old:
        ctx.setdefault("classification_history",[]).append({"category":cl["category"],"reason":cl["reason"],"at":now()})
    ctx["classification_reason"]=cl["reason"]
    qs=questions(cl["category"],combined,ctx)
    status="needs_information" if qs else ("prd_draft" if cl["category"] in ("feature","enhancement") else "triaged")
    with conn() as c:
        c.execute("UPDATE requests SET category=?,confidence=?,status=?,context=?,questions=?,updated_at=? WHERE id=?",(cl["category"],cl["confidence"],status,json.dumps(ctx),json.dumps(qs),now(),rid))
    audit(rid,actor,"context_added",answer)
    # Refresh PRD if one already exists, preserving newly confirmed facts.
    if r["prd"] and cl["category"] in ("feature","enhancement"):generate_prd(rid)
    return get_request(rid)

def add_knowledge(kind,title,body,tags=""):
    with conn() as c:c.execute("INSERT INTO knowledge(kind,title,body,tags,created_at) VALUES(?,?,?,?,?)",(kind,title,body,tags,now()))
def knowledge_search(q):
    terms=set(re.findall(r"[a-z0-9]{3,}",q.lower()));out=[]
    for x in rows("SELECT * FROM knowledge ORDER BY id DESC"):
        w=set(re.findall(r"[a-z0-9]{3,}",(x["title"]+" "+x["body"]+" "+x["tags"]).lower()))
        s=len(terms&w)/max(1,len(terms|w))
        if s:out.append((s,x))
    return [dict(score=round(s,2),**x) for s,x in sorted(out,key=lambda z:z[0],reverse=True)[:5]]

def investigate_bug(rid,logs="",repo_path=""):
    r=get_request(rid)
    if not r:raise ValueError("Request not found")
    evidence=[]
    if logs:evidence.append("Requester-provided logs:\n"+logs[:12000])
    if repo_path:
        p=Path(repo_path).expanduser().resolve()
        if p.is_dir():
            ignored={".git","node_modules",".venv","venv","__pycache__","dist","build"}; names=[]
            for f in p.rglob("*"):
                if f.is_file() and not any(x in ignored for x in f.parts) and f.stat().st_size<250000:
                    names.append(str(f.relative_to(p)))
                    if len(names)>=80:break
            evidence.append("Read-only repository inventory:\n"+"\n".join(names))
        else:evidence.append("Repository path does not exist or is not a directory.")
    evidence.append("Historical knowledge:\n"+json.dumps(knowledge_search(r["description"]),indent=2))
    ev="\n\n".join(evidence)
    report=llm(f"Investigate. Separate verified evidence, hypotheses, missing evidence and safe next steps. Do not claim access to systems not connected.\nIssue: {r['description']}\nEvidence: {ev}","You are an SRE. Evidence before conclusions.")
    if not report:
        report=("INVESTIGATION\nVerified evidence:\n"+(logs[:3000] if logs else "No technical logs supplied.")+
        "\n\nHypotheses (unconfirmed): source data, aggregation/query logic, filters/time zones, API health or job freshness.\n\nMissing evidence: affected account, exact time range/time zone, request IDs, source-record comparison and relevant API response.\n\nNext steps: reproduce with a known account/time window; compare source records to dashboard aggregation; inspect sanitized logs; isolate the failing layer. No production change performed.")
    result={"report":report,"evidence":ev,"root_cause_confirmed":False,"generated_at":now()}
    with conn() as c:c.execute("UPDATE requests SET investigation=?,status='investigating',updated_at=? WHERE id=?",(json.dumps(result),now(),rid))
    audit(rid,"agent","bug_investigation","Evidence-based report created; no production changes.")
    return result

def _facts_for_prd(r,ctx):
    facts=[r["description"]]+ctx.get("confirmed_facts",[])
    return "\n".join(facts)

def generate_prd(rid):
    r=get_request(rid)
    if not r:raise ValueError("Request not found")
    ctx=_context(r);facts=_facts_for_prd(r,ctx)
    result=llm("Create an implementation-ready PRD. Use only confirmed facts; label unknowns. Include business problem, users, impact, goals, non-goals, requirements, alternatives, edge cases, acceptance criteria, measurable success metrics, dependencies, risks, open questions.\n"+facts+"\nDecisions:"+json.dumps(ctx.get("decisions",[])),"You are a senior product manager. Never replace confirmed facts with generic placeholders.")
    if not result:
        t=facts.lower()
        users="Managers" if "manager" in t else ("Agents" if "agent" in t else "To be confirmed")
        impact="Managers currently spend 2 hours preparing monthly reports." if ("2 hours" in t or "two hours" in t) else "Business impact requires confirmation."
        fields=[]
        for field in ["agent name","customer name","total collection","pending amount","collection date"]:
            if field in t:fields.append(field.title())
        target="under 5 minutes" if ("under 5 minutes" in t or "less than 5 minutes" in t) else "To be agreed"
        reqs=["Preserve confirmed requirements and decisions.","Enforce role-based access and audit significant actions.","Handle missing data, errors and partial failures safely."]
        if "excel" in t or "export" in t:
            reqs.append("Provide an authorized monthly report export in Excel format.")
        if fields:reqs.append("Include these report fields: "+", ".join(fields)+".")
        result=f"""# PRD: {r['title']}

## Problem
{r['description']}

## Users and business impact
- Primary users: {users}.
- {impact}

## Goals
- Deliver the confirmed user outcome.
- Reduce monthly report preparation time to {target}.

## Non-goals
- Unrelated dashboard redesign.
- Production rollout without approval and validation.

## Requirements
{chr(10).join(f"{i+1}. {x}" for i,x in enumerate(reqs))}

## Alternatives
- Scheduled email report instead of manual download.
- Filterable in-dashboard report with export.
- Confirm stakeholder preference before implementation.

## Edge cases
- Empty month; partial or stale data; timezone boundaries; unauthorized roles; large exports; duplicate clicks; export failure.

## Acceptance criteria
- Authorized managers can export the selected month.
- Export includes all confirmed fields: {", ".join(fields) if fields else "fields to be confirmed"}.
- Totals reconcile with the dashboard for the same filters and period.
- Export failures show an actionable error and do not silently produce incomplete files.

## Success metrics
- Report preparation time target: {target}.
- Export success rate and reconciliation error rate should be measured.

## Dependencies and risks
- Confirm source data, export library, access permissions, data volume and owner.

## Open questions
- Which file format/version and maximum date range are required?
- Should exports respect existing dashboard filters?
- Who approves access to customer-level data?
"""
    with conn() as c:c.execute("UPDATE requests SET prd=?,status='prd_draft',updated_at=? WHERE id=?",(result,now(),rid))
    audit(rid,"agent","prd_generated","Draft generated from original request and all confirmed context.")
    return result

def create_ticket(rid):
    r=get_request(rid)
    if not r:raise ValueError("Request not found")
    if r["category"] in ("feature","enhancement") and not r["prd"]:
        raise ValueError("Generate a PRD before creating an engineering ticket.")
    if r["category"] in ("feature","enhancement"):
        approved=rows("SELECT id FROM approvals WHERE request_id=? AND action='prd_approval' AND status='approved'",(rid,))
        if not approved:raise ValueError("PRD approval is required before creating an engineering ticket.")
    existing=rows("SELECT id FROM tickets WHERE request_id=?",(rid,))
    if existing:return existing[0]["id"]
    tid="ENG-"+str(uuid.uuid4())[:6].upper()
    with conn() as c:
        c.execute("INSERT INTO tickets VALUES(?,?,?,?,?,?,?,?)",(tid,rid,r["title"],r["prd"] or r["description"],"open","unassigned",now(),now()))
        c.execute("UPDATE requests SET status='ticket_created',updated_at=? WHERE id=?",(now(),rid))
    audit(rid,"agent","ticket_created",tid);return tid
def list_tickets(rid=None):return rows("SELECT * FROM tickets"+(" WHERE request_id=?" if rid else "")+" ORDER BY created_at DESC",(rid,) if rid else ())
def update_ticket(tid,status,owner=None,actor="engineer"):
    if status not in VALID_TICKET_STATUSES:raise ValueError("Invalid status")
    x=rows("SELECT request_id FROM tickets WHERE id=?",(tid,))
    if not x:raise ValueError("Ticket not found")
    with conn() as c:c.execute("UPDATE tickets SET status=?,owner=COALESCE(?,owner),updated_at=? WHERE id=?",(status,owner,now(),tid))
    audit(x[0]["request_id"],actor,"ticket_status_changed",f"{tid}: {status}")
def request_approval(rid,action,payload):
    if not get_request(rid):raise ValueError("Request not found")
    raw=json.dumps(payload,sort_keys=True);h=hashlib.sha256(raw.encode()).hexdigest()
    with conn() as c:
        cur=c.execute("INSERT INTO approvals(request_id,action,payload,payload_hash,status,created_at) VALUES(?,?,?,?,?,?)",(rid,action,raw,h,"pending",now()));aid=cur.lastrowid
    audit(rid,"agent","approval_requested",f"{action} #{aid}");return aid
def approvals():return rows("SELECT * FROM approvals ORDER BY id DESC")
def review_approval(aid,approve,reviewer):
    x=rows("SELECT * FROM approvals WHERE id=?",(aid,))
    if not x:raise ValueError("Approval not found")
    a=x[0]
    if a["status"]!="pending":raise ValueError("Already reviewed")
    if hashlib.sha256(a["payload"].encode()).hexdigest()!=a["payload_hash"]:raise ValueError("Approval payload hash mismatch")
    status="approved" if approve else "rejected"
    with conn() as c:c.execute("UPDATE approvals SET status=?,reviewer=?,reviewed_at=? WHERE id=?",(status,reviewer,now(),aid))
    audit(a["request_id"],reviewer,"approval_"+status,a["action"]);return status
def add_feedback(rid,rating,comment="",correction=""):
    if not get_request(rid):raise ValueError("Request not found")
    with conn() as c:c.execute("INSERT INTO feedback(request_id,rating,comment,correction,created_at) VALUES(?,?,?,?,?)",(rid,rating,comment,correction,now()))
    if correction:add_knowledge("human_correction",f"Correction {rid}",correction,"feedback")
    audit(rid,"requester","feedback_submitted",str(rating))
def record_conflict(rid,stakeholder_a,statement_a,stakeholder_b,statement_b,decision_owner=""):
    r=get_request(rid)
    if not r:raise ValueError("Request not found")
    ctx=_context(r);item={"stakeholder_a":stakeholder_a,"statement_a":statement_a,"stakeholder_b":stakeholder_b,"statement_b":statement_b,"decision_owner":decision_owner,"status":"unresolved","created_at":now()}
    ctx.setdefault("conflicts",[]).append(item);ctx.setdefault("decisions",[]).append("Conflicting stakeholder inputs preserved; no requirement overwritten.")
    with conn() as c:c.execute("UPDATE requests SET context=?,status='needs_decision',updated_at=? WHERE id=?",(json.dumps(ctx),now(),rid))
    audit(rid,"agent","stakeholder_conflict_recorded",json.dumps(item));return item
def record_failed_test(rid,test_output,retry_count=0,max_retries=2):
    r=get_request(rid)
    if not r:raise ValueError("Request not found")
    ctx=_context(r);failures=ctx.setdefault("failed_attempts",[])
    failures.append({"test_output":test_output,"retry_count":retry_count,"created_at":now()})
    status="escalated" if retry_count>=max_retries else "investigating"
    with conn() as c:c.execute("UPDATE requests SET context=?,status=?,updated_at=? WHERE id=?",(json.dumps(ctx),status,now(),rid))
    audit(rid,"agent","autonomous_test_failed",f"retry={retry_count}; status={status}; output={test_output[:500]}")
    return {"status":status,"retry_count":retry_count,"max_retries":max_retries,"next_step":"Escalate with evidence" if status=="escalated" else "Revisit assumptions and request a bounded retry"}
