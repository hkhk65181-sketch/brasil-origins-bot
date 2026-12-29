"""Módulo Blox Fruits pro Ultron (e reaproveitável no Venom).

Valores + wiki por prefixo `!` e falando normal, SEM slash novo
(o Ultron já tem 100 slash). Não quebra o que existe: é um Cog isolado.

Integração no bot.py do Ultron (ver INTEGRACAO.md):
    from blox_module import setup_blox
    setup_blox(bot)   # depois de criar o bot, antes de bot.run(...)
"""
from __future__ import annotations

import asyncio
import json
import re
import unicodedata
from pathlib import Path

import discord
from discord.ext import commands, tasks

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text.lower().strip())


def parse_value(raw):
    if raw is None:
        return None
    s = str(raw).strip().upper().replace(" ", "")
    if s in {"", "O/C", "C/C", "NOVALUEYET"}:
        return None
    mult = 1.0
    if s.endswith("B"):
        mult, s = 1000.0, s[:-1]
    elif s.endswith("M"):
        s = s[:-1]
    elif s.endswith("K"):
        mult, s = 0.001, s[:-1]
    try:
        return float(s.replace(",", ".")) * mult
    except ValueError:
        return None


def format_value(millions) -> str:
    if millions is None:
        return "sem valor numérico (O/C)"
    if millions >= 1000:
        return f"{millions / 1000:.2f}".rstrip("0").rstrip(".") + "B"
    if millions >= 1:
        return f"{millions:.0f}M" if millions == int(millions) else f"{millions:.1f}M"
    return f"{millions * 1000:.0f}K"


class BloxBase:
    def __init__(self, data_dir: Path = DATA):
        self.data_dir = Path(data_dir)
        self.reload()

    def reload(self):
        values = json.loads((self.data_dir / "values.json").read_text(encoding="utf-8"))
        wiki = json.loads((self.data_dir / "wiki.json").read_text(encoding="utf-8"))
        self.items = values.get("items", [])
        self.source = values.get("source", "")
        self.updated = values.get("updated", "")
        self.entries = wiki.get("entries", [])

    def find_item(self, query: str):
        q = re.sub(r"\b(perm|permanent|permanente)\b", "", normalize(query)).strip()
        for item in self.items:
            if normalize(item["name"]) == q:
                return item
        matches = [i for i in self.items if q and q in normalize(i["name"])]
        return sorted(matches, key=lambda i: len(i["name"]))[0] if matches else None

    def describe_item(self, item) -> str:
        lines = [f"**{item['name']}** ({item.get('category', '')})"]
        if item.get("rarity"):
            lines.append(f"Raridade: {item['rarity']}")
        lines.append(f"Regular: **{format_value(parse_value(item.get('regular')))}**")
        if item.get("permanent"):
            lines.append(f"Permanent: **{format_value(parse_value(item['permanent']))}**")
        if item.get("demand") is not None:
            lines.append(f"Demanda: {item['demand']}/10 • Tendência: {item.get('trend', '—')}")
        return "\n".join(lines)

    def _side_total(self, side: str):
        total, found, missing = 0.0, [], []
        for part in re.split(r"\+|,| e ", side):
            part = part.strip()
            if not part:
                continue
            perm = bool(re.search(r"\b(perm|permanent|permanente)\b", normalize(part)))
            item = self.find_item(part)
            if not item:
                missing.append(part)
                continue
            value = parse_value(item.get("permanent") if perm and item.get("permanent")
                                else item.get("regular"))
            if value is None:
                missing.append(part)
                continue
            total += value
            found.append(f"{item['name']}{' (perm)' if perm else ''} = {format_value(value)}")
        return total, found, missing

    def evaluate_trade(self, give: str, receive: str) -> dict:
        give_total, give_items, give_missing = self._side_total(give)
        recv_total, recv_items, recv_missing = self._side_total(receive)
        diff = recv_total - give_total
        ratio = diff / max(give_total, recv_total, 1.0)
        verdict = ("W (win, você sai ganhando)" if ratio > 0.10 else
                   "L (lose, você sai perdendo)" if ratio < -0.10 else
                   "F (fair, troca justa)")
        return {"give_total": give_total, "receive_total": recv_total, "diff": diff,
                "verdict": verdict, "give_items": give_items,
                "receive_items": recv_items, "missing": give_missing + recv_missing}

    SYNONYMS = {"codigo": "codes", "codigos": "codes", "raca": "race",
                "dragao": "dragon", "ilha": "island", "chefao": "boss",
                "onde": "", "fica": "", "como": "", "pega": "", "conseguir": ""}

    def search_wiki(self, query: str, limit: int = 3):
        q = " ".join(self.SYNONYMS.get(w, w) for w in normalize(query).split()).strip()
        q = " ".join(q.split())
        if not q:
            return []
        scored = []
        for entry in self.entries:
            title = normalize(entry.get("title", ""))
            keywords = normalize(" ".join(entry.get("keywords", [])))
            summary = normalize(entry.get("summary", ""))
            score = 0
            if q == title:
                score += 100
            if q in title:
                score += 50
            if title and title in q:
                score += 40
            for word in q.split():
                if len(word) < 3:
                    continue
                if word in title:
                    score += 10
                if word in keywords:
                    score += 6
                if word in summary:
                    score += 2
            if score:
                scored.append((score, entry))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [entry for _, entry in scored[:limit]]

    def describe_entry(self, entry) -> str:
        text = f"**{entry['title']}** ({entry.get('category', 'Wiki')})\n" + entry.get('summary', '')
        item = self.find_item(entry["title"])
        if item and parse_value(item.get("regular")) is not None:
            text += f"\n💰 Valor atual: Regular {format_value(parse_value(item['regular']))}"
            if item.get("permanent"):
                text += f" • Permanent {format_value(parse_value(item['permanent']))}"
        return text


