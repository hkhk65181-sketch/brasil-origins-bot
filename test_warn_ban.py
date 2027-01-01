import os,tempfile,time
from warn_ban import Moderation
d=tempfile.mkdtemp(); m=Moderation(os.path.join(d,"m.db")); notes=[]; bans=[]; unbans=[]
def warn(a,at,t,tt,r):
    m.last.clear(); p=m.preview_warn(a,at,t,tt,r); return m.confirm_warn(a,at,p["token"],notify=lambda u,x:notes.append(x))
assert warn("mod1","mod","user1","membro","spam no chat")["warns"]==1
warn("mod1","mod","user1","membro","flood de novo"); assert warn("sup1","supervisor","user1","membro","terceira vez")["alert_staff"]
wid=m.active_warns("user1")[0]["id"]; assert m.remove_warn("adm1","adm",wid)==wid
for args in [("mod1","mod","mod2","mod","motivo ok"),("adm1","adm","dono1","dono","motivo ok"),("mod1","mod","user2","membro","")]:
    try: m.preview_warn(*args); raise AssertionError(args)
    except (PermissionError,ValueError): pass
# ban temporário + permanente só Gerente+
m.last.clear(); p=m.preview_ban("sup1","supervisor","user9","membro","cheat no jogo","7d"); m.last.clear()
assert m.confirm_ban("sup1","supervisor",p["token"],ban_user=lambda u,r:bans.append(u),notify=lambda u,x:notes.append(x))["duration"]=="7d"
m.last.clear()
try: m.preview_ban("sup1","supervisor","user8","membro","motivo grave","permanente"); raise AssertionError()
except PermissionError: pass
assert m.list_bans("mod")[0]["target"]=="user9"
assert m.unban("adm1","adm","user9",unban_user=lambda u:unbans.append(u))=="user9" and unbans==["user9"]
# vencimento automático
m.last.clear(); p=m.preview_ban("ger1","gerente","user7","membro","motivo grave","1h"); m.last.clear(); m.confirm_ban("ger1","gerente",p["token"])
m.db.execute("UPDATE bans SET expires=? WHERE target='user7'",(time.time()-1,))
assert [b["target"] for b in m.due_unbans()]==["user7"] and m.active_ban("user7") is None
print("todos os testes passaram")
