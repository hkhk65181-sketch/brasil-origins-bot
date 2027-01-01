import os,tempfile
from strikes import Strikes, format_history, format_summary
from provas import Evidence
d=tempfile.mkdtemp(); s=Strikes(os.path.join(d,"s.db")); ev=Evidence(os.path.join(d,"p.db"))
def apply(reason):
    p=s.preview("adm1","adm","mod1","mod",reason); return s.confirm("adm1","adm",p["token"])
apply("spam no chat"); apply("faltou sem avisar")
sid=s.active("mod1")[-1]["id"]
proc=ev.process("adm1","strike",[{"filename":"p.png","data":b"x"}],ocr_image=lambda b:"que porra",save_file=lambda n,b:"provas/p.png")
ev.attach("adm1","strike",sid,proc)
h=format_history(s,"supervisor","mod1",evidence=ev)
assert "spam no chat" in h and "Brasília" in h and "adm1" in h and "ativo" in h and "provas/p.png" in h
assert "2/3" in format_summary(s,"mod1")
apply("desrespeito")  # 3º rebaixa
h=format_history(s,"adm","mod1",evidence=ev)
assert "Rebaixamento" in h and "mod->suporte" in h
assert "0 strikes" in format_summary(s,"mod1")
print("todos os testes passaram")
