import os,tempfile
from provas import Evidence, find_bad
assert find_bad("que porra é essa") and not find_bad("boa noite pessoal")
d=tempfile.mkdtemp(); ev=Evidence(os.path.join(d,"p.db"))
texts=[b"img1",b"img2",b"img3"]
ocr=lambda data:{b"img1":"jogador: vai se foder porra",b"img2":"",b"img3":"gg wp"}[data]
proc=ev.process("mod1","warn",[{"filename":f"p{i}.png","data":t} for i,t in enumerate(texts,1)],
                ocr_image=ocr,save_file=lambda n,data:f"provas/{n}")
assert len(proc["prints"])==3 and proc["prints"][0]["bad_words"] and not proc["prints"][1]["readable"]
assert "não consegui ler" in proc["summary"]  # não inventa
prev=ev.preview_text("palavrão no chat",proc); assert "Print 1" in prev and "confirma" in prev
assert ev.attach("mod1","warn","42",proc)==3 and len(ev.list_evidence("warn","42"))==3
assert "3 print(s)" in ev.reason_with_evidence("palavrão no chat",proc)
try: ev.process("mod1","ban",[{"filename":"x.exe","data":b"z"}]); raise AssertionError()
except ValueError: pass
try: ev.process("mod1","ban",[{"filename":f"p{i}.png","data":b"z"} for i in range(6)]); raise AssertionError()
except ValueError: pass
print("todos os testes passaram")
