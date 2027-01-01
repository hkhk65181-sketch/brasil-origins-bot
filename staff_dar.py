"""staff dar/tirar: qualquer cargo específico (NÃO tier staff) só pra quem já é staff.
Mais de um cargo, sem remover os outros. O 'staff cargo' de tier continua separado.
Integração: all_roles=[{name,position,sensitive}] do servidor; apply_roles(user,add,remove); notify."""
from __future__ import annotations
import json, sqlite3, time
RANK={"suporte":1,"mod":2,"supervisor":3,"gerente":4,"adm":5,"dono":99}
def _dono_bosmp(roles): return any("dono" in str(r).lower() and "bosmp" in str(r).lower() for r in roles or ())
class StaffDar:
    def __init__(self,all_roles,db="staff_dar.sqlite3"):
        self.roles={r["name"]:r for r in all_roles}
        self.db=sqlite3.connect(db,isolation_level=None); self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ts REAL,actor TEXT,action TEXT,target TEXT,detail TEXT);
        CREATE TABLE IF NOT EXISTS pending(token TEXT PRIMARY KEY,actor TEXT,expires REAL,action TEXT,target TEXT,roles TEXT);""")
    def _audit(self,a,act,t,d=""): self.db.execute("INSERT INTO audit(ts,actor,action,target,detail) VALUES(?,?,?,?,?)",(time.time(),str(a),act,str(t),d))
    def _preview(self,action,actor,actor_tier,actor_position,target,target_tier,target_roles,role_names,actor_roles,is_administrator):
        if target_tier not in RANK or target_tier=="dono":
            raise PermissionError("só pra quem já é staff (e nunca dono)")
        if str(actor)==str(target): raise PermissionError("não muda o próprio cargo")
        if not role_names: raise ValueError("informe pelo menos um cargo")
        privileged=_dono_bosmp(actor_roles) or is_administrator or actor_tier=="dono"
        if not privileged and RANK.get(actor_tier,0)<=RANK[target_tier]:
            raise PermissionError("só acima, Dono Bosmp ou Administrator")
        for name in role_names:
            r=self.roles.get(name)
            if not r: raise ValueError(f"cargo '{name}' não existe")
            if "dono" in name.lower() and "bosmp" in name.lower(): raise PermissionError("cargo dono nunca")
            if r.get("sensitive") and not privileged:
                raise PermissionError(f"cargo sensível '{name}' só Dono Bosmp/Administrator")
            if not privileged and r.get("position",0)>=actor_position:
                raise PermissionError(f"cargo '{name}' igual/maior que o seu")
            if action=="dar" and name in (target_roles or []): raise ValueError(f"já tem o cargo '{name}'")
            if action=="tirar" and name not in (target_roles or []): raise ValueError(f"não tem o cargo '{name}'")
        token=f"{action}:{actor}:{target}:{int(time.time()*1000)}"
        self.db.execute("INSERT INTO pending VALUES(?,?,?,?,?,?)",(token,str(actor),time.time()+120,action,str(target),json.dumps(role_names)))
        verb="Dar" if action=="dar" else "Tirar"
        return {"token":token,"message":f"{verb} {', '.join(role_names)} {'pra' if action=='dar' else 'de'} {target} (outros cargos ficam). 'confirma' em 2 min ou 'para'."}
    def preview_dar(self,actor,actor_tier,actor_position,target,target_tier,target_roles,role_names,actor_roles=(),is_administrator=False):
        return self._preview("dar",actor,actor_tier,actor_position,target,target_tier,target_roles,role_names,actor_roles,is_administrator)
    def preview_tirar(self,actor,actor_tier,actor_position,target,target_tier,target_roles,role_names,actor_roles=(),is_administrator=False):
        return self._preview("tirar",actor,actor_tier,actor_position,target,target_tier,target_roles,role_names,actor_roles,is_administrator)
    def confirm(self,actor,token,apply_roles=None,notify=None):
        r=self.db.execute("SELECT * FROM pending WHERE token=?",(token,)).fetchone()
        if not r: raise ValueError("preview não encontrado/expirado")
        if r["actor"]!=str(actor): raise PermissionError("só quem pediu confirma")
        if time.time()>r["expires"]: raise ValueError("confirmação expirou")
        self.db.execute("DELETE FROM pending WHERE token=?",(token,))
        names=json.loads(r["roles"]) if r["roles"].startswith("[") else r["roles"].split(",")
        if apply_roles:
            apply_roles(r["target"],add=names if r["action"]=="dar" else [],
                        remove=names if r["action"]=="tirar" else [])
        self._audit(actor,f"staff_{r['action']}",r["target"],", ".join(names))
        if notify:
            try: notify(r["target"],f"Você {'recebeu' if r['action']=='dar' else 'perdeu'} o(s) cargo(s): {', '.join(names)} (por {actor}).")
            except Exception: pass
        return {"target":r["target"],"action":r["action"],"roles":names}
    def cancel(self,actor,token):
        return self.db.execute("DELETE FROM pending WHERE token=? AND actor=?",(token,str(actor))).rowcount==1
