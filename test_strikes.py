import os,tempfile
from strikes import Strikes
d=tempfile.mkdtemp(); s=Strikes(os.path.join(d,"s.db"))
dem=[]; notes=[]
def apply(actor,at,target,tt,reason):
    p=s.preview(actor,at,target,tt,reason)
    return s.confirm(actor,at,p["token"],demote=lambda u,a,b: dem.append((u,a,b)),notify=lambda u,t: notes.append((u,t)))
assert apply("adm1","adm","mod1","mod","spam no chat")["strikes"]==1
assert apply("sup1","supervisor","mod1","mod","faltou sem avisar")["strikes"]==2
r=apply("ger1","gerente","mod1","mod","desrespeito")  # 3º rebaixa mod->suporte
assert r["demoted_to"]=="suporte" and dem==[("mod1","mod","suporte")] and len(notes)==3
assert s.active("mod1")==[]  # contagem recomeça, histórico fica
assert len(s.history("supervisor","mod1"))==3
# proibições
for args in [("mod1","mod","mod2","mod","motivo ok"),("adm1","adm","dono1","dono","motivo ok"),
             ("adm1","adm","adm1","adm","motivo ok"),("adm1","adm","mod2","mod","")]:
    try: s.preview(*args); raise AssertionError(args)
    except (PermissionError,ValueError): pass
# remover strike só acima/ADM
apply("adm1","adm","sup9","supervisor","erro grave")
sid=s.active("sup9")[0]["id"]
try: s.remove_strike("mod1","mod",sid); raise AssertionError()
except PermissionError: pass
assert s.remove_strike("adm1","adm",sid)==sid and s.active("sup9")==[]
# suporte com 3 perde staff
for i in range(3): r=apply("adm1","adm","suporte1","suporte",f"motivo {i} ok")
assert dem[-1]==("suporte1","suporte",None)
print("todos os testes passaram")
