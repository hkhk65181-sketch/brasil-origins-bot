import os,tempfile
from staff_dar import StaffDar
d=tempfile.mkdtemp()
sd=StaffDar([{"name":"Eventos","position":5},{"name":"Permissões","position":50,"sensitive":True}],db=os.path.join(d,"s.db"))
staff=[{"user_id":"a","tier":"mod","roles":["Mod"]},
       {"user_id":"b","tier":"suporte","roles":["Suporte","Eventos"]},
       {"user_id":"c","tier":"gerente","roles":["Gerente"]},
       {"user_id":"dono","tier":"dono","roles":[]},
       {"user_id":"membro","tier":"membro","roles":[]}]
try: sd.preview_dar_todos("ger1",staff,["Eventos"]); raise AssertionError()
except PermissionError: pass
p=sd.preview_dar_todos("dono1",staff,["Eventos"],actor_roles=["👑 Dono Bosmp"])
assert p["recebe"]==["a","c"] and p["ja_tem_ou_sem"]==["b"] and p["confirma"]=="confirma"
applied=[]; notes=[]
r=sd.confirm_todos("dono1",p["token"],"confirma",apply_roles=lambda u,add,remove:applied.append((u,add)),notify=lambda u,t:notes.append(u))
assert [x[0] for x in applied]==["a","c"] and notes==["a","c"]
# desfazer só a operação
undone=[]
sd.desfazer_todos("dono1",r["op_id"],apply_roles=lambda u,add,remove:undone.append((u,remove)),actor_roles=["👑 Dono Bosmp"])
assert undone==[("a",["Eventos"]),("c",["Eventos"])]
# tirar todos + confirmação proporcional (>10 pede número)
big=[{"user_id":str(i),"tier":"mod","roles":["Mod","Eventos"]} for i in range(12)]
p=sd.preview_tirar_todos("adm1",big,["Eventos"],is_administrator=True)
assert p["confirma"]=="confirma 12"
try: sd.confirm_todos("adm1",p["token"],"confirma"); raise AssertionError()
except ValueError: pass
assert len(sd.confirm_todos("adm1",p["token"],"confirma 12")["targets"])==12
print("todos os testes passaram")
