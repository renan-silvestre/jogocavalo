# Jogo do Cavalo 🐎

Corrida de cavalos com apostas, feita em Python para o Projeto N2 de **Sistemas Operacionais**.
Cada cavalo é uma **thread**, e três **semáforos** controlam a largada, a ponte estreita e o pódio.
Os cavalos andam com física de verdade (estilo QWOP): as pernas empurram o chão, e às vezes eles tropeçam e caem.

> Inspirado no visual e na tela de apostas do [Horsey Game](https://store.steampowered.com/search/?term=Horsey%20Game) (Steam). O código e os sprites foram feitos para este trabalho.

## Jogar pelo executável (Windows)

Dê dois cliques em **`JogoDoCavalo.exe`**, na pasta raiz do projeto.

A janela se ajusta sozinha ao tamanho da tela. Se a parte de baixo ficar cortada (comum em notebook com zoom de tela), aperte **F11** para jogar em tela cheia.

- Não precisa instalar Python nem nenhuma biblioteca: tudo (código, sprites e fontes) está dentro do `.exe`.
- O arquivo funciona sozinho, então pode ser copiado para qualquer pasta, pen drive ou outro computador com Windows 64 bits.
- Na primeira vez, o Windows pode mostrar o aviso "O Windows protegeu o computador". Isso é normal para programas feitos em casa: clique em **Mais informações** e depois em **Executar assim mesmo**.

## Rodar pelo código (`main_qwop.py`)

1. Instale o **Python 3.10 ou mais novo** ([python.org](https://www.python.org/downloads/)). O jogo foi testado no Python 3.14.
2. Instale as bibliotecas:

   ```
   pip install pygame-ce pymunk
   ```

   - **pygame-ce** desenha a tela, lê o teclado e o mouse. Use a versão `pygame-ce` (e não `pygame`), porque ela tem suporte às versões novas do Python. No código o import continua sendo `import pygame`.
   - **pymunk** faz a física dos cavalos (corpo, pernas, gravidade e atrito).
   - `threading`, `time`, `random` e `math` já vêm com o Python.
3. Dentro da pasta do projeto, rode:

   ```
   python main_qwop.py
   ```

## Como jogar

| Tela | Ação |
|---|---|
| Aposta | Clique em **APOSTAR** na frente de um cavalo para escolher em quem apostar |
| Aposta | Use **+5 / +10 / +100**, ou clique na caixa do valor e digite a aposta |
| Aposta | **CORRER!** (ou ESPAÇO) começa a contagem **3, 2, 1, VAI!** |
| Corrida | **DESISTIR (R)**: termina a corrida e perde a aposta |
| Corrida | **TERMINAR (R)**: aparece depois que o seu cavalo chega, e mostra o resultado sem esperar os outros |
| Pódio | **NOVA CORRIDA** (ou R / ENTER) |
| Qualquer tela | **F11** liga/desliga a tela cheia; **ESC** sai da tela cheia |

A chance é de **5 pra 1**: se o seu cavalo chegar em 1º, você ganha 5 vezes o valor apostado.
Cada corrida sorteia o tamanho da pista, a posição da ponte, os nomes e a aparência dos cavalos.

## Threads e semáforos

| Onde | Semáforo | O que faz |
|---|---|---|
| Largada | `Semaphore(0)` | Todas as threads esperam no `acquire()` até o "VAI!" da contagem chamar `release(5)` |
| Ponte (gargalo) | `Semaphore(BOTTLENECK_SIZE)` | Só cabem N cavalos na ponte; os outros esperam na fila (mostrada na tela) |
| Pódio | `Semaphore(1)` | Exclusão mútua: só uma thread mexe na lista de chegada por vez |

- Cada cavalo roda o método `Horse.run()` numa thread própria (`daemon=True`).
- **Só a thread principal desenha e roda a física**, porque o pygame e o pymunk não são seguros para várias threads ao mesmo tempo. As threads dos cavalos só escrevem comandos simples (correr, parar, levantar), e a thread principal aplica esses comandos.
- Ao começar uma nova corrida, `new_race()` avisa as threads antigas para pararem (`cancelled`), acorda quem estiver preso esperando um semáforo e usa `join()` para esperar todas terminarem antes de criar as novas.

## Estrutura das pastas

```
JogoDoCavalo.exe     executável pronto (Windows)
main_qwop.py         código do jogo
sprites/             imagens (fundo, partes do cavalo, ponte, placas)
fonts/               fonte pixel Silkscreen (licença livre OFL, em fonts/OFL-*.txt)
versoes_antigas/     versões anteriores do jogo, guardadas como histórico
```

As versões antigas usam caminhos como `sprites/...`, então devem ser rodadas a partir da pasta raiz, por exemplo `python versoes_antigas/main.py`.

## Créditos

- **Inspiração:** Horsey Game (Steam), no estilo visual (2D chapado, pixel art, cavalos empilhados nas raias) e no painel de apostas.
- **Física desengonçada:** ideia vinda do jogo QWOP.
- **Fonte:** Silkscreen, de Jason Kottke, sob a licença SIL Open Font License (`fonts/OFL-Silkscreen.txt`).

## Gerar o executável de novo

Depois de mudar o código, o `.exe` precisa ser gerado outra vez:

```
pip install pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name JogoDoCavalo --distpath . --add-data "sprites;sprites" --add-data "fonts;fonts" main_qwop.py
```

O `.exe` novo aparece na pasta raiz. As pastas `build/` e o arquivo `.spec`, que o PyInstaller cria, podem ser apagados.
