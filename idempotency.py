"""Etapa 3 — idempotência e estados: resposta/formulário/máximos/sorteio."""
from __future__ import annotations
import time, secrets

class Dedupe:
    def __init__(self, ttl=3600):
        self.ttl=ttl; self.seen={}
    def claim(self, key: str) -> bool:
        now=time.time()
        self.seen={k:v for k,v in self.seen.items() if now-v<self.ttl}
        if key in self.seen: return False
        self.seen[key]=now; return True
    def new_form_token(self) -> str:
        return secrets.token_urlsafe(18)

class Giveaway:
    STATES=("aberto","encerrado","sorteado")
    def __init__(self, creator_tier):
        if creator_tier not in {"supervisor","gerente","adm","dono"}:
            raise PermissionError("giveaway só supervisor pra cima")
        self.state="aberto"; self.participants=set(); self.winner=None; self.history=[]
    def enter(self, user_id: str):
        if self.state!="aberto": raise ValueError("sorteio não está aberto")
        self.participants.add(str(user_id))
    def close(self, tier):
        if tier not in {"supervisor","gerente","adm","dono"}: raise PermissionError("sem tier")
        if self.state!="aberto": raise ValueError("já encerrado")
        self.state="encerrado"; self.frozen=sorted(self.participants)
    def draw(self, tier, pick):
        if tier not in {"supervisor","gerente","adm","dono"}: raise PermissionError("sem tier")
        if self.state!="encerrado": raise ValueError("encerre antes de sortear")
        if not self.frozen: raise ValueError("sem participantes")
        self.winner=pick(self.frozen); self.state="sorteado"
        self.history.append({"winner":self.winner,"participants":list(self.frozen)})
        return self.winner
    def redraw(self, tier, pick, reason, approved_by_tier):
        if not reason or approved_by_tier not in {"gerente","adm","dono"}:
            raise PermissionError("re-sorteio exige motivo e aprovação")
        if self.state!="sorteado": raise ValueError("nada sorteado ainda")
        self.state="encerrado"; return self.draw(tier,pick)

def max_valid(records):
    uniq={r["id"]:r["value"] for r in records}
    return max(uniq.values()) if uniq else None
