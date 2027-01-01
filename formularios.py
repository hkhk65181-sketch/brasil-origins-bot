"""Formulário staff: pendentes num chat único, aceitos/negados em registro próprio.
Integração: ensure_channel(key) devolve ID do chat (cria 1x, reusa); post(channel_id, embed)->msg_id;
edit(channel_id,msg_id,embed); delete(channel_id,msg_id); notify(user_id,text).
Chaves: 'pendentes', 'aceitos', 'negados' — nunca duplicar canal nem formulário."""
from __future__ import annotations
import json, sqlite3, time
class Forms:
    def __init__(self,db="formularios.sqlite3"):
        self.db=sqlite3.connect(db,isolation_level=None); self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS channels(key TEXT PRIMARY KEY,channel_id TEXT);
        CREATE TABLE IF NOT EXISTS forms(id INTEGER PRIMARY KEY,user_id TEXT UNIQUE,answers TEXT,score REAL,
          status TEXT DEFAULT 'pendente',created REAL,decided_by TEXT,decided_at REAL,reason TEXT,
          channel_key TEXT,message_id TEXT);
        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,form_id INT,ts REAL,actor TEXT,action TEXT,detail TEXT);""")
    def _hist(self,fid,actor,action,detail=""):
        self.db.execute("INSERT INTO history(form_id,ts,actor,action,detail) VALUES(?,?,?,?,?)",(fid,time.time(),str(actor),action,detail))
    def channel(self,key,ensure_channel):
        r=self.db.execute("SELECT channel_id FROM channels WHERE key=?",(key,)).fetchone()
        if r: return r["channel_id"]
        cid=str(ensure_channel(key))  # cria no estilo do servidor, 1 única vez
        self.db.execute("INSERT INTO channels VALUES(?,?)",(key,cid)); return cid
    def embed(self,f):
        base={"user_id":f["user_id"],"answers":json.loads(f["answers"]),"score":f["score"],"status":f["status"],
              "created":f["created"],"buttons":["aceitar","negar"] if f["status"]=="pendente" else []}
        if f["status"]!="pendente":
            base.update({"decided_by":f["decided_by"],"decided_at":f["decided_at"],"reason":f["reason"]})
        return base
    def submit(self,user_id,answers,score=None,ensure_channel=None,post=None):
        """Um pendente por pessoa: reenvio atualiza o mesmo, sem duplicar."""
        now=time.time(); ex=self.db.execute("SELECT * FROM forms WHERE user_id=?",(str(user_id),)).fetchone()
        if ex and ex["status"]=="pendente":
            self.db.execute("UPDATE forms SET answers=?,score=?,created=? WHERE id=?",(json.dumps(answers),score,now,ex["id"]))
            self._hist(ex["id"],user_id,"resubmit"); return self._row(ex["id"])
        if ex:  # já decidido: novo formulário só reabre se negado; aceito não duplica
            if ex["status"]=="aceito": raise ValueError("já foi aceito")
            self.db.execute("UPDATE forms SET answers=?,score=?,status='pendente',created=?,decided_by=NULL,decided_at=NULL,reason=NULL WHERE id=?",
                            (json.dumps(answers),score,now,ex["id"])); fid=ex["id"]; self._hist(fid,user_id,"reopen")
        else:
            cur=self.db.execute("INSERT INTO forms(user_id,answers,score,created) VALUES(?,?,?,?)",(str(user_id),json.dumps(answers),score,now))
            fid=cur.lastrowid; self._hist(fid,user_id,"submit")
        f=self._row(fid)
        if ensure_channel and post:
            cid=self.channel("pendentes",ensure_channel); mid=str(post(cid,self.embed(f)))
            self.db.execute("UPDATE forms SET channel_key='pendentes',message_id=? WHERE id=?",(mid,fid)); f=self._row(fid)
        return f
    def _row(self,fid): return dict(self.db.execute("SELECT * FROM forms WHERE id=?",(fid,)).fetchone())
    def decide(self,actor,actor_tier,form_id,accept,reason="",ensure_channel=None,post=None,delete=None,notify=None):
        if actor_tier not in ("adm","dono"): raise PermissionError("aceitar/negar só ADM/Dono")
        f=self._row(form_id)
        if f["status"]!="pendente": raise ValueError("já decidido, sem duplicar")
        status="aceito" if accept else "negado"; now=time.time()
        self.db.execute("UPDATE forms SET status=?,decided_by=?,decided_at=?,reason=? WHERE id=?",
                        (status,str(actor),now,reason or None,form_id))
        self._hist(form_id,actor,status,reason); f=self._row(form_id)
        # move: apaga do chat de pendentes, posta no registro aceitos/negados
        if delete and f["message_id"]:
            try: delete(self.channel("pendentes",ensure_channel),f["message_id"])
            except Exception: pass
        if ensure_channel and post:
            cid=self.channel(status+"s",ensure_channel); mid=str(post(cid,self.embed(f)))
            self.db.execute("UPDATE forms SET channel_key=?,message_id=? WHERE id=?",(status+"s",mid,form_id)); f=self._row(form_id)
        if notify:
            notify(f["user_id"],f"Seu formulário foi {status}."+(f" Motivo: {reason}" if reason else ""))
        return f
    def list_forms(self,status=None):
        q="SELECT * FROM forms"+(" WHERE status=?" if status else "")+" ORDER BY created"
        return [dict(r) for r in self.db.execute(q,(status,) if status else ())]
    def history(self,form_id):
        return [dict(r) for r in self.db.execute("SELECT * FROM history WHERE form_id=? ORDER BY ts",(form_id,))]
