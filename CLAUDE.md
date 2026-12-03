# Jogo de corrida de cavalos (threads e semáforos)

Trabalho de faculdade (Projeto N2, disciplina de Sistemas Operacionais): um jogo simples em Python que use threads e semáforos. Apresentação em sala em 03/12/2026.

## Requisitos da professora
- Obrigatório usar threads e semáforos. Ela também pediu que o jogo mostre **concorrência e sincronização**.
- O foco é Sistemas Operacionais: interface gráfica e imagens **não** são o principal.
- O jogo precisa estar funcionando na apresentação (computador próprio ou nuvem).
- Apresentação:
  - "Venda" do jogo (pitch) com slides, com entusiasmo.
  - Tema, objetivo e funcionamento do jogo.
  - Explicação detalhada do código: bibliotecas usadas, implementação das threads e uso dos semáforos.

## Stack
- Python + pygame (pymunk só se der tempo, ver "Física").
- Sprites feitos no LibreSprite.

## Visual
- Inspirado no Horsey Game (Steam): 2D chapado, cores fortes, pixel art simples, fonte pixelada (Press Start 2P ou Silkscreen), cavalos com nomes.
- Resolução interna 480x270, ampliada sem suavização. No `main_qwop.py` a janela usa `pygame.SCALED` (o pygame escolhe o maior tamanho que cabe no monitor e converte o mouse sozinho; `event.pos` já vem em pixels do jogo). F11 alterna tela cheia, ESC sai dela.
- Mockup feito no LibreSprite em 480x270: céu, arquibancada com plateia colorida, 5 faixas, linha de chegada, cerca embaixo.
- O cavalo é feito de peças separadas, cada uma girada pelo código:
  - Sprites PNG (têm detalhe): corpo com pano/número, cabeça.
  - Formas simples (pescoço, pernas, rabo) podem ser polígonos desenhados direto no código.
  - Peças são desenhadas retas no editor; o ângulo é sempre do código.
- O Horsey Game amplia as peças antes de girar, por isso as bordas giradas são lisas. A renderização ainda vai precisar ser ajustada pra isso quando as peças começarem a girar.

## Threads e semáforos
- Cada cavalo é uma thread (daemon=True).
- Largada: semáforo começando em 0 segura todos os cavalos até o "VAI!" liberar todos.
- Pódio: semáforo com valor 1 protege a lista de colocações.
- Gargalo: trecho estreito da pista com semáforo de valor 2 (só 2 cavalos passam por vez). Mostrar na tela, tipo "GARGALO 2/2", com os cavalos esperando na fila.
- Só a thread principal desenha. As threads dos cavalos só atualizam o estado compartilhado.

## Física
- Plano B primeiro (base do jogo): pernas girando com seno, tropeços aleatórios (girar o sprite e pausar a thread um tempo).
- Plano A opcional, só se sobrar tempo: física estilo QWOP com pymunk (PivotJoint + SimpleMotor). A física roda no loop principal e as threads só decidem os comandos.

## Ideias pra depois (só se sobrar tempo, depois dos semáforos)
**Feito no `main_qwop.py`** (função `make_look()`): pelagem, crina, manchas (liso/pintado/malhado), meias brancas, listra na cara e proporções exageradas de todas as partes (corpo 0,7–1,55 x 0,7–1,4; pernas 0,55–1,4 de comprimento e 0,8–1,6 de grossura; pescoço 0,5–2,2; cabeça 0,7–1,7; rabo 0,6–1,8). Corpo e pernas mudam também na física (caixa do corpo, quadris, comprimento do palito, altura inicial pra pata ficar no chão); o peso do corpo é sempre 3 e perna comprida gira mais devagar (`leg_force / leg_scale ** 1.2`), senão gordos/pernas de pau não terminavam a corrida. O `main_qwop.py` agora também tem o detector de cavalo travado. Nele a ponte é mais curta (`BRIDGE_LENGTH = 210`) e fica no meio da pista, sorteada entre 45% e 55% do caminho (`bottleneck_start`/`bottleneck_end` viraram variáveis de cada corrida): perto da largada os 5 chegavam juntos e os 2 últimos sempre esperavam ~6 s. Os sprites são recoloridos pixel a pixel pela cor original (pelo `(143,86,59)`, crina/cascos pretos). Ainda não feito: várias versões de cada peça.
Cavalos gerados aleatoriamente, diferentes a cada corrida (tudo sorteado no `__init__`, nunca a cada frame):
- Nome: juntar palavras sorteadas de duas listas.
- Cor: desenhar as peças em tons de cinza e pintar uma cópia com `fill(cor, special_flags=pygame.BLEND_RGB_MULT)`.
- Formato: várias versões de cada peça (ex.: 3 cabeças, 3 corpos) sorteadas com `random.choice`, cada uma com o próprio ponto de encaixe.
- Proporção: esticar sprites com `pygame.transform.scale` (pescoço comprido, corpo gordo), sem exagerar.
- Manchas: sprites de mancha sorteados por cima do corpo.

