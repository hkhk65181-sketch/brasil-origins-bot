import os,tempfile
from formularios import Forms
d=tempfile.mkdtemp(); fm=Forms(os.path.join(d,"f.db"))
chans={}; posts=[]; deleted=[]; notes=[]
def ensure(key):
    chans.setdefault(key,f"chan-{key}"); return chans[key]
def post(cid,emb): posts.append((cid,emb)); return f"msg{len(posts)}"
f=fm.submit("u1",{"idade":15},score=8,ensure_channel=ensure,post=post)
f2=fm.submit("u1",{"idade":16},score=9,ensure_channel=ensure,post=post)  # reenvio não duplica
assert f["id"]==f2["id"] and len(fm.list_forms("pendente"))==1
try: fm.decide("mod1","mod",f["id"],True); raise AssertionError()
except PermissionError: pass
r=fm.decide("adm1","adm",f["id"],True,reason="boa nota",ensure_channel=ensure,post=post,
            delete=lambda c,m:deleted.append((c,m)),notify=lambda u,t:notes.append(t))
assert r["status"]=="aceito" and r["channel_key"]=="aceitos" and deleted and "aceito" in notes[0]
try: fm.decide("adm1","adm",f["id"],False); raise AssertionError()
except ValueError: pass
g=fm.submit("u2",{"idade":12},score=4,ensure_channel=ensure,post=post)
r=fm.decide("dono1","dono",g["id"],False,reason="nota baixa",ensure_channel=ensure,post=post,delete=lambda c,m:None)
assert r["status"]=="negado" and r["channel_key"]=="negados"
assert chans=={"pendentes":"chan-pendentes","aceitos":"chan-aceitos","negados":"chan-negados"}  # 1 chat cada
assert [h["action"] for h in fm.history(f["id"])]==["submit","resubmit","aceito"]
print("todos os testes passaram")
