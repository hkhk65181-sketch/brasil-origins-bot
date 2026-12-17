# Bot do Brasil Origins — Discord

Bot oficial do servidor, feito com discord.py (Python).
Ele **não** usa a conta `@brasilorigins` — ele tem a conta própria dele,
então não corre risco de banimento por usar conta de usuário como bot.

## O que ele já faz

- `!ajuda` — lista os comandos
- `!wiki` — wiki com todos os 96 comandos por categoria (`!wiki economia`, `!wiki moderacao`...), ou os detalhes de um comando (`!wiki daily`); todos os comandos funcionam com `!` e com `/`
- `!ip` — IP `bosmp.bedrock.net.br` e porta `20273`
- `!site` — https://brasilorigins.pages.dev
- `!discord` — convite https://discord.gg/sT9xtzjyUD
- `!regras` — regras básicas
- `!ia <pergunta>` — pergunta para a IA do bot (ex: `!ia como eu entro no servidor?`)
- Quando marcam ele, ele responde com a IA — conversa de verdade, lembra o contexto do canal, sabe as infos do Brasil Origins
- Dá boas-vindas para quem entrar (no canal `#boas-vindas`, se existir)

## Memória

- `!lembrar <coisa>` — salva uma memória, ex: `!lembrar o evento é sábado às 20h`
- Também funciona escrever `lembra que ...`, `guarda que ...` ou `anota que ...`
- `!memorias` — lista as memórias salvas
- `!esquecer <número>` — apaga uma memória
- A IA usa as memórias salvas quando responde. Para não esquecer a cada deploy do Railway, o bot guarda um snapshot privado no canal `#memoria-do-bot` (só ele e administradores veem) e recarrega ao ligar; se houver volume em `/data`, os JSONs também ficam lá. Não apaga esse canal nem a mensagem `BRASIL_ORIGINS_MEMORY_V1`.

## Aprendizado (o bot aprende e evolui)

- O bot aprende com o que o pessoal ensina falando com ele: `@Brasil Origins aprende que o Luan é o melhor jogador`, `aprende que o evento é sábado às 20h`, `o certo é ...` — ele guarda e usa nas próximas respostas.
- Ele também aprende quem é cada pessoa pelo **ID do Discord** (nome, @usuário, apelido, cargos e fatos ensinados), então trocar de nome não faz ele confundir a pessoa. Se um nome for ambíguo (dois Luans), ele pergunta qual é em vez de marcar a pessoa errada.
- Fatos sobre si mesmo também são aprendidos: `eu gosto de Minecraft`, `meu nick no Minecraft é ...`, `me chama de Lotuz`.
- `me chama de <apelido>` — ele passa a chamar a pessoa por esse apelido.
- `!aprendizados` — lista o que ele aprendeu | `!esquecer_aprendizado <número>` — apaga um aprendizado (só staff).
- Dá pra ligar/desligar no painel `!setup` (botão 🧠 Aprendizado) ou com `!aprendizado on|off` (só staff). Desligado, ele não aprende coisas novas, mas o que já aprendeu continua valendo. Os aprendizados ficam em `aprendizado.json`.

## Hierarquia de autoridade e vários sistemas

