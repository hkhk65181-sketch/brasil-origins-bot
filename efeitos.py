"""Instalar/gerenciar efeitos staff — núcleo sem Discord, ligável na lista existente.
Integração: register_effect(name, path) adiciona na lista atual; play_effect(name, ctx)
toca com volume teto. Aqui ficam validação, tiers, preview/confirma, cota e auditoria."""
from __future__ import annotations
import hashlib, json, os, re, sqlite3, time
TIERS={"suporte":1,"mod":2,"supervisor":3,"gerente":4,"adm":5,"dono":6}
QUOTA={"supervisor":3,"gerente":5,"adm":10,"dono":10**9}
MAX_BYTES=5*1024*1024; MAX_SECONDS=30; VOLUME_CAP=0.8; CONFIRM_TTL=120; COOLDOWN=30
EXTS={".mp3",".ogg",".wav"}
def norm_name(n):
    n=re.sub(r"\s+","-",n.strip().lower()); n=re.sub(r"[^a-z0-9\-_]","",n)
    if not (2<=len(n)<=32): raise ValueError("nome deve ter 2-32 caracteres simples")
    return n
class Effects:
    def __init__(self, db="efeitos.sqlite3", folder="efeitos"):
        os.makedirs(folder,exist_ok=True); self.folder=folder
        self.db=sqlite3.connect(db,isolation_level=None); self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS effects(name TEXT PRIMARY KEY,path TEXT,hash TEXT UNIQUE,
          owner TEXT,owner_tier TEXT,enabled INT DEFAULT 1,pending INT DEFAULT 0,created REAL,size INT,duration REAL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ts REAL,actor TEXT,action TEXT,name TEXT,detail TEXT);
        CREATE TABLE IF NOT EXISTS pending(token TEXT PRIMARY KEY,actor TEXT,expires REAL,payload TEXT);""")
        self.last_install={}
    def _audit(self,actor,action,name,detail=""):
        self.db.execute("INSERT INTO audit(ts,actor,action,name,detail) VALUES(?,?,?,?,?)",(time.time(),str(actor),action,name,detail))
    def _get(self,name): return self.db.execute("SELECT * FROM effects WHERE name=?",(norm_name(name),)).fetchone()
    def validate(self,name,filename,data,duration):
        name=norm_name(name); ext=os.path.splitext(filename.lower())[1]
        if ext not in EXTS: raise ValueError("formato aceito: mp3, ogg ou wav")
        if len(data)>MAX_BYTES: raise ValueError("máximo 5MB")
        if duration>MAX_SECONDS: raise ValueError("máximo 30s")
        if self._get(name): raise ValueError("nome já existe")
        h=hashlib.sha256(data).hexdigest()
        if self.db.execute("SELECT 1 FROM effects WHERE hash=?",(h,)).fetchone(): raise ValueError("arquivo duplicado")
        return name,ext,h
    def preview_install(self,actor,tier,name,filename,data,duration,source="anexo"):
        if TIERS.get(tier,0)<TIERS["mod"]: raise PermissionError("só staff")
        name,ext,h=self.validate(name,filename,data,duration)
        path=os.path.join(self.folder,name+ext)
        token=hashlib.sha256(f"{actor}:{name}:{h}:{time.time()}".encode()).hexdigest()[:16]
        payload=json.dumps({"name":name,"path":path,"hash":h,"tier":tier,"size":len(data),"duration":duration,"source":source})
        # guarda bytes em arquivo temporário de preview; só vira efeito no confirma
        open(path+".preview","wb").write(data)
        self.db.execute("INSERT INTO pending VALUES(?,?,?,?)",(token,str(actor),time.time()+CONFIRM_TTL,payload))
        return {"token":token,"preview":path+".preview","name":name,"size":len(data),"duration":duration,
                "volume_cap":VOLUME_CAP,"message":f"Preview de '{name}' ({duration}s). Responda 'confirma' em 2 min ou 'para'."}
    def confirm_install(self,actor,tier,token,register_effect=None):
        row=self.db.execute("SELECT * FROM pending WHERE token=?",(token,)).fetchone()
        if not row: raise ValueError("preview não encontrado/expirado")
        if row["actor"]!=str(actor): raise PermissionError("só quem pediu confirma")
        if time.time()>row["expires"]: raise ValueError("confirmação expirou, peça preview de novo")
        p=json.loads(row["payload"]); now=time.time()
        if now-self.last_install.get(str(actor),0)<COOLDOWN: raise ValueError("cooldown de instalação")
        day=time.strftime("%Y-%m-%d")
        used=self.db.execute("SELECT COUNT(*) c FROM audit WHERE actor=? AND action='install' AND date(ts,'unixepoch')=?",(str(actor),day)).fetchone()["c"]
        pending = TIERS[tier] < TIERS["supervisor"]  # Suporte/Mod propõem
        if not pending and used>=QUOTA.get(tier,0): raise ValueError("cota do dia atingida")
        os.replace(p["path"]+".preview",p["path"])
        self.db.execute("INSERT INTO effects VALUES(?,?,?,?,?,?,?,?,?,?)",
            (p["name"],p["path"],p["hash"],str(actor),tier,0 if pending else 1,1 if pending else 0,now,p["size"],p["duration"]))
        self.db.execute("DELETE FROM pending WHERE token=?",(token,)); self.last_install[str(actor)]=now
        self._audit(actor,"propose" if pending else "install",p["name"],p["source"])
        if register_effect and not pending: register_effect(p["name"],p["path"],volume=VOLUME_CAP)
        return {"name":p["name"],"pending":pending}
    def cancel(self,actor,token):
        row=self.db.execute("SELECT * FROM pending WHERE token=?",(token,)).fetchone()
        if row and row["actor"]==str(actor):
            p=json.loads(row["payload"])
            try: os.remove(p["path"]+".preview")
            except FileNotFoundError: pass
            self.db.execute("DELETE FROM pending WHERE token=?",(token,)); return True
        return False
    def list_effects(self,tier):
        if TIERS.get(tier,0)<1: raise PermissionError("só staff")
        return [dict(r) for r in self.db.execute("SELECT name,owner,owner_tier,enabled,pending,size,duration FROM effects ORDER BY name")]
    def approve(self,actor,tier,name,register_effect=None):
        if TIERS.get(tier,0)<TIERS["gerente"]: raise PermissionError("Gerente+ aprova")
        e=self._get(name)
        if not e or not e["pending"]: raise ValueError("sem proposta pendente")
        self.db.execute("UPDATE effects SET pending=0,enabled=1 WHERE name=?",(e["name"],))
        self._audit(actor,"approve",e["name"])
        if register_effect: register_effect(e["name"],e["path"],volume=VOLUME_CAP)
        return e["name"]
    def _can_manage(self,actor,tier,e):
        if TIERS.get(tier,0)>=TIERS["adm"]: return True
        if str(actor)==e["owner"] and TIERS.get(tier,0)>=TIERS["supervisor"]: return True
        if TIERS.get(tier,0)>=TIERS["gerente"] and TIERS[tier]>TIERS[e["owner_tier"]]: return True
        return False
    def rename(self,actor,tier,old,new):
        e=self._get(old); new=norm_name(new)
        if not e or not self._can_manage(actor,tier,e): raise PermissionError("sem permissão")
        if self._get(new): raise ValueError("nome já existe")
        self.db.execute("UPDATE effects SET name=? WHERE name=?",(new,e["name"])); self._audit(actor,"rename",new,old); return new
    def remove(self,actor,tier,name):
        e=self._get(name)
        if not e or not self._can_manage(actor,tier,e): raise PermissionError("sem permissão")
        self.db.execute("DELETE FROM effects WHERE name=?",(e["name"],)); self._audit(actor,"remove",e["name"]); return e["name"]
    def set_enabled(self,actor,tier,name,on):
        e=self._get(name)
        if not e or TIERS.get(tier,0)<TIERS["supervisor"] or not self._can_manage(actor,tier,e): raise PermissionError("sem permissão")
        self.db.execute("UPDATE effects SET enabled=? WHERE name=?",(1 if on else 0,e["name"]))
        self._audit(actor,"enable" if on else "disable",e["name"]); return bool(on)
    def test(self,tier,name):
        if TIERS.get(tier,0)<1: raise PermissionError("só staff")
        e=self._get(name)
        if not e: raise ValueError("efeito não encontrado")
        return {"name":e["name"],"path":e["path"],"volume":VOLUME_CAP,"only_caller":True}
