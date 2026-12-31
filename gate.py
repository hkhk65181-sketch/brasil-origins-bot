"""Porta única de execução + hierarquia — referência implementável (Ultron).
Sem dependência externa. O bot local adapta: origem (slash/menção/painel/formulário)
monta Intent, chama Gate.authorize() -> preview, Gate.confirm() -> executa 1x.
"""
from __future__ import annotations
import hashlib, json, secrets, time
from dataclasses import dataclass, field

TIERS = {"suporte":1,"mod":2,"supervisor":3,"gerente":4,"adm":5,"dono":6}
DESTRUCTIVE = {"apagar_chats","apagar_cargos","cargo_massa","tema","restaurar_backup",
               "copiar_servidor","promover","rebaixar","giveaway_encerrar"}
SENSITIVE_PERMS = {"administrator","manage_guild","manage_roles","ban_members","kick_members"}

@dataclass
class Intent:
    actor_id: str
    actor_tier: str
    action: str
    targets: list
    payload: dict = field(default_factory=dict)
    explicit: bool = True
    origin: str = "slash"
    def preview_hash(self) -> str:
        raw = json.dumps({"a":self.actor_id,"act":self.action,"t":self.targets,
                          "p":self.payload}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()

class Gate:
    def __init__(self, ttl_seconds: int = 120):
        self.ttl = ttl_seconds
        self.pending: dict[str, dict] = {}
        self.audit: list[dict] = []
    def _log(self, intent, result, reason=""):
        self.audit.append({"ts":time.time(),"actor":intent.actor_id,"tier":intent.actor_tier,
            "action":intent.action,"origin":intent.origin,"result":result,"reason":reason,
            "targets":[t.get("id") for t in intent.targets]})
    def authorize(self, intent) -> dict:
        if not intent.explicit:
            self._log(intent,"recusado","sem_intencao_explicita")
            return {"ok":False,"reason":"sem_intencao_explicita"}
        actor = TIERS.get(intent.actor_tier, 0)
        if actor == 0:
            self._log(intent,"recusado","sem_tier")
            return {"ok":False,"reason":"sem_tier"}
        denied, allowed = [], []
        mass = len(intent.targets) > 1 or intent.action in {"cargo_massa","apagar_chats","apagar_cargos","tema"}
        for t in intent.targets:
            tt = TIERS.get(t.get("tier") or "", 0)
            if t.get("id") == intent.actor_id and intent.action in {"promover","rebaixar"}:
                denied.append({**t,"motivo":"proprio_cargo"}); continue
            if tt >= actor:
                denied.append({**t,"motivo":"igual_ou_maior"}); continue
            if mass and t.get("sensitive"):
                denied.append({**t,"motivo":"sensivel_em_massa"}); continue
            allowed.append(t)
        if intent.action == "giveaway_criar" and actor < TIERS["supervisor"]:
            self._log(intent,"recusado","giveaway_abaixo_supervisor")
            return {"ok":False,"reason":"giveaway_abaixo_supervisor","denied":denied}
        if not allowed and intent.targets:
            self._log(intent,"recusado","todos_barrados")
            return {"ok":False,"reason":"todos_barrados","denied":denied}
        preview = {"action":intent.action,"allowed":allowed,"denied":denied,
                   "hash":intent.preview_hash()}
        if intent.action in DESTRUCTIVE or mass:
            token = secrets.token_urlsafe(24)
            self.pending[token] = {"actor":intent.actor_id,"hash":preview["hash"],
                "action":intent.action,"allowed":allowed,"expires":time.time()+self.ttl,
                "used":False}
            self._log(intent,"previa","aguardando_confirmacao")
            return {"ok":True,"needs_confirmation":True,"token":token,"preview":preview}
        self._log(intent,"autorizado","sem_confirmacao")
        return {"ok":True,"needs_confirmation":False,"preview":preview}
    def confirm(self, token, actor_id, current_hash) -> dict:
        rec = self.pending.get(token)
        if not rec: return {"ok":False,"reason":"token_invalido"}
        if rec["used"]: return {"ok":False,"reason":"token_ja_usado"}
        if time.time() > rec["expires"]:
            rec["used"] = True; return {"ok":False,"reason":"token_expirado"}
        if rec["actor"] != actor_id: return {"ok":False,"reason":"outro_ator"}
        if rec["hash"] != current_hash: return {"ok":False,"reason":"previa_mudou"}
        rec["used"] = True
        return {"ok":True,"action":rec["action"],"allowed":rec["allowed"]}
    def cancel(self, token, actor_id) -> dict:
        rec = self.pending.get(token)
        if rec and rec["actor"] == actor_id:
            rec["used"] = True
            return {"ok":True,"cancelled":True}
        return {"ok":False,"reason":"token_invalido_ou_outro_ator"}
