from gate import Gate, Intent
g = Gate(ttl_seconds=120)
def T(id,tier=None,sensitive=False): return {"id":id,"tier":tier,"sensitive":sensitive}
r=g.authorize(Intent("1","adm","tema",[T("c1")],explicit=False,origin="mencao"))
assert not r["ok"], r
i=Intent("1","adm","tema",[T("c1"),T("c2")],payload={"tema":"natalino"})
r=g.authorize(i); assert r["ok"] and r["needs_confirmation"]
assert not g.confirm(r["token"],"2",r["preview"]["hash"])["ok"]
assert not g.confirm(r["token"],"1","hash-errado")["ok"]
assert g.confirm(r["token"],"1",r["preview"]["hash"])["ok"]
assert not g.confirm(r["token"],"1",r["preview"]["hash"])["ok"]
r=g.authorize(Intent("1","mod","promover",[T("2","supervisor")])); assert not r["ok"]
r=g.authorize(Intent("1","adm","promover",[T("1","adm")])); assert not r["ok"]
r=g.authorize(Intent("1","adm","promover",[T("2","gerente")])); assert r["ok"]
r=g.authorize(Intent("1","dono","promover",[T("2","dono")])); assert not r["ok"]
r=g.authorize(Intent("1","adm","cargo_massa",[T("2","mod"),T("3","mod",sensitive=True),T("4","adm")]))
assert r["ok"] and len(r["preview"]["allowed"])==1 and len(r["preview"]["denied"])==2, r
assert not g.authorize(Intent("1","mod","giveaway_criar",[]))["ok"]
assert g.authorize(Intent("1","supervisor","giveaway_criar",[]))["ok"]
i=Intent("1","adm","apagar_chats",[T("c1"),T("c2")]); r=g.authorize(i)
assert g.cancel(r["token"],"1")["ok"]
assert not g.confirm(r["token"],"1",r["preview"]["hash"])["ok"]
g2=Gate(ttl_seconds=-1); i=Intent("1","adm","tema",[T("c1")]); r=g2.authorize(i)
assert not g2.confirm(r["token"],"1",r["preview"]["hash"])["ok"]
print("todos os testes da etapa 1 passaram")