## Escopo
Uma tela de corrida, uma aposta simples antes da largada e o pódio. Sem coleção, cruzamento ou loja.

## Estado atual
- **O jogo é o `main_qwop.py`** (é o que vai ser apresentado). As outras versões foram pra `versoes_antigas/` (rodar a partir da raiz, ex.: `python versoes_antigas/main.py`). O `index.html` (projeto antigo em JS) foi apagado. Tem um `README.md` explicando como rodar.
- `versoes_antigas/main.py`: a versão feita passo a passo (threads e semáforos escritos na mão).
  - Pronto: 5 cavalos, cada um numa thread; largada (semáforo 0); pódio (semáforo 1, na tela); gargalo na ponte (semáforo de 3 vagas, com "GARGALO n/3", fila e placa "3 POR VEZ"); tela de aposta estilo Horsey (chance 5 pra 1); fonte pixel Silkscreen; pista de tamanho aleatório com placa de seta; câmera segue o cavalo da aposta; nova corrida no pódio; desistir durante a corrida (R, perde a aposta).
  - Nova corrida: `new_race()` marca os cavalos antigos como `cancelled`, acorda quem está preso nos semáforos, espera as threads terminarem com `join()` e só então cria semáforos, cavalos e threads novos.
- `main_qwop.py`: cópia do `main.py` com o Plano A (física pymunk). Cada cavalo tem o próprio `pymunk.Space`; corpo + 4 pernas-palito com `PivotJoint`, `RotaryLimitJoint` e `SimpleMotor`. Propulsão estilo QWOP: a pata que empurra tem atrito alto e a que volta tem atrito ~0. A thread do cavalo só escreve comandos (`command`, `direction`, `want_reset`); a thread principal aplica nos motores, roda a física e copia a posição pra `horse.x`. Tropeço = pernas aleatórias; se cair (>70°), a thread espera 5 s (`FALL_WAIT`) e pede pra levantar. Velocidade ~50 px/s (força 2,5–2,8, meio passo 0,28–0,30 s); corrida de ~30–40 s. Precisa de `pip install pymunk`.
- `versoes_antigas/main_qwop2.py`: igual ao `main_qwop.py`, mas sem tropeço sorteado: as quedas vêm só da física (pernas girando ~52° com `LEG_SWING = 0.9`, força 6,7–7,3 e passos irregulares com `IRREGULAR = 0.3`) e de **pedrinhas na pista** (`pymunk.Circle` estático no chão de cada raia, raio até `ROCK_SIZE = 3`, uma a cada `ROCK_GAP = (500, 900)` px, nenhuma na ponte; desenhadas por `draw_rocks`). ~1 a 6 quedas por corrida; corrida de ~55 s. Tem detector de cavalo travado (3 s sem andar 10 px = conta como queda).
- Executável: `JogoDoCavalo.exe` na raiz (PyInstaller). Pra gerar de novo depois de mudar o código: `python -m PyInstaller --noconfirm --onefile --windowed --name JogoDoCavalo --distpath . --add-data "sprites;sprites" --add-data "fonts;fonts" main_qwop.py` (depois pode apagar `build/` e o `.spec`). O `os.chdir(sys._MEIPASS ...)` no topo do `main_qwop.py` é o que faz o .exe achar os sprites e as fontes.
- `versoes_antigas/full_game.py`: versão completa de referência, feita com o Claude. Serve de "gabarito" pro visual.