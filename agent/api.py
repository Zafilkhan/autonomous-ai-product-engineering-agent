import os
from typing import Optional
from fastapi import FastAPI,Header,HTTPException
from pydantic import BaseModel,Field
from .core import *

init_db()
app=FastAPI(title="Autonomous AI Product & Engineering Agent",version="2.0")

def auth(role,key):
    expected=os.getenv("APP_API_KEY")
    if expected and key!=expected:raise HTTPException(401,"Invalid API key")
    if role not in {"requester","product","engineer","reviewer","admin"}:raise HTTPException(403,"Unknown role")
    return role

class New(BaseModel):description:str=Field(min_length=5,max_length=10000)
class Answer(BaseModel):answer:str=Field(min_length=1,max_length=10000)
class Investigation(BaseModel):logs:str="";repo_path:str=""
class Decision(BaseModel):approve:bool
class TicketChange(BaseModel):status:str;owner:Optional[str]=None
class Feedback(BaseModel):rating:int=Field(ge=1,le=5);comment:str="";correction:str=""

@app.get("/health")
def health():return {"status":"ok","service":"autonomous-product-engineering-agent"}
@app.post("/requests")
def new(x:New,x_role:str=Header("requester"),x_api_key:Optional[str]=Header(None)):return create_request(x.description,auth(x_role,x_api_key))
@app.get("/requests")
def all(x_role:str=Header("requester"),x_api_key:Optional[str]=Header(None)):auth(x_role,x_api_key);return list_requests()
@app.get("/requests/{rid}")
def detail(rid:str,x_role:str=Header("requester"),x_api_key:Optional[str]=Header(None)):
    auth(x_role,x_api_key);r=get_request(rid)
    if not r:raise HTTPException(404,"Not found")
    return {"request":r,"messages":messages(rid),"events":events(rid),"tickets":list_tickets(rid)}
@app.post("/requests/{rid}/answer")
def answer(rid:str,x:Answer,x_role:str=Header("requester"),x_api_key:Optional[str]=Header(None)):
    auth(x_role,x_api_key)
    try:return answer_question(rid,x.answer,x_role)
    except ValueError as e:raise HTTPException(400,str(e))
@app.post("/requests/{rid}/investigate")
def investigate(rid:str,x:Investigation,x_role:str=Header("engineer"),x_api_key:Optional[str]=Header(None)):
    if auth(x_role,x_api_key) not in {"engineer","admin"}:raise HTTPException(403,"Engineer role required")
    try:return investigate_bug(rid,x.logs,x.repo_path)
    except ValueError as e:raise HTTPException(404,str(e))
@app.post("/requests/{rid}/prd")
def prd(rid:str,x_role:str=Header("product"),x_api_key:Optional[str]=Header(None)):
    if auth(x_role,x_api_key) not in {"product","admin"}:raise HTTPException(403,"Product role required")
    try:return {"prd":generate_prd(rid)}
    except ValueError as e:raise HTTPException(404,str(e))
@app.post("/requests/{rid}/tickets")
def ticket(rid:str,x_role:str=Header("product"),x_api_key:Optional[str]=Header(None)):
    if auth(x_role,x_api_key) not in {"product","engineer","admin"}:raise HTTPException(403,"Not permitted")
    try:return {"ticket_id":create_ticket(rid)}
    except ValueError as e:raise HTTPException(400,str(e))
@app.get("/tickets")
def tickets(x_role:str=Header("engineer"),x_api_key:Optional[str]=Header(None)):auth(x_role,x_api_key);return list_tickets()
@app.patch("/tickets/{tid}")
def change(tid:str,x:TicketChange,x_role:str=Header("engineer"),x_api_key:Optional[str]=Header(None)):
    auth(x_role,x_api_key)
    try:update_ticket(tid,x.status,x.owner,x_role);return {"updated":True}
    except ValueError as e:raise HTTPException(400,str(e))
@app.post("/requests/{rid}/approvals")
def propose(rid:str,x:dict,x_role:str=Header("engineer"),x_api_key:Optional[str]=Header(None)):
    if auth(x_role,x_api_key) not in {"engineer","product","admin"}:raise HTTPException(403,"Not permitted")
    try:return {"approval_id":request_approval(rid,x.get("action","proposal"),x.get("payload",{}))}
    except ValueError as e:raise HTTPException(404,str(e))
@app.get("/approvals")
def get_approvals(x_role:str=Header("reviewer"),x_api_key:Optional[str]=Header(None)):auth(x_role,x_api_key);return approvals()
@app.post("/approvals/{aid}/review")
def review(aid:int,x:Decision,x_role:str=Header("reviewer"),x_api_key:Optional[str]=Header(None)):
    if auth(x_role,x_api_key) not in {"reviewer","admin"}:raise HTTPException(403,"Reviewer role required")
    try:return {"status":review_approval(aid,x.approve,x_role)}
    except ValueError as e:raise HTTPException(400,str(e))
@app.post("/requests/{rid}/feedback")
def feedback(rid:str,x:Feedback,x_role:str=Header("requester"),x_api_key:Optional[str]=Header(None)):
    auth(x_role,x_api_key)
    try:add_feedback(rid,x.rating,x.comment,x.correction);return {"saved":True}
    except ValueError as e:raise HTTPException(404,str(e))
@app.post("/knowledge")
def add(x:dict,x_role:str=Header("admin"),x_api_key:Optional[str]=Header(None)):
    if auth(x_role,x_api_key)!="admin":raise HTTPException(403,"Admin required")
    add_knowledge(x["kind"],x["title"],x["body"],x.get("tags",""));return {"saved":True}
@app.get("/knowledge/search")
def search(q:str,x_role:str=Header("requester"),x_api_key:Optional[str]=Header(None)):auth(x_role,x_api_key);return knowledge_search(q)
@app.post("/requests/{rid}/conflicts")
def conflict(rid:str,x:dict,x_role:str=Header("product"),x_api_key:Optional[str]=Header(None)):
    if auth(x_role,x_api_key) not in {"product","admin"}:raise HTTPException(403,"Product role required")
    try:return record_conflict(rid,x["stakeholder_a"],x["statement_a"],x["stakeholder_b"],x["statement_b"],x.get("decision_owner",""))
    except (ValueError,KeyError) as e:raise HTTPException(400,str(e))
@app.post("/requests/{rid}/failed-tests")
def failed_test(rid:str,x:dict,x_role:str=Header("engineer"),x_api_key:Optional[str]=Header(None)):
    if auth(x_role,x_api_key) not in {"engineer","admin"}:raise HTTPException(403,"Engineer role required")
    try:return record_failed_test(rid,x.get("test_output","No output supplied"),int(x.get("retry_count",0)),int(x.get("max_retries",2)))
    except ValueError as e:raise HTTPException(400,str(e))
