"""Upgrade warn/ban integrado. Integração: ban_user(id,reason,delete_days), unban_user(id), notify(id,text).
Alvo sem staff = tier 'membro' (0). Nunca igual/maior nem dono."""
from __future__ import annotations
import re, sqlite3, time
RANK={"membro":0,"suporte":1,"mod":2,"supervisor":3,"gerente":4,"adm":5,"dono":99}
WARN_EXPIRE_DAYS=30; CONFIRM_TTL=120; COOLDOWN=10
DUR={"1h":3600,"6h":21600,"1d":86400,"3d":259200,"7d":604800,"30d":2592000,"permanente":None}
class Moderation:
    def __init__(self,db="moderacao.sqlite3"):
        self.db=sqlite3.connect(db,isolation_level=None); self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS warns(id INTEGER PRIMARY KEY,target TEXT,target_tier TEXT,actor TEXT,actor_tier TEXT,reason TEXT,created REAL,expires REAL,removed INT DEFAULT 0,removed_by TEXT);
        CREATE TABLE IF NOT EXISTS bans(id INTEGER PRIMARY KEY,target TEXT,target_tier TEXT,actor TEXT,actor_tier TEXT,reason TEXT,created REAL,expires REAL,active INT DEFAULT 1,unbanned_by TEXT);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ts REAL,actor TEXT,action TEXT,target TEXT,detail TEXT);
        CREATE TABLE IF NOT EXISTS pending(token TEXT PRIMARY KEY,actor TEXT,expires REAL,kind TEXT,target TEXT,target_tier TEXT,reason TEXT,duration TEXT);""")
        self.last={}
    def _audit(self,a,act,t,d=""): self.db.execute("INSERT INTO audit(ts,actor,action,target,detail) VALUES(?,?,?,?,?)",(time.time(),str(a),act,str(t),d))
    def _check(self,actor,at,target,tt,reason,min_actor):
        if tt=="dono": raise PermissionError("dono nunca")
        if RANK.get(at,0)<min_actor: raise PermissionError("tier insuficiente")
        if RANK[at]<=RANK.get(tt,0): raise PermissionError("só acima do alvo")
        if str(actor)==str(target): raise PermissionError("não em si mesmo")
        reason=(reason or "").strip()
        if len(reason)<5: raise ValueError("motivo obrigatório")
        if time.time()-self.last.get(str(actor),0)<COOLDOWN: raise ValueError("cooldown")
        return reason
    def _pending(self,actor,kind,target,tt,reason,duration=None):
        token=f"{kind}:{actor}:{target}:{int(time.time()*1000)}"
        self.db.execute("INSERT INTO pending VALUES(?,?,?,?,?,?,?,?)",(token,str(actor),time.time()+CONFIRM_TTL,kind,str(target),tt,reason,duration))
        return token
    def _take(self,actor,token,kind):
        r=self.db.execute("SELECT * FROM pending WHERE token=? AND kind=?",(token,kind)).fetchone()
        if not r: raise ValueError("preview não encontrado/expirado")
        if r["actor"]!=str(actor): raise PermissionError("só quem pediu confirma")
        if time.time()>r["expires"]: raise ValueError("confirmação expirou")
        self.db.execute("DELETE FROM pending WHERE token=?",(token,)); self.last[str(actor)]=time.time(); return r
    def cancel(self,actor,token):
        return self.db.execute("DELETE FROM pending WHERE token=? AND actor=?",(token,str(actor))).rowcount==1
    # WARN — Mod+ aplica (acima do alvo); expira 30d; 3 warns ativos só ALERTA staff (proposta: não vira strike sozinho)
    def preview_warn(self,actor,at,target,tt,reason):
        reason=self._check(actor,at,target,tt,reason,RANK["mod"])
        token=self._pending(actor,"warn",target,tt,reason); n=len(self.active_warns(target))+1
        return {"token":token,"warns_after":n,"alert_staff":n>=3,
          "message":f"Warn em {target}: {reason}. Será {n} ativo(s)"+(" — 3+ warns, staff acima deve avaliar strike." if n>=3 else ".")+" 'confirma' em 2 min ou 'para'."}
    def confirm_warn(self,actor,at,token,notify=None):
        r=self._take(actor,token,"warn"); now=time.time()
        self.db.execute("INSERT INTO warns(target,target_tier,actor,actor_tier,reason,created,expires) VALUES(?,?,?,?,?,?,?)",
          (r["target"],r["target_tier"],str(actor),at,r["reason"],now,now+WARN_EXPIRE_DAYS*86400))
        n=len(self.active_warns(r["target"])); self._audit(actor,"warn",r["target"],r["reason"])
        if notify: notify(r["target"],f"Você levou um warn ({n} ativo(s)). Motivo: {r['reason']}. Expira em {WARN_EXPIRE_DAYS} dias.")
        return {"target":r["target"],"warns":n,"alert_staff":n>=3}
    def active_warns(self,target):
        return [dict(x) for x in self.db.execute("SELECT * FROM warns WHERE target=? AND removed=0 AND expires>? ORDER BY created",(str(target),time.time()))]
    def list_warns(self,at,target=None):
        if RANK.get(at,0)<RANK["mod"]: raise PermissionError("só staff")
        if target: return self.active_warns(target)
        return [dict(x) for x in self.db.execute("SELECT * FROM warns WHERE removed=0 AND expires>? ORDER BY target,created",(time.time(),))]
    def remove_warn(self,actor,at,warn_id):
        r=self.db.execute("SELECT * FROM warns WHERE id=? AND removed=0",(warn_id,)).fetchone()
        if not r: raise ValueError("warn não encontrado")
        if not (RANK.get(at,0)>RANK[r["target_tier"]] or at in ("adm","dono")): raise PermissionError("remover só acima/ADM")
        self.db.execute("UPDATE warns SET removed=1,removed_by=? WHERE id=?",(str(actor),warn_id)); self._audit(actor,"remove_warn",r["target"],str(warn_id)); return warn_id
    # BAN — Supervisor+ temporário; permanente Gerente+; unban acima/ADM
    def preview_ban(self,actor,at,target,tt,reason,duration="7d"):
        if duration not in DUR: raise ValueError("duração: 1h,6h,1d,3d,7d,30d,permanente")
        reason=self._check(actor,at,target,tt,reason,RANK["supervisor"])
        if duration=="permanente" and RANK[at]<RANK["gerente"]: raise PermissionError("permanente só Gerente+")
        if self.active_ban(target): raise ValueError("já está banido")
        token=self._pending(actor,"ban",target,tt,reason,duration)
        return {"token":token,"message":f"Ban {duration} em {target}: {reason}. 'confirma' em 2 min ou 'para'."}
    def confirm_ban(self,actor,at,token,ban_user=None,notify=None):
        r=self._take(actor,token,"ban"); now=time.time(); secs=DUR[r["duration"]]
        # PV antes do ban (depois não alcança)
        if notify:
            try: notify(r["target"],f"Você foi banido ({r['duration']}). Motivo: {r['reason']}.")
            except Exception: pass
        if ban_user: ban_user(r["target"],r["reason"])
        self.db.execute("INSERT INTO bans(target,target_tier,actor,actor_tier,reason,created,expires) VALUES(?,?,?,?,?,?,?)",
          (r["target"],r["target_tier"],str(actor),at,r["reason"],now,now+secs if secs else None))
        self._audit(actor,"ban",r["target"],f"{r['duration']} {r['reason']}")
        return {"target":r["target"],"duration":r["duration"]}
    def active_ban(self,target):
        r=self.db.execute("SELECT * FROM bans WHERE target=? AND active=1 AND (expires IS NULL OR expires>?)",(str(target),time.time())).fetchone()
        return dict(r) if r else None
    def list_bans(self,at):
        if RANK.get(at,0)<RANK["mod"]: raise PermissionError("só staff")
        return [dict(x) for x in self.db.execute("SELECT * FROM bans WHERE active=1 AND (expires IS NULL OR expires>?) ORDER BY created",(time.time(),))]
    def unban(self,actor,at,target,unban_user=None):
        b=self.active_ban(target)
        if not b: raise ValueError("sem ban ativo")
        if not (RANK.get(at,0)>RANK[b["target_tier"]] or at in ("adm","dono")): raise PermissionError("unban só acima/ADM")
        if unban_user: unban_user(str(target))
        self.db.execute("UPDATE bans SET active=0,unbanned_by=? WHERE id=?",(str(actor),b["id"])); self._audit(actor,"unban",target); return str(target)
    def due_unbans(self):
        """Chamar de minuto em minuto: devolve bans temporários vencidos pra desbanir no Discord."""
        rows=[dict(x) for x in self.db.execute("SELECT * FROM bans WHERE active=1 AND expires IS NOT NULL AND expires<=?",(time.time(),))]
        for b in rows:
            self.db.execute("UPDATE bans SET active=0,unbanned_by='auto' WHERE id=?",(b["id"],)); self._audit("auto","unban_expired",b["target"])
        return rows
