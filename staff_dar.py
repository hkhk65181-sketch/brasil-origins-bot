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
        CREATE TABLE IF NOT EXISTS pending(token TEXT PRIMARY KEY,actor TEXT,expires REAL,action TEXT,target TEXT,roles TEXT);
        CREATE TABLE IF NOT EXISTS mass_pending(token TEXT PRIMARY KEY,actor TEXT,expires REAL,action TEXT,roles TEXT,targets TEXT);
        CREATE TABLE IF NOT EXISTS mass_ops(id INTEGER PRIMARY KEY,actor TEXT,action TEXT,roles TEXT,targets TEXT,created REAL,undone INT DEFAULT 0);""")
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
        n=self.db.execute("DELETE FROM pending WHERE token=? AND actor=?",(token,str(actor))).rowcount
        n+=self.db.execute("DELETE FROM mass_pending WHERE token=? AND actor=?",(token,str(actor))).rowcount
        return n>=1

# --- massa: staff dar/tirar todos Cargo (só equipe staff) ---
def _mass_preview(self,action,actor,staff,role_names,actor_roles,is_administrator):
    """staff: [{user_id,tier,roles}] equipe atual. Só Dono Bosmp/Administrator."""
    if not (_dono_bosmp(actor_roles) or is_administrator):
        raise PermissionError("massa só Dono Bosmp ou Administrator")
    if not role_names: raise ValueError("informe pelo menos um cargo")
    for name in role_names:
        r=self.roles.get(name)
        if not r: raise ValueError(f"cargo '{name}' não existe")
        if "dono" in name.lower() and "bosmp" in name.lower(): raise PermissionError("cargo dono nunca")
    recebe=[]; ja_tem=[]; sem=[]
    for m in staff:
        if m.get("tier") not in RANK or m.get("tier")=="dono": continue
        atuais=m.get("roles") or []
        if action=="dar":
            # recebe quem ainda não tem TODOS; já tem = tem todos
            (ja_tem if all(n in atuais for n in role_names) else recebe).append(m["user_id"])
        else:
            # perde quem tem ALGUM dos cargos; sem = não tem nenhum
            (recebe if any(n in atuais for n in role_names) else sem).append(m["user_id"])
    token=f"massa:{action}:{actor}:{int(time.time()*1000)}"
    self.db.execute("INSERT INTO mass_pending VALUES(?,?,?,?,?,?)",
                    (token,str(actor),time.time()+300,action,json.dumps(role_names),json.dumps(recebe)))
    n=len(recebe)
    confirma="confirma" if n<=10 else f"confirma {n}"  # confirmação proporcional
    return {"token":token,"recebe":recebe,"ja_tem_ou_sem":ja_tem or sem,"confirma":confirma,
            "message":f"{'Dar' if action=='dar' else 'Tirar'} {', '.join(role_names)} de {n} staff: {', '.join(map(str,recebe)) or 'ninguém'}. "
                      f"Já {'tem' if action=='dar' else 'não tem'}: {', '.join(map(str,ja_tem or sem)) or 'ninguém'}. "
                      f"Responda '{confirma}' em 5 min ou 'para'."}
def preview_dar_todos(self,actor,staff,role_names,actor_roles=(),is_administrator=False):
    return _mass_preview(self,"dar",actor,staff,role_names,actor_roles,is_administrator)
def preview_tirar_todos(self,actor,staff,role_names,actor_roles=(),is_administrator=False):
    return _mass_preview(self,"tirar",actor,staff,role_names,actor_roles,is_administrator)
def confirm_todos(self,actor,token,confirm_text,apply_roles=None,notify=None,done_targets=None):
    r=self.db.execute("SELECT * FROM mass_pending WHERE token=?",(token,)).fetchone()
    if not r: raise ValueError("preview não encontrado/expirado")
    if r["actor"]!=str(actor): raise PermissionError("só quem pediu confirma")
    if time.time()>r["expires"]: raise ValueError("confirmação expirou")
    targets=json.loads(r["targets"]); names=json.loads(r["roles"])
    expected="confirma" if len(targets)<=10 else f"confirma {len(targets)}"
    if confirm_text.strip().lower()!=expected:
        raise ValueError(f"confirmação proporcional: responda '{expected}'")
    self.db.execute("DELETE FROM mass_pending WHERE token=?",(token,))
    # done_targets: quem o Discord realmente mexeu (bot revalida);
    # sem ele, aplica em todos do preview via callback.
    done=list(done_targets) if done_targets is not None else []
    if done_targets is None:
        for u in targets:
            if apply_roles:
                apply_roles(u,add=names if r["action"]=="dar" else [],remove=names if r["action"]=="tirar" else [])
            done.append(u)
            if notify:
                try: notify(u,f"Você {'recebeu' if r['action']=='dar' else 'perdeu'} o(s) cargo(s): {', '.join(names)} (por {actor}, pra toda a staff).")
                except Exception: pass
    self._audit(actor,f"staff_{r['action']}_todos",",".join(map(str,done)),", ".join(names))
    # guarda operação pra desfazer (só o que esta operação mexeu)
    cur=self.db.execute("INSERT INTO mass_ops(actor,action,roles,targets,created) VALUES(?,?,?,?,?)",
                        (str(actor),r["action"],json.dumps(names),json.dumps(done),time.time()))
    return {"op_id":cur.lastrowid,"action":r["action"],"roles":names,"targets":done}
def get_op_todos(self,op_id):
    r=self.db.execute("SELECT * FROM mass_ops WHERE id=? AND undone=0",(op_id,)).fetchone()
    if not r: return None
    return {"op_id":r["id"],"actor":r["actor"],"action":r["action"],
            "roles":json.loads(r["roles"]),"targets":json.loads(r["targets"]),
            "created":r["created"]}
def desfazer_todos(self,actor,op_id,apply_roles=None,actor_roles=(),is_administrator=False,done_targets=None):
    if not (_dono_bosmp(actor_roles) or is_administrator):
        raise PermissionError("desfazer massa só Dono Bosmp ou Administrator")
    r=self.db.execute("SELECT * FROM mass_ops WHERE id=? AND undone=0",(op_id,)).fetchone()
    if not r: raise ValueError("operação não encontrada/já desfeita")
    names=json.loads(r["roles"]); targets=json.loads(r["targets"])
    done=list(done_targets) if done_targets is not None else list(targets)
    if done_targets is None:
        for u in targets:
            if apply_roles:  # inverso, só nos alvos da operação
                apply_roles(u,add=names if r["action"]=="tirar" else [],remove=names if r["action"]=="dar" else [])
    self.db.execute("UPDATE mass_ops SET undone=1 WHERE id=?",(op_id,))
    self._audit(actor,"staff_desfazer_todos",",".join(map(str,done)),", ".join(names))
    return {"op_id":op_id,"targets":done,"roles":names}
StaffDar.preview_dar_todos=preview_dar_todos
StaffDar.preview_tirar_todos=preview_tirar_todos
StaffDar.confirm_todos=confirm_todos
StaffDar.get_op_todos=get_op_todos
StaffDar.desfazer_todos=desfazer_todos