- **Cargo maior = mais autoridade:** Dono > Administrador > Gerente > Staff > Moderador > resto. Ninguém consegue agir sobre quem tem cargo maior ou igual ao seu, nem sobre o dono. Vale para dar/tirar cargo, modificar cargo, warn, mute, kick e ban. Vê com `!autoridade`.
- **Níveis e XP:** falar no servidor dá XP (1 vez por minuto). `!rank` mostra seu nível, `!top` mostra o ranking.
- **Moderação:** `!warn @alguém <motivo>`, `!avisos`, `!mute @alguém <minutos>`, `!kick @alguém`, `!ban @alguém` — só staff, e sempre respeitando a hierarquia.
- **Sorteio:** `!sorteio <minutos> <prêmio>` — cria um sorteio com reação 🎉 e sorteia um participante no final (só staff).
- **Fotos:** `!foto <descrição>` — gera uma foto/imagem com IA, ex: `!foto um dragão roxo no céu`. Só Administrador (e o dono) pode usar.
- **Mensagens agendadas e ping de cargo:** `!agendar amanhã 07:00 | @everyone revive` ou `!agendar amanhã 07:00 | @Staff reunião` — o bot manda na hora marcada, no canal onde você agendou, com ping de cargo de verdade. Falando normal também: `@Brasil Origins agenda amanhã 07:00 pinga o cargo Staff reunião`. Ping de cargo na hora: `@Brasil Origins marca o cargo Staff` (só staff; se o cargo não for mencionável, ele tenta deixar mencionável). Vale `hoje 18:00`, `07:00` ou `06/12 07:00`. `!agendamentos` lista, `!cancelar_agendamento <número>` cancela.
- **Regras ("não faça"):** quando a staff fala pra ela não fazer alguma coisa marcando o bot, vira regra salva e vale sempre — ela não volta a fazer. `!proibir <coisa>` cria uma regra, `!regras_bot` lista, `!esquecer_regra <número>` apaga.
- **Tópicos:** `!topico <titulo>` cria um tópico (thread) no canal — ou um post, se o canal for um fórum. `!topicos` lista os tópicos abertos no canal.
- **Parceria nos tickets:** dentro de um ticket de parceria, ela pergunta o nome do servidor, quantos membros tem e o que oferece. Só aceita se tiver **no mínimo 50 membros** — com menos, ela recusa e explica o motivo. Quando aceita, avisa a staff (cargo de suporte) no ticket.
- **Economia (Origins Coins, estilo Lobão):** `!daily` (bônus diário com streak), `!saldo`, `!ranking`, `!transferir @user <qtd>`, `!transacoes`, `!job` / `!trabalhar` (mineiro, fazendeiro, pescador, construtor, caçador, cavaleiro), `!minerar`, `!caixa` (caixa misteriosa, 100 🪙), `!comprar cafe|energetico|ver` (loja e inventário), `!mines <aposta> <1-9>` (aposta, se não for a bomba dobra).
- **Diversão e RP (estilo Lobão):** `!abracar`, `!beijar`, `!cafune`, `!cocegas`, `!soco`, `!tapa` (todos com @user), `!ppt <pedra|papel|tesoura>` contra o bot e `!velha @user` (jogo da velha com botões).
- **Áudio:** `!audio <texto>` (também `/audio`) — o bot fala o texto e manda como áudio; também funciona pedindo pra IA ("manda um áudio falando oi"). Voz: **SpeechifyAI** se `SPEECHIFY_API_KEY` estiver nas variáveis do Railway (vozes em português do catálogo filtradas por gênero, uma para cada preset — masculina e feminina são vozes diferentes de verdade; opcionais `SPEECHIFY_VOICE_ID`/`SPEECHIFY_MODEL`), depois **ElevenLabs** se `ELEVENLABS_API_KEY` estiver nas variáveis do Railway — ou várias chaves em `ELEVENLABS_API_KEYS` separadas por vírgula, com rotação automática quando uma falha/acaba o crédito (opcional: `ELEVENLABS_VOICE_ID` e `ELEVENLABS_MODEL_ID`); sem chave ou se todas falharem, cai para edge-tts/gTTS de reserva. Ao ligar, o log mostra `Speechify:`/`ElevenLabs:` conectado ou sem chave. **Modos:** `!modo audio|mensagem` (ou o botão 🔊 Modo no painel `!setup`) escolhe se a IA responde falando (áudio) ou escrevendo (mensagem). **Voz e tom:** `!voz <auto|antonio|francisca|thalita|narrador|streamer|terror|robo|grave|agudo|calma|animada>` e `!tom <grave|normal|agudo>` (também `/voz`, `/tom` e os botões 🎙️ Voz e 🎵 Tom no `!setup`). No `auto`, ele escolhe o estilo pelo momento (aviso = narrador, festa = animada, terror = grave/lento). São estilos genéricos — ele não clona a voz exata de youtuber/player.
- **Modo terror (3 modos):** `!terror classico|ultron|ameaca|off|agora` (ou botão 👻 Terror no `!setup`, que gira clássico → Ultron → ameaça → desligado, ou falando `@Brasil Origins ativa o modo ultron`) — clássico é o suspense de sempre, Ultron é robô frio e superior com voz grave, lenta e robótica estilo vilão (não é a voz exata de personagem/ator), ameaça é vilão de ficção que ameaça no clima (sem ameaça de verdade contra ninguém). Voz com falhas trocando de voz na mesma fala, em um áudio só, e ele **fala sozinho** a cada 3 minutos no canal onde o modo foi ligado (texto ou áudio, sem ping). Sem gore nem ameaça real. Só staff.
- **Vigia:** `!vigia on|off|status` (ou botão 👀 Vigia no `!setup`) — a cada 5 minutos ele verifica permissões do bot, canal de memória, canais/cargos configurados e nomes duplicados, recria o canal de memória se sumir e avisa a staff só quando algo muda. Só staff. **Efeitos sonoros:** `!efeito <nome>` — os 10 prontos (aplausos, tambor, sirene, laser, apito, sino, erro, vitoria, triste, airhorn), pesquisa qualquer efeito na web (ex: `!efeito tiro`, `!efeito risada`) ou no YouTube (`!efeito yt tiro` pesquisa direto no YouTube e manda só o áudio); `!audio <texto> | <efeito>` manda a voz com o efeito no final.
- **Moderação extra (estilo Lobão):** `!unban <id>`, `!unmute @user`, `!dar_cargo_todos @cargo`, `!tirar_cargo_todos @cargo`, `!say <texto>`, `!limpar <n>`, `!apagar` (apaga a mensagem respondida, a última de um player ou as últimas N — também falando com a IA, ex: `apaga a mensagem do luan`), filtro de palavrões (`!filtro on|off`, `!palavrao <palavra>`, `!palavroes`, `!tirar_palavrao <palavra>`) — o bot apaga sozinho mensagens com palavras proibidas.
- **Tickets:** `!atender` (staff atende com a saudação), `!saudacao <texto>` (define a frase de atendimento), `!audit` (auditoria dos tickets), `!ticket_limpar` (limpa registros de tickets presos).
- **Configuração (estilo Lobão):** `!autorole @cargo` (cargo automático pra quem entrar), `!boasvindas #canal [mensagem]` (boas-vindas, usa {user}).
- **Utilidades (estilo Lobão):** `!afk [motivo]`, `!lembrete <minutos> <texto>`, `!perfil [@user]`, `!ping`, `!botinfo`, `!calc <conta>`, `!usarbot <comando>` (manda um comando de outro bot no chat, só o dono — ex: `!usarbot lobao daily` vira `L daily`; só funciona com bots que aceitam comando vindo de outro bot, pois o Discord não deixa um bot apertar os comandos de outro).
- **Xingar (só o dono liga):** `!xingar on` (moderado), `!xingar livre` (sem moderação), `!xingar off`. Com o modo xingar ligado, a IA também pode mandar figurinha/GIF com palavrão quando combinar — conteúdo +18 continua sempre bloqueado. Com o xingar **desligado**, o bot não fala palavrão em nenhuma saída: a IA recebe proibição explícita no prompt e toda fala dele (resposta da IA, áudio, call ao vivo, `!say`) passa por filtro que troca palavrão por palavra leve (caramba/droga), mesmo se pedirem pra repetir ou se o histórico tiver palavrão.
- **Bump (DISBOARD):** `!bump` e o `/bump` do Brasil Origins explicam como dar bump; para divulgar de verdade, usa o `/bump` do app DISBOARD (1 vez a cada 2h); `!bump_lembrete on #canal` avisa a cada 2h que tá na hora de dar bump. Um bot não consegue dar bump por outro bot — tem que ser uma pessoa digitando `/bump` (e usar ferramenta automática de bump pode banir o servidor no DISBOARD).
- **Comandos slash (/):** todos os 96 comandos funcionam com `!` e com `/`, usando o mesmo handler e as mesmas permissões — digita `/` no chat para ver a lista. Comandos de staff só aparecem para quem tem a permissão. Os comandos slash são sincronizados só no servidor ao ligar o bot, sem duplicar com registro global.
- **Memes e pesquisa:** `!meme [termo]` manda um meme pesquisado na web, `!gif <termo>` manda um GIF, `!google <termo>` pesquisa na web e manda os 3 primeiros resultados. Também com `/meme`, `/gif`, `/google`. A IA também manda meme/GIF quando pedirem pra ela (marcando ela ou com `!ia`/`/ia`) — dá pra desligar isso no painel `!setup` (botão 😂 Memes da IA) ou com `!memes_ia off` (só staff). Os GIFs vêm do Tenor, GIPHY, GIFER e Pixabay (nesta ordem), com filtro contra conteúdo adulto — termos adultos são recusados e as APIs usam filtro de segurança quando há chave (variáveis opcionais `TENOR_API_KEY`, `GIPHY_API_KEY`, `PIXABAY_API_KEY` no Railway; sem elas o bot usa a busca pública de cada site).
- **Proteção de ADM:** ninguém consegue punir (warn/mute/kick/ban) um Administrador — só quem tem cargo maior que ele. O bot obedece o ADM, e só desobedece se o alvo tiver cargo maior que o de quem pediu.

