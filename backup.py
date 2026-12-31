"""Etapa 2 — identidade e backup. ID sempre texto, manifesto+hash, validar na criação,
restaurar mesclando sem apagar atual, item 22 negado: sem mensagens, sem substituir,
atribuições desligadas, download só dono."""
from __future__ import annotations
import hashlib, json, time

SENSITIVE = {"administrator","manage_guild","manage_roles","ban_members","kick_members"}

def _check_id(v, field):
    if not isinstance(v, str) or not v.isdigit():
        raise ValueError(f"{field} deve ser ID texto numérico, veio {type(v).__name__}: {v!r}")

def make_backup(guild_id: str, roles: list, channels: list) -> dict:
    _check_id(guild_id, "guild_id")
    for r in roles:
        _check_id(r["id"], "role.id")
        if not isinstance(r.get("permissions","0"), str):
            raise ValueError("permissions deve ser texto")
    for c in channels:
        _check_id(c["id"], "channel.id")
        if c.get("category_id"): _check_id(c["category_id"], "category_id")
    body = {"version":2,"guild_id":guild_id,"created_at":int(time.time()),
            "roles":roles,"channels":channels}
    raw = json.dumps(body, sort_keys=True, ensure_ascii=False)
    body["manifest"] = {"roles":len(roles),"channels":len(channels),
                        "sha256":hashlib.sha256(raw.encode()).hexdigest()}
    validate_backup(body)
    return body

def validate_backup(b: dict) -> bool:
    if b.get("version") != 2: raise ValueError("versão de backup não suportada")
    _check_id(b["guild_id"], "guild_id")
    if "messages" in b: raise ValueError("backup com mensagens é proibido (item 22)")
    for r in b["roles"]: _check_id(r["id"],"role.id")
    for c in b["channels"]: _check_id(c["id"],"channel.id")
    m = b.get("manifest") or {}
    if m.get("roles") != len(b["roles"]) or m.get("channels") != len(b["channels"]):
        raise ValueError("manifesto não bate com conteúdo")
    body = {k:v for k,v in b.items() if k != "manifest"}
    raw = json.dumps(body, sort_keys=True, ensure_ascii=False)
    if hashlib.sha256(raw.encode()).hexdigest() != m.get("sha256"):
        raise ValueError("hash do backup não confere")
    return True

def restore_preview(backup: dict, current_roles: list, current_channels: list) -> dict:
    validate_backup(backup)
    cur_r = {r["id"]:r for r in current_roles}
    cur_c = {c["id"]:c for c in current_channels}
    create_r = [r for r in backup["roles"] if r["id"] not in cur_r]
    create_c = [c for c in backup["channels"] if c["id"] not in cur_c]
    extras = [r for r in current_roles if r["id"] not in {x["id"] for x in backup["roles"]}]
    applied = len(create_r) + len(create_c)
    return {"create_roles":create_r,"create_channels":create_c,
            "keep_current":len(cur_r)+len(cur_c),"extras_kept":extras,
            "applied":applied,"is_error": applied==0 and bool(backup["roles"] or backup["channels"]) and not (cur_r or cur_c)}

def can_download(tier: str) -> bool:
    return tier == "dono"