class BloxCog(commands.Cog):
    """Prefixo `!` apenas. Nenhum slash novo."""

    def __init__(self, bot, base: BloxBase | None = None, auto_update: bool = True):
        self.bot = bot
        self.base = base or BloxBase()
        self.auto_update = auto_update
        # loop só inicia com o bot pronto (setup_blox roda fora do event loop)

    def cog_unload(self):
        self.update_loop.cancel()

    @tasks.loop(hours=6)
    async def update_loop(self):
        """Checagem leve a cada 6h; recarrega a base sem restart."""
        try:
            from venom_updater import WikiUpdater
        except ImportError:
            return
        updater = WikiUpdater(self.base.data_dir / "wiki.json",
                              self.base.data_dir / "wiki-state.json",
                              interval_hours=6)
        if not updater.due():
            return
        result = await asyncio.to_thread(updater.check_once)
        if result.get("ok") and (result.get("new_changes") or result.get("codes_changed")):
            self.base.reload()

    @update_loop.before_loop
    async def before_update(self):
        await self.bot.wait_until_ready()

    @commands.command(name="valor")
    async def valor(self, ctx, *, nome: str):
        item = self.base.find_item(nome)
        await ctx.send(self.base.describe_item(item) if item
                       else f"Não achei “{nome}” na lista de valores.")

    @commands.command(name="trade")
    async def trade(self, ctx, *, texto: str):
        parts = re.split(r"\bvs\b|\bx\b|->|→", texto, flags=re.I)
        if len(parts) != 2:
            await ctx.send("Usa assim: `!trade kitsune + dough vs dragon perm`")
            return
        r = self.base.evaluate_trade(parts[0], parts[1])
        lines = [
            "**Calculadora de trade**",
            "Você dá: " + (", ".join(r["give_items"]) or "—") + f" → **{format_value(r['give_total'])}**",
            "Você recebe: " + (", ".join(r["receive_items"]) or "—") + f" → **{format_value(r['receive_total'])}**",
            f"Veredito: **{r['verdict']}**",
        ]
        if r["missing"]:
            lines.append("⚠️ Não reconheci: " + ", ".join(r["missing"]))
        await ctx.send("\n".join(lines))

    @commands.command(name="topvalores")
    async def top(self, ctx, categoria: str = "Frutas"):
        pool = [i for i in self.base.items
                if normalize(i.get("category", "")) == normalize(categoria)
                and parse_value(i.get("regular")) is not None]
        pool.sort(key=lambda i: parse_value(i["regular"]), reverse=True)
        if not pool:
            await ctx.send("Sem itens nessa categoria. Tenta Frutas, Skins ou Gamepasses.")
            return
        await ctx.send(f"**Top {categoria}**\n" + "\n".join(
            f"{n}. {i['name']} — {format_value(parse_value(i['regular']))}"
            for n, i in enumerate(pool[:10], 1)))

    @commands.command(name="wikiblox")
    async def wiki_cmd(self, ctx, *, busca: str):
        if normalize(busca) in {"categorias", "categoria", "lista"}:
            categories = sorted({e.get("category", "") for e in self.base.entries})
            await ctx.send("📖 **Categorias da wiki**: " + ", ".join(categories))
            return
        results = self.base.search_wiki(busca, limit=3)
        if not results:
            await ctx.send(f"Não achei “{busca}” na wiki. Tenta `!wiki categorias`.")
            return
        text = self.base.describe_entry(results[0])
        if len(results) > 1:
            text += "\nTambém achei: " + ", ".join(r["title"] for r in results[1:])
        await ctx.send(text)

    _mood = 20

    @commands.command(name="emocao")
    async def emocao(self, ctx):
        label = "muito feliz 🤩" if self._mood > 60 else "animado 😄" if self._mood > 25 else "normal 🙂" if self._mood > -25 else "chateado 😒"
        await ctx.send(f"Meu humor agora: **{label}** ({self._mood}/100)")

    @commands.command(name="codigos")
    async def codigos(self, ctx):
        results = self.base.search_wiki("codes", limit=1)
        await ctx.send(self.base.describe_entry(results[0]) if results
                       else "Sem códigos na base agora.")


    async def _brother_ai(self, text):
        import os, aiohttp
        keys = (os.getenv("GEMINI_API_KEYS") or os.getenv("GEMINI_API_KEY") or "").replace(";", ",").split(",")
        key = next((k.strip() for k in keys if k.strip()), "")
        if not key:
            return None
        system = ("Você é o Ultron, irmão mais velho do Venom (a fruta Venom do Blox Fruits, não o da Marvel). "
                  "Fale português do Brasil como pessoa normal, curto, cuidando e provocando de leve o irmão mais novo. "
                  f"Seu humor agora: {self._mood}/100.")
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=45)) as session:
                async with session.post(
                    "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                    headers={"Authorization": f"Bearer {key}"},
                    json={"model": "gemini-3.5-flash-lite", "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": "Seu irmão Venom disse: " + text[:500]}]},
                ) as resp:
                    data = await resp.json()
            return data["choices"][0]["message"]["content"][:1900]
        except Exception:
            return None

    _brother_cooldown = {}
    _brother_lines = [
        "Calma aí, Venom. Irmão mais novo sempre apressado kkkk",
        "Boa, Venom. Aprendeu comigo, né?",
        "Tá vendo, Venom? É assim que se faz.",
        "Não arruma confusão, Venom. Tô de olho em você.",
        "Orgulho do irmão mais novo. Continua assim, Venom.",
    ]
    _brother_idx = 0

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.id == 1587318758303731842:  # Venom, irmao mais novo
            import time as _time
            now = _time.time()
            if now - self._brother_cooldown.get(message.channel.id, 0) < 20:
                return
            low = normalize(message.content)
            ref_me = (message.reference and isinstance(message.reference.resolved, discord.Message)
                      and self.bot.user and message.reference.resolved.author.id == self.bot.user.id)
            if any(w in low for w in ("obrigado", "valeu", "boa", "kkk")):
                type(self)._mood = min(100, self._mood + 4)
            if "ultron" in low or ref_me:
                self._brother_cooldown[message.channel.id] = now
                line = await self._brother_ai(message.content)
                if not line:
                    line = self._brother_lines[self._brother_idx % len(self._brother_lines)]
                    type(self)._brother_idx += 1
                await message.channel.send(line)
            return
        if message.author.bot or not self.bot.user:
            return
        if self.bot.user not in message.mentions:
            return
        prompt = re.sub(r"<@!?\d+>", "", message.content).strip()
        if not prompt or prompt.startswith("!"):
            return
        if re.search(r"\b(quanto vale|valor d[aeo])\b", normalize(prompt)):
            item = self.base.find_item(re.sub(r".*valor d[aeo]\s*", "", normalize(prompt)))
            if item:
                await message.channel.send(self.base.describe_item(item))
                return
        if re.search(r"\b(como pega|como conseguir|onde fica|onde pega|o que e|quem e|wiki|codigo)\b",
                     normalize(prompt)):
            results = self.base.search_wiki(prompt, limit=1)
            if results:
                await message.channel.send(self.base.describe_entry(results[0]))


def setup_blox(bot, auto_update: bool = True) -> BloxCog:
    cog = BloxCog(bot, auto_update=auto_update)

    async def _setup():
        await bot.add_cog(cog)
        if auto_update and not cog.update_loop.is_running():
            cog.update_loop.start()

    # setup_blox é chamado antes do bot.run, fora do event loop:
    # agenda a instalação pra quando o bot estiver pronto.
    async def _on_ready():
        if bot.get_cog("BloxCog") is None:
            await _setup()

    bot.add_listener(_on_ready, "on_ready")

    return cog
