"""Etapas 4-7 — diff/extras/contador, acesso, IA/voz, celular/otimização/nuvem."""
from __future__ import annotations
import time

VOLATILE={"position","members","updated_at","timestamp"}
def _canon(item):
    out={}
    for k,v in item.items():
        if k in VOLATILE: continue
        if k=="permissions": v=str(v)
        if k=="color" and v in (None,0): v=0
        if k=="overwrites" and isinstance(v,list): v=sorted(v,key=lambda x:str(x.get("id")))
        out[k]=v
    return out
def diff_items(backup_items, current_items):
    b={str(i["id"]):_canon(i) for i in backup_items}
    c={str(i["id"]):_canon(i) for i in current_items}
    changed=[]
    for id_ in sorted(b.keys() & c.keys()):
        if b[id_]!=c[id_]:
            changed.append({"id":id_,"antes":b[id_],"depois":c[id_]})
    return {"changed":changed,"only_backup":sorted(b.keys()-c.keys()),
            "extras_kept":sorted(c.keys()-b.keys()),"total":len(changed)}

class Counter:
    def __init__(self): self.value=None; self.at=None
    def set(self,v): self.value=v; self.at=time.time()
    def view(self,max_age=120):
        stale=self.at is None or time.time()-self.at>max_age
        return {"value":self.value,"updated_at":self.at,"stale":stale,
                "label":("desatualizado" if stale else "atualizado")}

def tier_from_roles(role_ids, tier_by_role_id):
    order={"suporte":1,"mod":2,"supervisor":3,"gerente":4,"adm":5,"dono":6}
    best=None
    for rid in role_ids:
        t=tier_by_role_id.get(str(rid))
        if t and (best is None or order[t]>order[best]): best=t
    return best

class LoginGuard:
    def __init__(self,max_tries=5,window=900):
        self.max=max_tries; self.window=window; self.tries={}
    def allow(self,key):
        now=time.time(); lst=[t for t in self.tries.get(key,[]) if now-t<self.window]
        self.tries[key]=lst; return len(lst)<self.max
    def fail(self,key): self.tries.setdefault(key,[]).append(time.time())
    def success(self,key): self.tries.pop(key,None)

def backoff_delay(attempt, retry_after=None):
    if retry_after: return min(float(retry_after),300)
    return min(2**attempt,60)

class CircuitBreaker:
    def __init__(self,threshold=3,cooldown=120):
        self.threshold=threshold; self.cooldown=cooldown; self.fails=0; self.open_until=0
    def allow(self): return time.time()>=self.open_until
    def fail(self):
        self.fails+=1
        if self.fails>=self.threshold: self.open_until=time.time()+self.cooldown
    def success(self): self.fails=0

def voice_result(ok, error=None):
    return {"type":"audio","ok":True} if ok else {"type":"audio","ok":False,
            "error":error or "falha_voz","retry":True,"fallback_silencioso":False}

OPTIMIZATION={"max_messages":200,"intents":["guilds","members","messages"],
  "cache_ttl_seconds":300,"ai_concurrency":3,"backup_chunk":100,"target_rss_mb":"80-120"}
CLOUD={"workers":"site/api","d1":"relacional","durable_objects":"sessao/fila/confirmacao",
  "kv":"so_cache","r2":"backup/midia","local":"so_cache_descartavel",
  "r2_alert_percent":[50,80],"free":{"workers_req_dia":100000,"d1_gb":5,"kv_gb":1,"r2_gb_mes":10}}
MOBILE_CSS="""
.modal{max-width:min(560px,94vw);max-height:92dvh;overflow:auto}
.modal-actions{position:sticky;bottom:0;display:flex;gap:8px;padding:12px;background:inherit}
@media(max-width:640px){.modal{width:94vw}.modal-actions button{flex:1;min-height:48px}}
"""
