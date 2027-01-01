"""Estilo do servidor: ao criar chat/cargo novo, aplica padrão detectado dos existentes.
Detecta: emoji no início (sim/não + posição), separador, caixa da letra, prefixo/sufixo decorativo.
NÃO copia emoji específico: usa emoji escolhido por tema ou o mais neutro da lista dada.
Nunca renomeia existente. Massa = preview + confirma."""
from __future__ import annotations
import re, unicodedata
from collections import Counter
EMOJI=re.compile(r"[\U0001F000-\U0001FAFF☀-➿️]")
def _is_emoji(ch): return bool(EMOJI.match(ch))
def parse(name):
    s=name.strip(); emojis=[]; i=0
    while i<len(s) and (_is_emoji(s[i]) or s[i] in "️ "):
        if _is_emoji(s[i]): emojis.append(s[i])
        i+=1
        if emojis and i<len(s) and s[i] not in "️": break
    rest=s[i:].strip()
    sep=None
    for cand in ["┃","│","|","・","•","➜","»","-","_","：",":"]:
        if rest.startswith(cand): sep=cand; rest=rest[len(cand):].strip(); break
    # separador interno mais comum
    inner=Counter(c for c in rest if c in "-_・•|┃ ")
    case="lower" if rest==rest.lower() else "upper" if rest==rest.upper() else "title" if rest==rest.title() else "mixed"
    return {"emoji_prefix":bool(emojis),"emoji_count":len(emojis),"sep_after_emoji":sep,
            "inner_sep":inner.most_common(1)[0][0] if inner else "-","case":case,"core":rest}
def detect_style(names):
    names=[n for n in names if n and n.strip()]
    if not names: return {"emoji_prefix":False,"emoji_count":1,"sep_after_emoji":None,"inner_sep":"-","case":"lower","sample":0}
    ps=[parse(n) for n in names]
    def mode(key):
        cont=Counter(p[key] for p in ps); topo=max(cont.values())
        cands=[k for k,v in cont.items() if v==topo]
        # empate: titulo/minuscula vencem MAIUSCULA (sigla tipo VIP nao
        # define caixa do servidor); emoji/separador vencem ausencia
        pref={"case":["title","lower","upper","mixed"],
              "emoji_prefix":[True,False]}.get(key,[])
        for k in pref:
            if k in cands: return k
        if key=="sep_after_emoji":
            nao=[k for k in cands if k]
            if nao: return nao[0]
        return cands[0]
    return {"emoji_prefix":mode("emoji_prefix"),"emoji_count":mode("emoji_count") or 1,
            "sep_after_emoji":mode("sep_after_emoji"),"inner_sep":mode("inner_sep"),
            "case":mode("case"),"sample":len(names)}
def _slug(text, inner_sep, case):
    t=unicodedata.normalize("NFKD",text).encode("ascii","ignore").decode()
    t=re.sub(r"[^A-Za-z0-9 ]+"," ",t).strip()
    words=t.split()
    if case=="upper": words=[w.upper() for w in words]
    elif case=="title": words=[w.capitalize() for w in words]
    else: words=[w.lower() for w in words]
    sep=inner_sep if inner_sep in "-_" else "-"
    return sep.join(words) if sep in "-_" else " ".join(words)
# emoji por tema (genérico, não copiado do servidor)
THEME_EMOJI={"geral":"💬","anuncio":"📢","regras":"📜","suporte":"🛟","staff":"🛡️","vip":"⭐","criador":"🎥",
 "evento":"🎉","loja":"🛒","sorteio":"🎁","minecraft":"⛏️","jogo":"🎮","musica":"🎵","call":"🔊","voz":"🔊",
 "midia":"🖼️","parceria":"🤝","parceiro":"🤝","denuncia":"🚨","ticket":"🎫","bem-vindo":"👋","cargo":"🏷️"}
def pick_emoji(name, fallback="✨"):
    low=unicodedata.normalize("NFKD",name.lower()).encode("ascii","ignore").decode()
    for k,v in THEME_EMOJI.items():
        if k in low: return v
    return fallback
def styled_name(raw, style, kind="chat", emoji=None):
    core=parse(raw)["core"] if EMOJI.search(raw) else raw
    if kind=="chat":
        body=_slug(core, style["inner_sep"], style["case"])
    else:  # cargo: mantém espaços, caixa do estilo
        body=core.strip()
        if style["case"]=="upper": body=body.upper()
        elif style["case"]=="lower": body=body.lower()
        elif style["case"]=="title": body=body.title()
    if style["emoji_prefix"]:
        e=emoji or pick_emoji(core)
        sep=style["sep_after_emoji"]
        return f"{e}{sep}{body}" if sep else f"{e} {body}" if kind=="cargo" else f"{e}{body}"
    return body
def preview_batch(raw_names, existing_names, kind="chat"):
    """Massa: devolve preview; só cria depois do 'confirma' de quem pediu (gate existente)."""
    style=detect_style(existing_names)
    return {"style":style,"kind":kind,
            "items":[{"raw":r,"styled":styled_name(r,style,kind)} for r in raw_names],
            "message":"Preview no estilo do servidor. 'confirma' cria, 'para' cancela. Existentes não mudam."}
