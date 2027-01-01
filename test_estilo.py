from estilo import detect_style, styled_name, preview_batch
chats=["💬┃geral","📢┃anuncios","📜┃regras","🎉┃eventos","🛟┃suporte"]
st=detect_style(chats); assert st["emoji_prefix"] and st["sep_after_emoji"]=="┃" and st["case"]=="lower"
assert styled_name("Loja Nova",st)=="🛒┃loja-nova"
assert styled_name("sala de musica",st)=="🎵┃sala-de-musica"
cargos=["⭐ VIP","🎥 Criador","🛡️ Staff"]
st2=detect_style(cargos); assert styled_name("Parceiro",st2,kind="cargo")=="🤝 Parceiro"
sem=["geral","anuncios","regras"]; st3=detect_style(sem)
assert not st3["emoji_prefix"] and styled_name("Novo Chat",st3)=="novo-chat"
p=preview_batch(["loja","sorteio"],chats); assert [i["styled"] for i in p["items"]]==["🛒┃loja","🎁┃sorteio"]
# emoji específico do servidor não é copiado: tema manda
assert "💬" not in styled_name("loja",st)
print("todos os testes passaram")
