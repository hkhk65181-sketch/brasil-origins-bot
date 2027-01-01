"""Strike staff: 3 strikes ativos = rebaixado um tier. Dono fora.
Integração: demote(user_id, from_tier, to_tier) troca cargo Discord; notify(user_id, text) PV."""
from __future__ import annotations
import sqlite3, time
ORDER=["suporte","mod","supervisor","gerente","adm"]  # dono fora
RANK={t:i+1 for i,t in enumerate(ORDER)}; RANK["dono"]=99
EXPIRE_DAYS=30  # proposta: strike expira em 30 dias; histórico fica
CONFIRM_TTL=120
class Strikes:
    def __init__(self,db="strikes.sqlite3"):
        self.db=sqlite3.connect(db,isolation_level=None); self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS strikes(id INTEGER PRIMARY KEY,target TEXT,target_tier TEXT,
          actor TEXT,actor_tier TEXT,reason TEXT,created REAL,expires REAL,removed INT DEFAULT 0,removed_by TEXT);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ts REAL,actor TEXT,action TEXT,target TEXT,detail TEXT);
        CREATE TABLE IF NOT EXISTS pending(token TEXT PRIMARY KEY,actor TEXT,expires REAL,target TEXT,target_tier TEXT,reason TEXT);""")
    def _audit(self,actor,action,target,detail=""):
        self.db.execute("INSERT INTO audit(ts,actor,action,target,detail) VALUES(?,?,?,?,?)",(time.time(),str(actor),action,str(target),detail))
    def active(self,target):
        now=time.time()
        return [dict(r) for r in self.db.execute(
          "SELECT * FROM strikes WHERE target=? AND removed=0 AND expires>? ORDER BY created",(str(target),now))]
    def preview(self,actor,actor_tier,target,target_tier,reason):
        if target_tier=="dono": raise PermissionError("dono nunca leva strike")
        if target_tier not in RANK or actor_tier not in RANK: raise ValueError("tier inválido")
        if RANK[actor_tier]<=RANK[target_tier]: raise PermissionError("só acima do alvo aplica strike")
        if str(actor)==str(target): raise PermissionError("não aplica em si mesmo")
        reason=(reason or "").strip()
        if len(reason)<5: raise ValueError("motivo obrigatório (mín. 5 caracteres)")
        token=f"{actor}:{target}:{int(time.time()*1000)}"
        self.db.execute("INSERT INTO pending VALUES(?,?,?,?,?,?)",(token,str(actor),time.time()+CONFIRM_TTL,str(target),target_tier,reason))
        n=len(self.active(target))+1
        return {"token":token,"target":str(target),"strikes_after":n,"will_demote":n>=3,
                "message":f"Strike em {target} ({target_tier}): {reason}. Será {n}/3"+(" — REBAIXA um tier." if n>=3 else ".")+" Responda 'confirma' em 2 min ou 'para'."}
    def confirm(self,actor,actor_tier,token,demote=None,notify=None):
        row=self.db.execute("SELECT * FROM pending WHERE token=?",(token,)).fetchone()
        if not row: raise ValueError("preview não encontrado/expirado")
        if row["actor"]!=str(actor): raise PermissionError("só quem pediu confirma")
        if time.time()>row["expires"]: raise ValueError("confirmação expirou")
        target,tier,reason=row["target"],row["target_tier"],row["reason"]
        if RANK[actor_tier]<=RANK[tier] or tier=="dono": raise PermissionError("sem permissão")
        now=time.time()
        _cur=self.db.execute("INSERT INTO strikes(target,target_tier,actor,actor_tier,reason,created,expires) VALUES(?,?,?,?,?,?,?)",
                        (target,tier,str(actor),actor_tier,reason,now,now+EXPIRE_DAYS*86400))
        strike_id=_cur.lastrowid
        self.db.execute("DELETE FROM pending WHERE token=?",(token,))
        n=len(self.active(target)); self._audit(actor,"strike",target,f"{n}/3 {reason}")
        demoted=None
        if n>=3:
            idx=ORDER.index(tier); demoted=ORDER[idx-1] if idx>0 else None  # suporte: perde staff (None)
            if demote: demote(target,tier,demoted)
            self._audit(actor,"demote",target,f"{tier}->{demoted or 'sem staff'}")
            # strikes que causaram rebaixamento expiram na hora (histórico fica), contagem recomeça no tier novo
            self.db.execute("UPDATE strikes SET expires=? WHERE target=? AND removed=0 AND expires>?",(now,target,now))
        if notify:
            txt=f"Você levou um strike ({min(n,3)}/3). Motivo: {reason}."
            if n>=3: txt+=f" Com 3 strikes, você foi rebaixado de {tier} para {demoted or 'sem cargo staff'}."
            notify(target,txt)
        return {"id":strike_id,"target":target,"strikes":n,"demoted_to":demoted if n>=3 else None}
    def cancel(self,actor,token):
        cur=self.db.execute("DELETE FROM pending WHERE token=? AND actor=?",(token,str(actor)))
        return cur.rowcount==1
    def list_strikes(self,actor_tier,target=None):
        if RANK.get(actor_tier,0)<RANK["mod"]: raise PermissionError("só staff")
        if target: return self.active(target)
        now=time.time()
        return [dict(r) for r in self.db.execute("SELECT * FROM strikes WHERE removed=0 AND expires>? ORDER BY target,created",(now,))]
    def remove_strike(self,actor,actor_tier,strike_id):
        row=self.db.execute("SELECT * FROM strikes WHERE id=? AND removed=0",(strike_id,)).fetchone()
        if not row: raise ValueError("strike não encontrado")
        # só acima do alvo, ou ADM/Dono
        if not (RANK.get(actor_tier,0)>RANK[row["target_tier"]] or actor_tier in ("adm","dono")):
            raise PermissionError("remover só acima do alvo/ADM")
        self.db.execute("UPDATE strikes SET removed=1,removed_by=? WHERE id=?",(str(actor),strike_id))
        self._audit(actor,"remove_strike",row["target"],str(strike_id)); return strike_id
    def history(self,actor_tier,target):
        if RANK.get(actor_tier,0)<RANK["supervisor"]: raise PermissionError("histórico Supervisor+")
        return [dict(r) for r in self.db.execute("SELECT * FROM strikes WHERE target=? ORDER BY created",(str(target),))]

# --- upgrade: histórico completo com motivo/hora/provas/rebaixamento ---
from datetime import datetime, timezone, timedelta
BRASILIA=timezone(timedelta(hours=-3))
def _fmt_ts(ts):
    return datetime.fromtimestamp(ts,BRASILIA).strftime("%d/%m/%Y %H:%M")+" (Brasília)"
def format_history(strikes_obj, actor_tier, target, evidence=None,
                   target_label=None, name_resolver=None):
    """'strike historico @pessoa' — evidence: Evidence de provas.py (opcional)."""
    rows=strikes_obj.history(actor_tier,target); now=time.time()
    nome=target_label or target
    def _quem(uid):
        if name_resolver:
            try: return name_resolver(uid) or uid
            except Exception: return uid
        return uid
    if not rows: return f"{nome} não tem strike no histórico."
    lines=[f"Histórico de strikes de {nome}:"]
    for i,r in enumerate(rows,1):
        status="removido" if r["removed"] else "ativo" if r["expires"]>now else "expirado"
        lines.append(f"{i}. #{r['id']} [{status}] {_fmt_ts(r['created'])} — motivo: {r['reason']}")
        lines.append(f"   Aplicado por {_quem(r['actor'])} ({r['actor_tier']}) em {r['target_tier']} · expira {_fmt_ts(r['expires'])}")
        if evidence:
            ev=evidence.list_evidence("strike",r["id"])
            for e in ev:
                lines.append(f"   Prova: {e['link']}"+(f" — palavrão: {e['bad_words']}" if e["bad_words"] not in ("[]","") else ""))
    dem=[dict(x) for x in strikes_obj.db.execute(
        "SELECT * FROM audit WHERE action='demote' AND target=? ORDER BY ts",(str(target),))]
    for d in dem:
        lines.append(f"⬇️ Rebaixamento {_fmt_ts(d['ts'])}: {d['detail']} (por {_quem(d['actor'])})")
    return "\n".join(lines)
def format_summary(strikes_obj, target, target_label=None):
    """'strikes @pessoa' — resumo curto."""
    act=strikes_obj.active(target); now=time.time()
    nome=target_label or target
    if not act: return f"{nome}: 0 strikes ativos."
    nxt=min(r["expires"] for r in act)
    return (f"{nome}: {len(act)}/3 strikes ativos. Último motivo: {act[-1]['reason']}. "
            f"Próximo expira {_fmt_ts(nxt)}.")
