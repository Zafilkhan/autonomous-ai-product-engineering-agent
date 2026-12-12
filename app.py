import json
import streamlit as st
from agent.core import *

init_db()
st.set_page_config(page_title="Autonomous AI Product & Engineering Agent",layout="wide")
st.title("Autonomous AI Product & Engineering Agent")
st.caption("Natural-language intake → clarification → classification → investigation / PRD → approval → tracking")
role=st.sidebar.selectbox("Demo role",["requester","product","engineer","reviewer","admin"])
st.sidebar.info("Demo roles simulate access. Replace with SSO/JWT and identity-backed permissions before deployment.")
page=st.sidebar.radio("Workspace",["Dashboard","New request","Request inbox","Bug investigation","Product workspace","Approvals","Knowledge base","Conflict & failure handling","Evaluation & audit"])

def can(*roles): return role in roles
def request_picker(label,categories=None):
    rs=list_requests()
    if categories: rs=[r for r in rs if r["category"] in categories]
    if not rs: st.info("No matching requests yet."); return None
    return st.selectbox(label,[r["id"] for r in rs],format_func=lambda x:next(f"{r['title']} · {r['id']}" for r in rs if r["id"]==x))

if page=="Dashboard":
    rs=list_requests();ts=list_tickets();aps=approvals()
    a,b,c,d=st.columns(4)
    a.metric("Requests",len(rs));b.metric("Open tickets",sum(t["status"]!="done" for t in ts));c.metric("Pending approvals",sum(x["status"]=="pending" for x in aps));d.metric("Escalated",sum(r["status"]=="escalated" for r in rs))
    st.subheader("Recent requests")
    if rs: st.dataframe([{"ID":r["id"],"Request":r["title"],"Type":r["category"],"Status":r["status"],"Confidence":r["confidence"]} for r in rs[:12]],use_container_width=True)
    else: st.info("Submit a natural-language request to start.")
elif page=="New request":
    desc=st.text_area("Describe your problem or requirement",height=140,placeholder="The collection dashboard is showing incorrect numbers...")
    if st.button("Submit request",type="primary",disabled=not desc.strip()):
        r=create_request(desc,role);st.session_state.rid=r["id"];st.success(f"Created request {r['id']}")
    rid=st.session_state.get("rid")
    if rid and get_request(rid):
        r=get_request(rid);ctx=json.loads(r["context"])
        st.write(f"**Classification:** {r['category']} · **Status:** {r['status']} · **Confidence:** {r['confidence']:.2f}")
        st.caption(ctx.get("classification_reason",""))
        if ctx.get("duplicate_candidates"):
            st.warning("Possible related requests (not automatically merged):")
            st.dataframe(ctx["duplicate_candidates"],use_container_width=True)
        qs=json.loads(r["questions"])
        if qs:
            st.warning("More information is needed.")
            for q in qs: st.write("• "+q)

            with st.form("answer_form"):
                ans=st.text_area("Additional context / answers",height=130)
                submit = st.form_submit_button("Add context")
            if submit:
             if ans.strip():
               updated = answer_question(rid, ans, role)
             st.success(f"Context saved. New status: {updated['status']}")
             st.rerun()
            else:
               st.warning("Please enter additional context before submitting.")


        else: st.success("No further clarification questions are currently required.")
        with st.expander("Conversation and confirmed facts"):
            for m in messages(rid):st.write(f"**{m['role']}**: {m['content']}")
            st.json(ctx.get("confirmed_facts",[]))
elif page=="Request inbox":
    rs=list_requests()
    if rs:
        st.dataframe([{"ID":r["id"],"Title":r["title"],"Type":r["category"],"Status":r["status"],"Priority":r["priority"],"Confidence":r["confidence"]} for r in rs],use_container_width=True)
        rid=request_picker("Open request");r=get_request(rid)
        if r:
            st.subheader(r["title"]);st.write(r["description"])
            st.json({"category":r["category"],"status":r["status"],"context":json.loads(r["context"]),"questions":json.loads(r["questions"])})
            st.markdown("**Conversation**")
            for m in messages(rid):st.write(m["role"]+": "+m["content"])
            st.markdown("**Audit events**");st.dataframe(events(rid),use_container_width=True)
    else:st.info("No requests yet.")
elif page=="Bug investigation":
    rid=request_picker("Select request",{"bug","configuration","needs_clarification"})
    if rid and can("engineer","admin"):
        logs=st.text_area("Sanitized logs / API errors",height=120)
        repo=st.text_input("Local repository path (read-only inventory)")
        if st.button("Investigate",type="primary"):
            st.session_state.inv=investigate_bug(rid,logs,repo)
        if st.session_state.get("inv"):
            st.markdown(st.session_state.inv["report"]);st.code(st.session_state.inv["evidence"][:5000])
        if st.button("Request engineering action approval"):
            aid=request_approval(rid,"engineering_action",{"next_step":"Investigate in isolated sandbox, run regression tests and propose patch. No production change."})
            st.success(f"Approval #{aid} queued.")
    elif rid: st.warning("Engineer or admin role required.")