- A IA recebe a lista de membros (apelido, nick, usuário, cargos, quando entrou; status online/offline não é confirmado), canais e cargos do servidor, então ela sabe responder sobre os players, ex: `!ia quem são os membros com o cargo VIP?`
- Ela reconhece nick por parte do nome: `lotuz` acha `Hk lotuz.bbmodel`. Também tem o comando `!player <nick>` para ver as infos de um player.
- Ela só fala o IP e a porta quando perguntarem sobre entrar no servidor ou sobre o IP — não repete o IP em toda resposta.
- As listas de canal e cargo no setup agora são os seletores nativos do Discord: dá para digitar e procurar qualquer canal ou cargo, não só os 25 primeiros.
- Quem tem **Gerenciar Canais** pode pedir mexida em canal e quem tem **Gerenciar Cargos** pode pedir mexida em cargo (Administrador/dono pode tudo), falando com ela — os pedidos comuns funcionam mesmo com a cota da IA estourada:
  - `!ia cria um canal de texto chamado avisos na categoria Eventos`
  - `@Brasil Origins cria categoria Eventos`
  - `@Brasil Origins muda o tópico desse canal para regras do evento`
  - `@Brasil Origins coloca slowmode de 5 segundos nesse canal`
  - `@Brasil Origins tranca esse canal` / `destranca esse canal`
  - `@Brasil Origins move o canal avisos para categoria Geral`
  - `@Brasil Origins cria o cargo VIP na cor roxa`
  - `@Brasil Origins muda a cor do cargo VIP para azul`
  - `@Brasil Origins deixa o cargo VIP separado`
  - `@Brasil Origins renomeia o canal chat-br para conversa`
  - `@Brasil Origins dá o cargo VIP para @fulano`
