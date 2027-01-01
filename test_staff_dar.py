import os,tempfile
from staff_dar import StaffDar
d=tempfile.mkdtemp()
roles=[{"name":"Eventos","position":5},{"name":"Builder","position":6},{"name":"👑 Dono Bosmp","position":100},
       {"name":"Permissões","position":50,"sensitive":True},{"name":"ADM","position":40}]
sd=StaffDar(roles,db=os.path.join(d,"s.db")); applied=[]; notes=[]
# dar 2 cargos de uma vez pra staff, sem remover outros
p=sd.preview_dar("ger1","gerente",30,"mod1","mod",["Mod"],["Eventos","Builder"])
r=sd.confirm("ger1",p["token"],apply_roles=lambda u,add,remove:applied.append((add,remove)),notify=lambda u,t:notes.append(t))
assert r["roles"]==["Eventos","Builder"] and applied[0]==(["Eventos","Builder"],[]) and notes
# tirar
p=sd.preview_tirar("ger1","gerente",30,"mod1","mod",["Mod","Eventos"],["Eventos"])
assert sd.confirm("ger1",p["token"])["action"]=="tirar"
# recusas
for fn in [lambda: sd.preview_dar("ger1","gerente",30,"user1","membro",[],["Eventos"]),
           lambda: sd.preview_dar("mod1","mod",10,"sup1","supervisor",[],["Eventos"]),
           lambda: sd.preview_dar("ger1","gerente",30,"mod1","mod",[],["👑 Dono Bosmp"]),
           lambda: sd.preview_dar("ger1","gerente",30,"mod1","mod",[],["Permissões"]),
           lambda: sd.preview_dar("ger1","gerente",30,"mod1","mod",[],["ADM"]),
           lambda: sd.preview_dar("ger1","gerente",30,"mod1","mod",["Eventos"],["Eventos"])]:
    try: fn(); raise AssertionError()
    except (PermissionError,ValueError): pass
# Dono Bosmp pode sensível
p=sd.preview_dar("dono1","mod",10,"mod1","mod",[],["Permissões"],actor_roles=["👑 Dono Bosmp"])
assert sd.confirm("dono1",p["token"])["roles"]==["Permissões"]
print("todos os testes passaram")