elif page=="Product workspace":
    rid=request_picker("Select requirement",{"feature","enhancement","needs_clarification"})
    if rid:
        r=get_request(rid)
        st.write(f"**{r['category']} · {r['status']}**")
        with st.expander("Confirmed context",expanded=True):
            for m in messages(rid):st.write(f"**{m['role']}**: {m['content']}")
        if can("product","admin") and st.button("Generate / refresh PRD",type="primary"):
            st.session_state.prd=generate_prd(rid);st.rerun()
        r=get_request(rid)
        if r["prd"]:
            st.markdown(r["prd"])
            st.download_button("Download PRD (.md)",r["prd"],file_name=f"PRD_{rid}.md",mime="text/markdown")
            if can("product","admin") and st.button("Request PRD approval"):
                aid=request_approval(rid,"prd_approval",{"prd":r["prd"]});st.success(f"Approval #{aid} queued.")
            if can("product","engineer","admin"):
                if st.button("Create engineering ticket"):
                    try:st.success("Ticket: "+create_ticket(rid))
                    except ValueError as e:st.error(str(e))
        else:st.info("Generate a PRD after gathering sufficient context.")
    ts=list_tickets()
    if ts:
        st.subheader("Ticket tracker")
        st.dataframe(ts,use_container_width=True)
        if can("engineer","admin"):
            tid=st.selectbox("Ticket to update",[t["id"] for t in ts]);status=st.selectbox("Status",["open","in_progress","blocked","in_review","done","reopened"]);owner=st.text_input("Owner")
            if st.button("Update ticket"):update_ticket(tid,status,owner or None,role);st.success("Updated");st.rerun()
elif page=="Approvals":
    pending=[a for a in approvals() if a["status"]=="pending"]
    if not pending:st.info("No pending approvals.")
    if can("reviewer","admin"):
        for a in pending:
            with st.expander(f"#{a['id']} · {a['action']} · {a['request_id']}",expanded=True):
                st.json(json.loads(a["payload"]));c1,c2=st.columns(2)
                if c1.button("Approve",key="a"+str(a["id"])):review_approval(a["id"],True,role);st.rerun()
                if c2.button("Reject",key="r"+str(a["id"])):review_approval(a["id"],False,role);st.rerun()
    else:st.warning("Reviewer or admin role required.")
    st.caption("Approval records a human decision; it does not deploy or merge code.")
elif page=="Knowledge base":
    if can("admin","product"):
        with st.form("kb"):
            kind=st.selectbox("Knowledge type",["resolved_bug","product_document","historical_prd","business_rule","human_correction"])
            title=st.text_input("Title");body=st.text_area("Content");tags=st.text_input("Tags")
            if st.form_submit_button("Save knowledge") and title and body:add_knowledge(kind,title,body,tags);st.success("Saved")
    q=st.text_input("Search knowledge")
    if q:st.dataframe(knowledge_search(q),use_container_width=True)
elif page=="Conflict & failure handling":
    rid=request_picker("Select request")
    if rid:
        if can("product","admin"):
            st.subheader("Record stakeholder conflict")
            with st.form("conflict"):
                a=st.text_input("Stakeholder A");sa=st.text_area("Statement A")
                b=st.text_input("Stakeholder B");sb=st.text_area("Statement B")
                owner=st.text_input("Decision owner")
                if st.form_submit_button("Preserve conflict") and a and sa and b and sb:
                    record_conflict(rid,a,sa,b,sb,owner);st.success("Both positions preserved.")
        if can("engineer","admin"):
            st.subheader("Record failed test")
            with st.form("failed"):
                output=st.text_area("Test output");retry=st.number_input("Retry count",min_value=0,value=0);limit=st.number_input("Maximum retries",min_value=1,value=2)
                if st.form_submit_button("Record failure"):
                    st.json(record_failed_test(rid,output,int(retry),int(limit)))
        ctx=json.loads(get_request(rid)["context"])
        st.subheader("Preserved conflicts");st.json(ctx.get("conflicts",[]))
        st.subheader("Failed attempts");st.json(ctx.get("failed_attempts",[]))
elif page=="Evaluation & audit":
    st.subheader("Mandatory assignment scenarios")
    scenarios=[
    ("1 · Ambiguous bug","The collection dashboard is showing incorrect numbers."),
    ("2 · Ambiguous requirement","We need AI to improve agent productivity."),
    ("3 · Incorrect initial classification","The system is not allowing agents to call customers after 7 PM. Please fix this."),
    ("4 · Conflicting information","Sales wants a 5-minute refresh; Operations wants a 30-minute refresh."),
    ("5 · Failed autonomous resolution","The proposed bug fix fails regression tests.")
    ]
    for title,statement in scenarios:
        with st.expander(title):
            st.code(statement)
            if st.button("Create scenario request",key=title):
                r=create_request(statement,"evaluator");st.success(f"{r['id']} · {r['category']}")
    st.subheader("Audit events")
    all_events=[]
    for r in list_requests():all_events.extend(events(r["id"]))
    if all_events:st.dataframe(all_events,use_container_width=True)
    else:st.info("No audit events yet.")
    st.subheader("System counts")
    st.write({"requests":len(list_requests()),"tickets":len(list_tickets()),"approvals":len(approvals())})
