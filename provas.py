"""Prints como prova em warn/mute/ban/strike: várias prints, OCR/visão, sem inventar.
Integração: ocr_image(bytes)->texto (tesseract/visão já usados; pode devolver '' ou falhar);
save_file(name,bytes)->link/caminho guardado."""
from __future__ import annotations
import hashlib, json, os, re, sqlite3, time, unicodedata
MAX_PRINTS=5; MAX_BYTES=8*1024*1024; EXTS={".png",".jpg",".jpeg",".webp"}
# lista curta pra DETECTAR no texto lido (não é filtro de chat)
BAD=["porra","caralho","merda","puta","foda","fodase","bosta","idiota","imbecil","burro","lixo","otario","vagabundo"]
def _norm(t):
    return unicodedata.normalize("NFKD",t.lower()).encode("ascii","ignore").decode()
def find_bad(text):
    n=_norm(text); return sorted({w for w in BAD if re.search(rf"\b{w}",n.replace("-","").replace(" ","")) or w in n})
class Evidence:
    def __init__(self,db="provas.sqlite3"):
        self.db=sqlite3.connect(db,isolation_level=None); self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS evidence(id INTEGER PRIMARY KEY,kind TEXT,punishment_id TEXT,
          filename TEXT,link TEXT,hash TEXT,ocr_text TEXT,bad_words TEXT,created REAL,actor TEXT);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ts REAL,actor TEXT,action TEXT,target TEXT,detail TEXT);""")
    def process(self,actor,kind,prints,ocr_image=None,save_file=None):
        """prints: [{filename,data}] — valida, lê OCR, detecta palavrão, guarda. Não grava punição ainda."""
        if len(prints)>MAX_PRINTS: raise ValueError(f"máximo {MAX_PRINTS} prints")
        out=[]
        for p in prints:
            ext=os.path.splitext(p["filename"].lower())[1]
            if ext not in EXTS: raise ValueError("print deve ser png/jpg/webp")
            if len(p["data"])>MAX_BYTES: raise ValueError("print máximo 8MB")
            text=""
            if ocr_image:
                try: text=(ocr_image(p["data"]) or "").strip()
                except Exception: text=""
            link=save_file(p["filename"],p["data"]) if save_file else p["filename"]
            out.append({"filename":p["filename"],"link":link,"hash":hashlib.sha256(p["data"]).hexdigest(),
                        "ocr_text":text,"bad_words":find_bad(text),"readable":bool(text)})
        return {"kind":kind,"prints":out,"summary":self.summary(out)}
    def summary(self,prints):
        if not prints: return ""
        parts=[]
        for i,p in enumerate(prints,1):
            if p["bad_words"]: parts.append(f"print {i}: palavrão detectado ({', '.join(p['bad_words'])})")
            elif p["readable"]: parts.append(f"print {i}: texto lido, sem palavrão da lista")
            else: parts.append(f"print {i}: não consegui ler o texto")
        return "; ".join(parts)
    def preview_text(self,base_reason,processed):
        """Preview antes do confirma: motivo + prints + texto detectado (trecho curto)."""
        lines=[f"Motivo: {base_reason}"]
        for i,p in enumerate(processed["prints"],1):
            lines.append(f"Print {i}: {p['link']}")
            if p["ocr_text"]: lines.append(f"  Texto lido: \"{p['ocr_text'][:200]}\"")
            else: lines.append("  Texto lido: (não consegui ler — confira a print)")
            if p["bad_words"]: lines.append(f"  Palavrão detectado: {', '.join(p['bad_words'])}")
        lines.append("'confirma' aplica com as provas, 'para' cancela.")
        return "\n".join(lines)
    def attach(self,actor,kind,punishment_id,processed):
        """Depois do confirma: grava provas ligadas à punição + auditoria."""
        for p in processed["prints"]:
            self.db.execute("INSERT INTO evidence(kind,punishment_id,filename,link,hash,ocr_text,bad_words,created,actor) VALUES(?,?,?,?,?,?,?,?,?)",
              (kind,str(punishment_id),p["filename"],p["link"],p["hash"],p["ocr_text"],json.dumps(p["bad_words"]),time.time(),str(actor)))
        self.db.execute("INSERT INTO audit(ts,actor,action,target,detail) VALUES(?,?,?,?,?)",
          (time.time(),str(actor),"evidence",str(punishment_id),processed["summary"]))
        return len(processed["prints"])
    def list_evidence(self,kind,punishment_id):
        return [dict(r) for r in self.db.execute("SELECT * FROM evidence WHERE kind=? AND punishment_id=? ORDER BY id",(kind,str(punishment_id)))]
    def reason_with_evidence(self,base_reason,processed):
        """Motivo final pro PV/auditoria: motivo do staff + resumo honesto das prints."""
        if not processed["prints"]: return base_reason
        return f"{base_reason} | Provas: {processed['summary']} ({len(processed['prints'])} print(s) anexada(s))"