- Só quem tem permissão consegue — qualquer outra pessoa recebe um "não pode".
- Limite do Discord: o bot não consegue mexer em cargos acima do cargo dele, nem no cargo de dono, nem dar cargo de Administrador para ninguém. O cargo do bot precisa estar no topo, acima dos cargos que ela vai mexer.

## Tickets — parceria, suporte, etc.

- No painel de setup (`!setup`), tem o botão **🎫 Tickets**: escolhe o canal onde vai o painel de tickets e o cargo de suporte (quem vê e responde os tickets), depois clica em "Criar painel de tickets".
- O painel tem 4 botões: **Parceria**, **Suporte**, **Denúncia** e **Outros**. Quando alguém clica, ela abre um canal privado só pra essa pessoa e a staff, na categoria "Tickets".
- Dentro do ticket ela conversa direto com a pessoa, sem precisar marcarem ela — pergunta os detalhes da parceria, tenta resolver o suporte e chama a staff quando precisa.
- Também dá pra abrir por comando: `!ticket parceria quero fazer parceria com meu servidor`
- Para fechar: botão **🔒 Fechar ticket** dentro do ticket, ou `!fechar` (só quem abriu ou a staff).

## Setup — criar/refazer canais e criar/modificar cargos

- `!setup` — só quem tem permissão de **Gerenciar Servidor**. Mostra uma lista para escolher qual chat vai ser o canal de setup dela.
- `!setup #canal` — define direto aquele canal como setup.
- No canal de setup, ela posta um painel com 4 botões (só a staff consegue usar):
  - **Criar canal** — cria um canal de texto ou de voz, com categoria opcional
  - **Refazer canal** — escolhe um canal, apaga ele e cria um novo igual, com as mesmas permissões
  - **Criar cargo** — cria um cargo novo, com nome e cor
  - **Modificar cargo** — escolhe um cargo e muda o nome e a cor dele

Para isso funcionar, o bot precisa das permissões **Gerenciar Canais** e **Gerenciar Cargos** no servidor, e o cargo do bot precisa estar acima dos cargos que ele vai mexer, na lista de cargos do servidor. Marca essas permissões no **OAuth2 > URL Generator** quando convidar o bot de novo, ou nas configurações do servidor, no cargo do bot.

## A IA dele

O bot usa o **Gemini 3.5 Flash Lite**, do Google — uma IA boa e rápida em
português. O modelo antigo, Gemini 2.5 Flash, foi tirado pelo Google para
usuários novos em 06/12/2026 (erro 404), por isso o bot agora usa o 3.5
Flash Lite primeiro e, se ele falhar, tenta o 2.0 Flash e o 1.5 Flash. A chave é grátis no plano do Google AI Studio, com limite
de uso por dia/minuto. Se passar do limite, o bot avisa que travou e
volta depois — ele não para de funcionar, os comandos `!ip`, `!site`
etc. continuam.

Para ligar a IA:

1. Abre https://aistudio.google.com/app/apikey e loga com a conta Google
2. Clica em **Create API key** e copia a chave
3. Coloca no `.env`, junto com o token do Discord:

```
DISCORD_TOKEN=cola_o_token_aqui
GEMINI_API_KEY=cola_a_chave_da_ia_aqui
```

**NUNCA manda a chave da IA no chat, igual ao token do Discord.**
Quem tiver ela pode usar a sua cota da IA.

Sem a `GEMINI_API_KEY`, o bot liga normal, mas só com as respostas
prontas — ele mesmo avisa que a IA tá desligada.

## Passo 1 — Criar o bot no Discord (você faz, precisa da sua conta)

1. Abre https://discord.com/developers/applications e loga
2. Clica em **New Application**, dá um nome (ex: `Brasil Origins Bot`) e cria
3. No menu da esquerda, vai em **Bot**
   - Clica em **Reset Token** e copia o token
   - **NUNCA manda esse token no chat, nem cola no site.** Quem tiver ele controla o bot.
   - Ativa **Message Content Intent** (e **Server Members Intent**, para as boas-vindas)
4. No menu, vai em **OAuth2 > URL Generator**
   - Em **Scopes**, marca `bot`
   - Em **Bot Permissions**, marca: Send Messages, Read Message History, Embed Links, Add Reactions
   - Copia a URL gerada embaixo, abre ela no navegador e escolhe o servidor **Brasil Origins #500** para convidar o bot

## Passo 2 — Rodar o bot

No computador ou celular com Python:

```bash
pip install -U discord.py python-dotenv
```

Cria um arquivo chamado `.env` na mesma pasta do `bot.py`, com:

```
DISCORD_TOKEN=cola_o_token_aqui
```

Depois roda:

```bash
python bot.py
```

Se aparecer `Bot online como ...`, deu certo. Enquanto o computador/celular
estiver ligado e o `bot.py` rodando, o bot fica online.

## Passo 3 — Deixar online 24h (opcional)

Rodar no seu PC só deixa ele online enquanto o PC estiver ligado.
Para ficar 24h, hospeda o código num serviço como Railway, Render ou Replit,
colocando o `DISCORD_TOKEN` nas variáveis de ambiente do serviço
(nunca no código e nunca no chat).

## Arquivos

- `bot.py` — o código do bot
- `requirements.txt` — as bibliotecas que ele precisa
- `.env` — **você cria**, com o token (não vai junto com o código)

## Para mudar depois

- Nome do bot: muda no Developer Portal, na aplicação
- Foto do bot: em **Bot**, no Developer Portal
- Comandos e respostas: edita o `bot.py` — me fala o que você quer que ele
  responda que eu ajusto o código

- **Backup e anti-raid:** `!backup` (ou botão 💾 Backup no `!setup`, só staff) salva todos os chats (estrutura, permissões, tópico, slowmode), cargos e as últimas 100 mensagens de cada chat num JSON no canal privado `#backup-do-bot` (mantém os 5 mais novos). `!restaurar_backup confirmar` recria categorias/cargos/canais que faltarem, sem apagar nada; mensagens ficam no arquivo (o Discord não deixa repostar como autor original). `!antiraid on|off|status` (botão 🛡️ Anti-raid no setup, ligado por padrão): entrada em massa (5+ contas em 10s) alerta a staff e coloca slowmode de 10s; spam, menção em massa e convite de outro servidor por conta nova têm a mensagem apagada e timeout de 5 min quando possível. Staff/dono são isentos.

- **Nomes bonitos:** `!nomes_bonitos` (botão ✨ no `!setup`, só staff) ou falando "refaz o nome de todos os chats pra deixar mais bonitos" renomeia todos os chats com emoji por tema (ex.: `chat-br` → `🇧🇷┃chat-br`), sem duplicar emoji e sem mexer no canal de memória, no de backup nem nos tickets.

- **Voltar pro primeiro backup:** `!backups` lista os backups salvos (1 = primeiro, mantém 20). Falando "volta pro primeiro backup" ou `!restaurar_backup primeiro confirmar` (ou número: `!restaurar_backup 2 confirmar`) ele volta chats (nome/tópico/slowmode/categoria) e cargos (nome/cor/separado/mencionável/permissões) pro backup escolhido e recria o que faltar, sem apagar nada. `!backups` é só com `!` porque o Discord limita 100 comandos slash.

- **Falar em call:** entra numa call e usa `!call entrar`, `!call falar oi pessoal`, `!call sair` (ou falando "entra na call e fala oi pessoal"). Usa a voz do `!voz`. Precisa PyNaCl + ffmpeg/libopus no servidor (requirements.txt + nixpacks.toml).
