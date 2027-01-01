"""PV automático de punição (warn/mute/ban/strike) + upgrade do mute.
Integração: notify(user_id,text) manda PV (pode falhar se fechado);
mute_user(id,seconds,reason)/unmute_user(id) aplicam timeout/cargo no Discord."""
from __future__ import annotations
import sqlite3, time
SERVER="Brasil Origins"
APPEAL="Pra recorrer, chama um ADM/Dono no PV com o motivo e, se tiver, print do ocorrido."
RANK={"membro":0,"suporte":1,"mod":2,"supervisor":3,"gerente":4,"adm":5,"dono":99}
DUR={"10m":600,"1h":3600,"6h":21600,"1d":86400,"3d":259200,"7d":604800}
def pv_text(kind,reason,actor,duration=None,extra=""):
    titles={"warn":"⚠️ Você levou um warn","mute":"🔇 Você foi mutado","ban":"⛔ Você foi banido","strike":"⚡ Você levou um strike"}
    lines=[f"{titles[kind]} no servidor {SERVER}.",f"Motivo: {reason}",f"Aplicado por: {actor}"]
    if duration: lines.append(f"Duração/expiração: {duration}")
    if extra: lines.append(extra)
    lines.append(APPEAL)
    return "\n".join(lines)
def send_pv(notify,user_id,kind,reason,actor,duration=None,extra="",audit=None):
    """PV fechado registra falha e NÃO trava a punição. Retorna True/False."""
    try:
        notify(str(user_id),pv_text(kind,reason,actor,duration,extra)); ok=True
    except Exception as e:
        ok=False
        if audit: audit("pv_failed",str(user_id),f"{kind}: {e}")
    if ok and audit: audit("pv_sent",str(user_id),kind)
    return ok
# Uso nos módulos existentes:
# warn:  send_pv(notify,target,"warn",reason,actor,duration="expira em 30 dias",extra=f"{n} warn(s) ativo(s)")
# ban:   send_pv(...) ANTES de ban_user
# strike: send_pv(notify,target,"strike",reason,actor,duration="expira em 1 mês",extra=f"{n}/3 strikes")
class Mutes:
    def __init__(self,db="mutes.sqlite3"):
        self.db=sqlite3.connect(db,isolation_level=None); self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS mutes(id INTEGER PRIMARY KEY,target TEXT,target_tier TEXT,actor TEXT,actor_tier TEXT,reason TEXT,created REAL,expires REAL,active INT DEFAULT 1,unmuted_by TEXT,pv_ok INT);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ts REAL,actor TEXT,action TEXT,target TEXT,detail TEXT);
        CREATE TABLE IF NOT EXISTS pending(token TEXT PRIMARY KEY,actor TEXT,expires REAL,target TEXT,target_tier TEXT,reason TEXT,duration TEXT);""")
    def _audit(self,a,act,t,d=""): self.db.execute("INSERT INTO audit(ts,actor,action,target,detail) VALUES(?,?,?,?,?)",(time.time(),str(a),act,str(t),d))
    def preview(self,actor,at,target,tt,reason,duration="1h"):
        if duration not in DUR: raise ValueError("duração: 10m,1h,6h,1d,3d,7d")
        if tt=="dono": raise PermissionError("dono nunca")
        if RANK.get(at,0)<RANK["mod"]: raise PermissionError("mute Mod+")
        if RANK[at]<=RANK.get(tt,0): raise PermissionError("só acima do alvo")
        if str(actor)==str(target): raise PermissionError("não em si mesmo")
        reason=(reason or "").strip()
        if len(reason)<5: raise ValueError("motivo obrigatório")
        if self.active_mute(target): raise ValueError("já está mutado")
        token=f"mute:{actor}:{target}:{int(time.time()*1000)}"
        self.db.execute("INSERT INTO pending VALUES(?,?,?,?,?,?,?)",(token,str(actor),time.time()+120,str(target),tt,reason,duration))
        return {"token":token,"message":f"Mute {duration} em {target}: {reason}. 'confirma' em 2 min ou 'para'."}
    def confirm(self,actor,at,token,mute_user=None,notify=None):
        r=self.db.execute("SELECT * FROM pending WHERE token=?",(token,)).fetchone()
        if not r: raise ValueError("preview não encontrado/expirado")
        if r["actor"]!=str(actor): raise PermissionError("só quem pediu confirma")
        if time.time()>r["expires"]: raise ValueError("confirmação expirou")
        self.db.execute("DELETE FROM pending WHERE token=?",(token,))
        now=time.time(); secs=DUR[r["duration"]]
        if mute_user: mute_user(r["target"],secs,r["reason"])
        pv_ok=send_pv(notify,r["target"],"mute",r["reason"],actor,duration=r["duration"],
                      audit=lambda act,t,d:self._audit(actor,act,t,d)) if notify else False
        self.db.execute("INSERT INTO mutes(target,target_tier,actor,actor_tier,reason,created,expires,pv_ok) VALUES(?,?,?,?,?,?,?,?)",
                        (r["target"],r["target_tier"],str(actor),at,r["reason"],now,now+secs,1 if pv_ok else 0))
        self._audit(actor,"mute",r["target"],f"{r['duration']} {r['reason']}")
        return {"target":r["target"],"duration":r["duration"],"pv_ok":pv_ok}
    def cancel(self,actor,token):
        return self.db.execute("DELETE FROM pending WHERE token=? AND actor=?",(token,str(actor))).rowcount==1
    def active_mute(self,target):
        r=self.db.execute("SELECT * FROM mutes WHERE target=? AND active=1 AND expires>?",(str(target),time.time())).fetchone()
        return dict(r) if r else None
    def list_mutes(self,at):
        if RANK.get(at,0)<RANK["mod"]: raise PermissionError("só staff")
        return [dict(x) for x in self.db.execute("SELECT * FROM mutes WHERE active=1 AND expires>? ORDER BY created",(time.time(),))]
    def unmute(self,actor,at,target,unmute_user=None,notify=None):
        m=self.active_mute(target)
        if not m: raise ValueError("sem mute ativo")
        if not (RANK.get(at,0)>RANK[m["target_tier"]] or at in ("adm","dono")): raise PermissionError("unmute só acima/ADM")
        if unmute_user: unmute_user(str(target))
        self.db.execute("UPDATE mutes SET active=0,unmuted_by=? WHERE id=?",(str(actor),m["id"])); self._audit(actor,"unmute",target)
        if notify:
            try: notify(str(target),f"Seu mute no {SERVER} foi removido por {actor}.")
            except Exception: pass
        return str(target)
    def due_unmutes(self):
        rows=[dict(x) for x in self.db.execute("SELECT * FROM mutes WHERE active=1 AND expires<=?",(time.time(),))]
        for m in rows:
            self.db.execute("UPDATE mutes SET active=0,unmuted_by='auto' WHERE id=?",(m["id"],)); self._audit("auto","unmute_expired",m["target"])
        return rows
