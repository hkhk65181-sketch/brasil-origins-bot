from etapas import diff_items, Counter, tier_from_roles, LoginGuard, backoff_delay, CircuitBreaker, voice_result
a=[{"id":"1","name":"Mod","permissions":8,"color":None,"position":3,"members":10}]
b=[{"id":"1","name":"Mod","permissions":"8","color":0,"position":9,"members":99}]
assert diff_items(a,b)["total"]==0
b[0]["name"]="Moderador"; assert diff_items(a,b)["total"]==1
c=Counter(); assert c.view()["stale"]; c.set(42); assert not c.view()["stale"]
assert tier_from_roles(["10","20"],{"10":"mod","20":"adm"})=="adm"
assert tier_from_roles(["99"],{"10":"mod"}) is None
g=LoginGuard(max_tries=2)
g.fail("u"); g.fail("u"); assert not g.allow("u"); g.success("u"); assert g.allow("u")
assert backoff_delay(1)==2 and backoff_delay(9)==60 and backoff_delay(1,retry_after=30)==30
cb=CircuitBreaker(threshold=2,cooldown=60); cb.fail(); cb.fail(); assert not cb.allow()
assert voice_result(False)["fallback_silencioso"] is False
print("todos os testes das etapas 4-7 passaram")
