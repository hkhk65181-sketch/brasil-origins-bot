import os,tempfile,time
from pv_mute import Mutes, send_pv, pv_text
# texto do PV completo
t=pv_text("ban","cheat","adm1",duration="7d")
assert "Brasil Origins" in t and "cheat" in t and "adm1" in t and "7d" in t and "recorrer" in t
# PV fechado não trava
aud=[]
def closed(u,x): raise Exception("DM fechada")
assert send_pv(closed,"u1","warn","spam","mod1",audit=lambda a,t,d:aud.append(a)) is False and aud==["pv_failed"]
d=tempfile.mkdtemp(); m=Mutes(os.path.join(d,"m.db")); notes=[]; muted=[]
p=m.preview("mod1","mod","user1","membro","flood no chat","1h")
r=m.confirm("mod1","mod",p["token"],mute_user=lambda u,s,r:muted.append((u,s)),notify=lambda u,x:notes.append(x))
assert r["pv_ok"] and muted==[("user1",3600)] and "mutado" in notes[0]
assert m.list_mutes("mod")[0]["target"]=="user1"
# mute com PV fechado aplica mesmo assim
p=m.preview("mod1","mod","user2","membro","flood no chat","10m")
r=m.confirm("mod1","mod",p["token"],notify=closed); assert r["pv_ok"] is False and m.active_mute("user2")
for args in [("mod1","mod","mod2","mod","motivo ok"),("adm1","adm","dono1","dono","motivo ok"),("mod1","mod","user3","membro","")]:
    try: m.preview(*args); raise AssertionError(args)
    except (PermissionError,ValueError): pass
assert m.unmute("adm1","adm","user1")=="user1"
m.db.execute("UPDATE mutes SET expires=? WHERE target='user2'",(time.time()-1,))
assert [x["target"] for x in m.due_unmutes()]==["user2"]
print("todos os testes passaram")
