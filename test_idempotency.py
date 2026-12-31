from idempotency import Dedupe, Giveaway, max_valid
d=Dedupe()
assert d.claim("msg-1") and not d.claim("msg-1") and d.claim("msg-2")
try: Giveaway("mod"); raise SystemExit("mod não cria")
except PermissionError: pass
g=Giveaway("supervisor"); g.enter("1"); g.enter("1"); g.enter("2")
assert len(g.participants)==2
g.close("supervisor")
try: g.enter("3"); raise SystemExit("não entra após fechar")
except ValueError: pass
try: g.close("supervisor"); raise SystemExit("não fecha 2x")
except ValueError: pass
assert g.draw("supervisor", lambda xs: xs[0])=="1"
try: g.draw("supervisor", lambda xs: xs[0]); raise SystemExit("não sorteia 2x")
except ValueError: pass
assert max_valid([{"id":"a","value":5},{"id":"a","value":5},{"id":"b","value":9}])==9
print("todos os testes da etapa 3 passaram")
