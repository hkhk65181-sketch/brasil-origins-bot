import os,tempfile
from efeitos import Effects
d=tempfile.mkdtemp(); fx=Effects(os.path.join(d,"e.db"),os.path.join(d,"fx"))
reg=[]
# Mod propõe -> pendente; Gerente aprova
p=fx.preview_install("mod1","mod","explosao","x.mp3",b"abc",3)
r=fx.confirm_install("mod1","mod",p["token"]); assert r["pending"]
fx.approve("ger1","gerente","explosao",lambda n,path,volume: reg.append((n,volume)))
assert reg==[("explosao",0.8)]
# Supervisor instala direto
p=fx.preview_install("sup1","supervisor","tambor","y.ogg",b"defg",2)
assert not fx.confirm_install("sup1","supervisor",p["token"],lambda n,path,volume: reg.append((n,volume)))["pending"]
# validações
for args in [("a","x.exe",b"z",1),("ok-nome","x.mp3",b"z"*6000000,1),("ok-nome","x.mp3",b"zz",31),("tambor","x.mp3",b"zz",1)]:
    try: fx.preview_install("sup1","supervisor",*args); raise AssertionError(args)
    except (ValueError,PermissionError): pass
# confirma só quem pediu / para cancela
p=fx.preview_install("sup2","supervisor","sino","s.wav",b"sino",1)
try: fx.confirm_install("outro","supervisor",p["token"]); raise AssertionError()
except PermissionError: pass
assert fx.cancel("sup2",p["token"])
# listar/testar/renomear/ligar/remover
assert {e["name"] for e in fx.list_effects("mod")}=={"explosao","tambor"}
assert fx.test("mod","tambor")["only_caller"]
assert fx.rename("sup1","supervisor","tambor","bateria")=="bateria"
assert fx.set_enabled("adm1","adm","bateria",False) is False
assert fx.remove("adm1","adm","bateria")=="bateria"
print("todos os testes passaram")
