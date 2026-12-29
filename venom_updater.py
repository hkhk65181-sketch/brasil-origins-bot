"""Atualização automática leve da base wiki/valores.

Checagem periódica (padrão 6h) na API pública MediaWiki da Fandom:
- recentchanges das páginas-chave e da página de códigos;
- última revisão conhecida guardada em arquivo de estado (cache);
- backoff exponencial em erro, sem martelar a API;
- resumo curto próprio + link da fonte, nunca texto em massa;
- base local atualizada em memória/arquivo, sem restart do bot.
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://blox-fruits.fandom.com/api.php"
KEY_PAGES = ["Blox_Fruits_Wiki", "Codes", "Fruits", "Updates"]
USER_AGENT = "VenomUltronBlox/1.0 (atualizacao leve da base wiki; contato via dono do bot)"


def api_get(params: dict, timeout: int = 20) -> dict:
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json"})
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def fetch_recent_changes(limit: int = 50) -> list[dict]:
    data = api_get({
        "action": "query", "list": "recentchanges",
        "rctitle": "|".join(KEY_PAGES), "rcprop": "title|timestamp|ids",
        "rclimit": str(limit), "rctype": "edit|new",
    })
    return data.get("query", {}).get("recentchanges", [])


def fetch_extract(title: str) -> str | None:
    data = api_get({
        "action": "query", "prop": "extracts", "exintro": "1",
        "explaintext": "1", "titles": title,
    })
    for page in data.get("query", {}).get("pages", {}).values():
        extract = (page.get("extract") or "").strip()
        if extract:
            return extract
    return None


def shorten(text: str, limit: int = 320) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(". ", 1)[0]
    return (cut + ".") if cut else text[:limit] + "…"


_CODE_RE = re.compile(r"\b[A-Z0-9][A-Z0-9_]{4,30}\b")


def extract_codes(text: str) -> list[str]:
    """Extrai candidatos a código de um texto da página de códigos."""
    found = []
    for match in _CODE_RE.findall(text or ""):
        if match in {"BLOX", "FRUITS", "WIKI", "CODES", "UPDATE"}:
            continue
        if match not in found:
            found.append(match)
    return found[:60]


class WikiUpdater:
    def __init__(self, wiki_path: str | Path, state_path: str | Path,
                 interval_hours: float = 6.0):
        self.wiki_path = Path(wiki_path)
        self.state_path = Path(state_path)
        self.interval = interval_hours * 3600
        self.state = self._load_state()

    def _load_state(self) -> dict:
        if self.state_path.exists():
            try:
                return json.loads(self.state_path.read_text(encoding="utf-8"))
            except ValueError:
                pass
        return {"last_check": 0, "last_revid": 0, "failures": 0, "codes": []}

    def _save_state(self):
        self.state_path.write_text(
            json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")

    def due(self, now: float | None = None) -> bool:
        now = now or time.time()
        backoff = min(3600, 60 * (2 ** min(self.state.get("failures", 0), 6)))
        wait = self.interval if not self.state.get("failures") else backoff
        return now - self.state.get("last_check", 0) >= wait

    def detect_changes(self, changes: list[dict]) -> list[dict]:
        last = self.state.get("last_revid", 0)
        return [c for c in changes if int(c.get("revid", 0)) > last]

    def apply_codes(self, codes: list[str]) -> bool:
        if not codes or codes == self.state.get("codes"):
            return False
        payload = json.loads(self.wiki_path.read_text(encoding="utf-8"))
        for entry in payload["entries"]:
            if entry["title"] == "Codes":
                entry["summary"] = (
                    "Códigos ativos na última checagem: " + ", ".join(codes[:25])
                    + ". Códigos expiram; confira a página de códigos da wiki se algum não funcionar."
                )
                entry["keywords"] = sorted(set(entry.get("keywords", [])) |
                                            {c.lower() for c in codes[:25]})
        self.wiki_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self.state["codes"] = codes
        return True

    def check_once(self, fetch_changes=fetch_recent_changes,
                   fetch_page=fetch_extract) -> dict:
        """Uma checagem. Retorna o que mudou; nunca levanta exceção de rede."""
        self.state["last_check"] = time.time()
        try:
            changes = fetch_changes()
            new = self.detect_changes(changes)
            codes_changed = False
            if any(c.get("title") == "Codes" for c in new) or not self.state.get("codes"):
                extract = fetch_page("Codes")
                if extract:
                    codes_changed = self.apply_codes(extract_codes(extract))
            if changes:
                self.state["last_revid"] = max(
                    self.state.get("last_revid", 0),
                    max(int(c.get("revid", 0)) for c in changes))
            self.state["failures"] = 0
            self._save_state()
            return {"ok": True, "new_changes": len(new),
                    "titles": sorted({c.get("title", "") for c in new}),
                    "codes_changed": codes_changed}
        except Exception as exc:  # noqa: BLE001 - backoff, sem derrubar o bot
            self.state["failures"] = self.state.get("failures", 0) + 1
            self._save_state()
            return {"ok": False, "error": type(exc).__name__,
                    "failures": self.state["failures"]}
