from __future__ import annotations
import json,sqlite3
from datetime import UTC,datetime,timedelta
from typing import Any
from uuid import uuid4
from app.database import Database
def now_iso()->str: return datetime.now(UTC).isoformat()
class Repository:
 def __init__(self,db:Database): self.db=db
 def enqueue(self,job_type:str,payload:dict[str,Any],max_attempts:int=3)->dict:
  if len(json.dumps(payload,ensure_ascii=False))>32000: raise ValueError("Job payload exceeds 32 KB")
  jid,now=str(uuid4()),now_iso()
  with self.db.transaction(immediate=True) as c:
   c.execute("INSERT INTO jobs(id,job_type,payload_json,status,attempts,max_attempts,created_at,scheduled_at) VALUES(?,?,?,'queued',0,?,?,?)",(jid,job_type,json.dumps(payload,ensure_ascii=False),max_attempts,now,now))
  return self.get_job(jid)
 def claim_job(self,lease_seconds:int=180)->dict|None:
  now=datetime.now(UTC); cutoff=(now-timedelta(seconds=lease_seconds)).isoformat()
  with self.db.transaction(immediate=True) as c:
   c.execute("UPDATE jobs SET status='failed',finished_at=?,heartbeat_at=NULL,last_error_code='WORKER_LEASE_EXPIRED',last_error_message='Worker lease expired' WHERE status='running' AND heartbeat_at<? AND attempts>=max_attempts",(now.isoformat(),cutoff))
   c.execute("UPDATE jobs SET status='queued',started_at=NULL,heartbeat_at=NULL WHERE status='running' AND heartbeat_at<? AND attempts<max_attempts",(cutoff,))
   row=c.execute("SELECT * FROM jobs WHERE status='queued' AND scheduled_at<=? ORDER BY created_at LIMIT 1",(now.isoformat(),)).fetchone()
   if row is None:return None
   started=now.isoformat()
   if c.execute("UPDATE jobs SET status='running',attempts=attempts+1,started_at=?,heartbeat_at=? WHERE id=? AND status='queued'",(started,started,row["id"])).rowcount!=1:return None
  return self.get_job(row["id"])
 def finish_job(self,jid:str,result:dict[str,Any])->None:
  with self.db.transaction(immediate=True) as c:c.execute("UPDATE jobs SET status='succeeded',result_json=?,finished_at=?,heartbeat_at=NULL,last_error_code=NULL,last_error_message=NULL WHERE id=? AND status='running'",(json.dumps(result,ensure_ascii=False),now_iso(),jid))
 def fail_job(self,jid:str,code:str,message:str)->None:
  with self.db.transaction(immediate=True) as c:c.execute("UPDATE jobs SET status='failed',finished_at=?,heartbeat_at=NULL,last_error_code=?,last_error_message=? WHERE id=? AND status='running'",(now_iso(),code[:80],message[:500],jid))
 def cancel_job(self,jid:str)->bool:
  with self.db.transaction(immediate=True) as c:n=c.execute("UPDATE jobs SET status='cancelled',finished_at=? WHERE id=? AND status='queued'",(now_iso(),jid)).rowcount
  return n==1
 def get_job(self,jid:str)->dict|None:
  c=self.db.connect()
  try:r=c.execute("SELECT * FROM jobs WHERE id=?",(jid,)).fetchone()
  finally:c.close()
  return self._job_dict(r) if r else None
 def list_jobs(self,limit:int=20)->list[dict]:
  c=self.db.connect()
  try:rows=c.execute("SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
  finally:c.close()
  return [self._job_dict(r) for r in rows]
 @staticmethod
 def _job_dict(row:sqlite3.Row)->dict:
  x=dict(row);x["payload"]=json.loads(x.pop("payload_json"));x["result"]=json.loads(x.pop("result_json")) if x["result_json"] else None;x.pop("result_json");return x
 def upsert_ad(self,ad:dict[str,Any])->tuple[dict,bool]:
  now=now_iso()
  with self.db.transaction(immediate=True) as c:
   old=c.execute("SELECT * FROM ads WHERE source=? AND source_record_id=?",(ad["source"],ad["source_record_id"])).fetchone()
   if old is None:
    aid,created=str(uuid4()),True
    c.execute("INSERT INTO ads(id,source,source_record_id,source_url,title,description,category_path_json,observed_at,content_fingerprint,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(aid,ad["source"],ad["source_record_id"],ad["source_url"],ad["title"],ad.get("description"),json.dumps(ad["category_path"],ensure_ascii=False),ad["observed_at"],ad["content_fingerprint"],now,now))
    c.execute("INSERT INTO ad_history(ad_id,content_fingerprint,title,description,observed_at,recorded_at) VALUES(?,?,?,?,?,?)",(aid,ad["content_fingerprint"],ad["title"],ad.get("description"),ad["observed_at"],now))
   else:
    aid,created=old["id"],False
    if old["content_fingerprint"]!=ad["content_fingerprint"]:
     c.execute("INSERT INTO ad_history(ad_id,content_fingerprint,title,description,observed_at,recorded_at) VALUES(?,?,?,?,?,?)",(aid,ad["content_fingerprint"],ad["title"],ad.get("description"),ad["observed_at"],now))
     c.execute("UPDATE ads SET title=?,description=?,category_path_json=?,observed_at=?,content_fingerprint=?,updated_at=? WHERE id=?",(ad["title"],ad.get("description"),json.dumps(ad["category_path"],ensure_ascii=False),ad["observed_at"],ad["content_fingerprint"],now,aid))
  return self.get_ad(aid),created
 def get_ad(self,aid:str)->dict|None:
  c=self.db.connect()
  try:r=c.execute("SELECT * FROM ads WHERE id=?",(aid,)).fetchone()
  finally:c.close()
  return self._ad_dict(r) if r else None
 def list_ads(self,limit:int=50)->list[dict]:
  c=self.db.connect()
  try:rows=c.execute("SELECT * FROM ads ORDER BY observed_at DESC LIMIT ?",(limit,)).fetchall()
  finally:c.close()
  return [self._ad_dict(r) for r in rows]
 @staticmethod
 def _ad_dict(row:sqlite3.Row)->dict:
  x=dict(row);x["category_path"]=json.loads(x.pop("category_path_json"));return x
 def counts(self)->dict[str,int]:
  c=self.db.connect()
  try:
   ads=c.execute("SELECT COUNT(*) FROM ads").fetchone()[0];queued=c.execute("SELECT COUNT(*) FROM jobs WHERE status='queued'").fetchone()[0];running=c.execute("SELECT COUNT(*) FROM jobs WHERE status='running'").fetchone()[0];failed=c.execute("SELECT COUNT(*) FROM jobs WHERE status='failed'").fetchone()[0]
  finally:c.close()
  return {"ads":ads,"queued_jobs":queued,"running_jobs":running,"failed_jobs":failed}
