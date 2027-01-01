"""Comando staff cargo: dar cargo específico de um tier só pra quem já é staff.
Integração: roles_by_tier = {'suporte':['Suporte',...],...} vindo da sincronização de cargos;
apply_roles(user_id, add=[...], remove=[...]); notify(user_id,text)."""
from __future__ import annotations
import sqlite3, time
ORDER=["suporte","mod","supervisor","gerente","adm"]
RANK={t:i+1 for i,t in enumerate(ORDER)}; RANK["dono"]=99
def _is_dono_bosmp(roles):
    return any("dono" in str(r).lower() and "bosmp" in str(r).lower() for r in roles or ())
class StaffCargo:
    def __init__(self,roles_by_tier,db="staff_cargo.sqlite3"):
        self.roles={t:list(v) for t,v in roles_by_tier.items()}
        self.db=sqlite3.connect(db,isolation_level=None); self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ts REAL,actor TEXT,action TEXT,target TEXT,detail TEXT);
        CREATE TABLE IF NOT EXISTS pending(token TEXT PRIMARY KEY,actor TEXT,expires REAL,target TEXT,current_tier TEXT,new_tier TEXT,role TEXT);""")
    def _audit(self,a,act,t,d=""): self.db.execute("INSERT INTO audit(ts,actor,action,target,detail) VALUES(?,?,?,?,?)",(time.time(),str(a),act,str(t),d))
    def list_roles(self):
        return {t:self.roles.get(t,[]) for t in ORDER}
    def _check_actor(self,actor,actor_tier,actor_roles,is_administrator,new_tier,current_tier):
        if _is_dono_bosmp(actor_roles) or is_administrator or actor_tier=="dono": return
        # hierarquia: só acima do tier novo E acima do tier atual do alvo
        if RANK.get(actor_tier,0)<=RANK[new_tier] or RANK.get(actor_tier,0)<=RANK.get(current_tier,0):
            raise PermissionError("só acima, Dono Bosmp ou Administrator")
    def preview(self,actor,actor_tier,target,current_tier,new_tier,role=None,actor_roles=(),is_administrator=False):
        if current_tier not in RANK or current_tier=="dono":
            raise PermissionError("só pra quem já é staff (e nunca dono)")
        if new_tier not in ORDER: raise ValueError("tier: suporte, mod, supervisor, gerente ou adm")
        if str(actor)==str(target): raise PermissionError("não muda o próprio cargo")
        self._check_actor(actor,actor_tier,actor_roles,is_administrator,new_tier,current_tier)
        options=self.roles.get(new_tier,[])
        if not options: raise ValueError(f"sem cargo configurado pro tier {new_tier}")
        role=role or options[0]
        if role not in options: raise ValueError(f"cargo '{role}' não é do tier {new_tier}. Opções: {', '.join(options)}")
        token=f"cargo:{actor}:{target}:{int(time.time()*1000)}"
        self.db.execute("INSERT INTO pending VALUES(?,?,?,?,?,?,?)",(token,str(actor),time.time()+120,str(target),current_tier,new_tier,role))
        troca=f" (remove tier antigo {current_tier})" if current_tier!=new_tier else ""
        return {"token":token,"message":f"Dar cargo '{role}' ({new_tier}) pra {target}{troca}. 'confirma' em 2 min ou 'para'."}
    def confirm(self,actor,token,apply_roles=None,notify=None):
        r=self.db.execute("SELECT * FROM pending WHERE token=?",(token,)).fetchone()
        if not r: raise ValueError("preview não encontrado/expirado")
        if r["actor"]!=str(actor): raise PermissionError("só quem pediu confirma")
        if time.time()>r["expires"]: raise ValueError("confirmação expirou")
        self.db.execute("DELETE FROM pending WHERE token=?",(token,))
        remove=[]
        if r["current_tier"]!=r["new_tier"]:
            remove=list(self.roles.get(r["current_tier"],[]))  # tira cargos do tier antigo
        if apply_roles: apply_roles(r["target"],add=[r["role"]],remove=remove)
        self._audit(actor,"staff_cargo",r["target"],f"{r['current_tier']}->{r['new_tier']} {r['role']}")
        if notify:
            try: notify(r["target"],f"Seu cargo staff mudou: agora você é {r['new_tier']} com o cargo {r['role']} (por {actor}).")
            except Exception: pass
        return {"target":r["target"],"tier":r["new_tier"],"role":r["role"],"removed":remove}
    def cancel(self,actor,token):
        return self.db.execute("DELETE FROM pending WHERE token=? AND actor=?",(token,str(actor))).rowcount==1
