from backup import make_backup, validate_backup, restore_preview, can_download
roles=[{"id":"123456789012345678","name":"Mod","permissions":"8","perm_names":["administrator"]},
       {"id":"223456789012345678","name":"Membro","permissions":"0","perm_names":[]}]
chans=[{"id":"323456789012345678","name":"geral","category_id":None}]
b=make_backup("999999999999999999",roles,chans)
assert validate_backup(b)
try:
    make_backup("999999999999999999",[{"id":123456789012345678,"name":"X","permissions":"0"}],[])
    raise SystemExit("deveria rejeitar ID número")
except ValueError: pass
b2=dict(b); b2["roles"]=[dict(roles[0],name="Hacked"),roles[1]]
try:
    validate_backup(b2); raise SystemExit("deveria falhar hash")
except ValueError: pass
p=restore_preview(b,[{"id":"223456789012345678","name":"Membro"},{"id":"423456789012345678","name":"Extra"}],chans)
assert len(p["create_roles"])==1 and len(p["extras_kept"])==1 and not p["is_error"], p
assert can_download("dono") and not can_download("adm")
print("todos os testes da etapa 2 passaram")
