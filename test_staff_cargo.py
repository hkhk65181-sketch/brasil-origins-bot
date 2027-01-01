import os,tempfile
from staff_cargo import StaffCargo
d=tempfile.mkdtemp()
sc=StaffCargo({"suporte":["Suporte"],"mod":["Mod","Mod Eventos"],"supervisor":["Supervisor"],"gerente":["Gerente"],"adm":["ADM"]},
              db=os.path.join(d,"s.db"))
applied=[]; notes=[]
# Gerente promove Mod -> Supervisor (acima dos dois)
p=sc.preview("ger1","gerente","mod1","mod","supervisor")
r=sc.confirm("ger1",p["token"],apply_roles=lambda u,add,remove:applied.append((u,add,remove)),notify=lambda u,t:notes.append(t))
assert r["role"]=="Supervisor" and applied[0][2]==["Mod","Mod Eventos"] and notes
# cargo específico do tier
p=sc.preview("adm1","adm","sup1","suporte","mod",role="Mod Eventos"); assert sc.confirm("adm1",p["token"])["role"]=="Mod Eventos"
# Dono Bosmp / Administrator podem mesmo sem tier alto
p=sc.preview("dono1","mod","ger9","gerente","adm",actor_roles=["👑 Dono Bosmp"]); assert sc.confirm("dono1",p["token"])["tier"]=="adm"
# recusas: não-staff, dono, igual/maior, cargo de outro tier, si mesmo
for args in [("adm1","adm","user1","membro","mod"),("adm1","adm","dono1","dono","adm"),
             ("mod1","mod","sup1","suporte","supervisor"),("adm1","adm","sup1","suporte","mod"),
             ("adm1","adm","adm1","adm","mod")]:
    try:
        kw={"role":"ADM"} if args[2]=="sup1" and args[4]=="mod" else {}
        sc.preview(*args,**kw); raise AssertionError(args)
    except (PermissionError,ValueError): pass
assert sc.list_roles()["mod"]==["Mod","Mod Eventos"]
print("todos os testes passaram")
