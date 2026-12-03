import pygame
import math
import threading
import time
import random

WIDTH, HEIGHT = 480, 270   # mockup size
SCALE = 3                  # 1440x810 na tela
NOSE = 70   # distancia pra chegar no focinho do cavalo
BOTTLENECK_START = 700
BOTTLENECK_END = 1000
BOTTLENECK_SIZE = 3   # quantos cavalos cabem na ponte ao mesmo tempo

ODDS = 5   # chance de 5 pra 1: quem acerta ganha 5x o valor apostado
# nomes de pássaros: a cada corrida são sorteados 5 diferentes
NAMES = [
    "BEM-TE-VI", "SABIÁ", "JOÃO-DE-BARRO", "QUERO-QUERO", "TICO-TICO", "SERIEMA",
    "CARCARÁ", "CURIÓ", "CORRUÍRA", "SANHAÇO", "TESOURINHA", "MÃE-DA-LUA", "SACI",
    "TEM-FARINHA-AÍ", "BALANÇA-RABO-LEITOSO", "BACURAU-ORELHUDO", "FIM-FIM",
    "MARIA-CAVALEIRA", "BICO-DE-LACRE", "CHUPA-DENTE", "PULA-PULA", "JOÃO-BOBO",
    "FOGO-APAGOU", "PITIGUARI", "BIGODINHO", "FURA-BARREIRA", "GRALHA-PICAÇA",
    "FERREIRINHO-RELÓGIO", "LAVADEIRA-MASCARADA", "ARAPAÇU-DE-BICO-TORTO",
]
COLORS = [(60, 90, 230), (40, 180, 60), (230, 50, 80), (200, 160, 0), (190, 60, 200)]

pygame.init()
window = pygame.display.set_mode((WIDTH * SCALE, HEIGHT * SCALE))
screen = pygame.Surface((WIDTH, HEIGHT))   # draw here, at the small size
clock = pygame.time.Clock()

background = pygame.image.load("sprites/fundo.png").convert()
body_img = pygame.image.load("sprites/corpo.png")
head_img = pygame.image.load("sprites/cabeca.png")
leg_img = pygame.image.load("sprites/perna.png")
neck_img = pygame.image.load("sprites/pescoco.png")
tail_img = pygame.image.load("sprites/rabo.png")
bridge_img = pygame.image.load("sprites/ponte.png").convert_alpha()
bridge_img = pygame.transform.scale(bridge_img, (BOTTLENECK_END - BOTTLENECK_START, bridge_img.get_height()))   # estica a ponte pro tamanho do gargalo
sign_img = pygame.image.load("sprites/placa.png").convert_alpha()
distance_sign_img = pygame.image.load("sprites/placa_seta.png").convert_alpha()

FONT = "fonts/Silkscreen-Bold.ttf"   # fonte pixel (tamanhos múltiplos de 8 ficam nítidos)
font_small = pygame.font.Font(FONT, 8)
font_medium = pygame.font.Font(FONT, 16)
font_big = pygame.font.Font(FONT, 32)

def draw_text(text, font, color, center):   # escreve um texto centralizado, com sombra preta
    shadow = font.render(text, False, (0, 0, 0))
    image = font.render(text, False, color)
    rect = image.get_rect(center=center)
    screen.blit(shadow, rect.move(1, 1))
    screen.blit(image, rect)

def blit_rotated(surf, img, pivot, origin, angle):  #gira a peça em torno do pivô
    # origin: that same point inside the image
    rect = img.get_rect(topleft=(pivot[0] - origin[0], pivot[1] - origin[1]))
    offset = pygame.math.Vector2(pivot) - rect.center
    rotated = pygame.transform.rotate(img, angle)
    new_center = pygame.math.Vector2(pivot) - offset.rotate(-angle)
    surf.blit(rotated, rotated.get_rect(center=new_center))
 
track_tile = background.subsurface((291, 0, 189, HEIGHT)) #pegar o fundo dps da linha inicial

class Horse:
    def __init__(self, number, name):
        self.number = number
        self.name = name
        self.color = COLORS[number - 1]
        self.x = 184
        self.y = 7 + 40 * number
        self.speed = random.uniform(1.2, 1.6)
        self.bottleneck = "before" #antes de entrar no gargalo"
        self.cancelled = False   # vira True quando a corrida é reiniciada no meio

    def run(self):
        start_gate.acquire() # como é 0, a thread espera
        while self.x + NOSE < finish_line:
            if self.cancelled:   # corrida reiniciada: a thread sai antes de mexer em qualquer semáforo
                return
            if self.bottleneck == "before" and BOTTLENECK_START < self.x + NOSE < BOTTLENECK_END:
                bottleneck.acquire()
                self.bottleneck = "inside"
            elif self.bottleneck == "inside" and self.x + NOSE > BOTTLENECK_END: 
                bottleneck.release()
                self.bottleneck = "after"
                
            
            self.x += self.speed * random.uniform(0.6, 1.4)
            time.sleep(1 / 60)
        podium_lock.acquire()   #semáforo do pódio
        podium.append(self)
        print(len(podium))
        podium_lock.release()   #se nunca liberasse seria um deadlock
        
            
# ---------- aposta ----------
money = 100
bet = 10
chosen = None        # cavalo escolhido pra apostar
typing = False       # True quando a caixa da aposta foi clicada
state = "bet"        # "bet" (tela de aposta) ou "race" (corrida)
paid = False         # pra pagar a aposta só uma vez
result_text = ""

# ---------- corrida ----------
horses = []
threads = []
finished = []   # cópia do pódio, lida a cada frame

def new_race():
    global horses, threads, podium, start_gate, podium_lock, bottleneck, finish_line
    global money, bet, chosen, state, paid, result_text, typing

    # 1) para as threads da corrida anterior (se tiver uma)
    for horse in horses:
        horse.cancelled = True
    if horses:
        start_gate.release(len(horses))   # acorda quem estiver preso num acquire, pra ele ver o cancelled e sair
        bottleneck.release(len(horses))
    for thread in threads:
        thread.join(timeout=1)   # join = espera a thread terminar
    if money <= 0:
        money = 100    # faliu: ganha dinheiro de novo

    # 2) pista de tamanho aleatório. Os postes da cerca ficam a cada 63 px a partir do x 498,
    #    então a chegada fica sempre no meio entre dois postes
    finish_line = 498 + 63 * random.randint(13, 32) + 28

    # 3) semáforos novos (os antigos podem ter ficado com vagas sobrando)
    start_gate = threading.Semaphore(0)   # portão fechado
    podium_lock = threading.Semaphore(1)    #semáforo para só 1 cavalo alterar a lista do pódio por vez
    bottleneck = threading.Semaphore(BOTTLENECK_SIZE) # semáforo do gargalo
    podium = []

    # 4) cavalos e threads novos
    names = random.sample(NAMES, 5)   # 5 nomes diferentes sorteados da lista
    horses = [Horse(1, names[0]), Horse(2, names[1]), Horse(3, names[2]), Horse(4, names[3]), Horse(5, names[4])]
    threads = []
    for horse in horses:
        horse_thread = threading.Thread(target=horse.run, daemon=True) # threads, daemon pra thread acabar quando o programa acabar
        horse_thread.start()
        threads.append(horse_thread)

    # 5) volta pra tela de aposta
    chosen = None
    state = "bet"
    paid = False
    result_text = ""
    typing = False
    bet = min(bet, money)

new_race()

def restart_button():   # botão de nova corrida: grande no pódio, pequeno durante a corrida
    if len(finished) == len(horses):
        return pygame.Rect(150, 232, 180, 22)
    return pygame.Rect(368, 254, 108, 14)

# retângulos clicáveis (em pixels da tela pequena, 480x270)
bet_box = pygame.Rect(372, 112, 96, 22)
add_buttons = [(5, pygame.Rect(372, 142, 28, 16)), (10, pygame.Rect(404, 142, 30, 16)), (100, pygame.Rect(438, 142, 30, 16))]
race_button = pygame.Rect(366, 226, 108, 26)

LANE_CENTERS = [81, 121, 161, 201, 233]   # meio de cada raia (a última é mais baixa por causa da cerca)

def lane_center(horse):   # meio da raia do cavalo
    return LANE_CENTERS[horse.number - 1]

def bet_arrow(horse):     # área clicável da seta "APOSTAR" na frente do cavalo
    return pygame.Rect(278, lane_center(horse) - 8, 74, 16)

def can_start():
    return chosen is not None and 0 < bet <= money

def start_race():
    global money, state
    if can_start():
        money -= bet
        state = "race"
        start_gate.release(5) #5 vagas para as 5 threads

def name_font(name, max_width):   # fonte grande se o nome couber, senão a pequena
    if font_medium.size(name)[0] <= max_width:
        return font_medium
    return font_small

def split_name(name, max_width):   # quebra nomes compridos em 2 linhas, no hífen mais perto do meio
    if font_small.size(name)[0] <= max_width or "-" not in name:
        return [name]
    hyphens = [i for i, letter in enumerate(name) if letter == "-"]
    cut = min(hyphens, key=lambda i: abs(i - len(name) // 2))
    return [name[:cut + 1], name[cut + 1:]]

def draw_bet_screen():
    # nomes dos cavalos nas raias
    for horse in horses:
        font = name_font(horse.name, 145)
        lines = split_name(horse.name, 145) if font == font_small else [horse.name]   # muito comprido: 2 linhas
        for i, line in enumerate(lines):
            y = lane_center(horse) + (i * 10 - 5 if len(lines) == 2 else 0)
            name = font.render(line, False, horse.color)
            screen.blit(name, name.get_rect(midright=(150, y)))

    # setas "APOSTAR"
    for horse in horses:
        r = bet_arrow(horse)
        points = [(r.left, r.centery), (r.left + 8, r.top), (r.right, r.top), (r.right, r.bottom), (r.left + 8, r.bottom)]
        if horse == chosen:   # seta escolhida fica branca com contorno
            pygame.draw.polygon(screen, (255, 255, 255), points)
            pygame.draw.polygon(screen, (0, 0, 0), points, 1)
            label = font_small.render("APOSTAR", False, horse.color)
            screen.blit(label, label.get_rect(center=(r.centerx + 4, r.centery)))
        else:
            pygame.draw.polygon(screen, horse.color, points)
            draw_text("APOSTAR", font_small, (255, 255, 255), (r.centerx + 4, r.centery))

    # painel da direita
    pygame.draw.rect(screen, (170, 70, 200), (360, 0, 120, HEIGHT))
    pygame.draw.rect(screen, (110, 40, 140), (360, 0, 120, HEIGHT), 2)
    draw_text("APOSTAS", font_medium, (255, 255, 0), (420, 14))
    draw_text("DINHEIRO", font_small, (255, 255, 255), (420, 34))
    draw_text(f"${money}", font_medium, (120, 255, 120), (420, 50))

    if chosen is None:
        draw_text("ESCOLHA UM", font_small, (255, 255, 255), (420, 74))
        draw_text("CAVALO", font_small, (255, 255, 255), (420, 88))
    else:
        lines = split_name(chosen.name, 112)
        draw_text("CAVALO", font_small, (255, 255, 255), (420, 70 if len(lines) == 2 else 74))
        for i, line in enumerate(lines):
            y = 84 + i * 10 if len(lines) == 2 else 88
            draw_text(line, font_small, (255, 255, 0), (420, y))

    # caixa da aposta (clicável pra digitar)
    draw_text("SUA APOSTA", font_small, (255, 255, 255), (420, 104))
    pygame.draw.rect(screen, (255, 255, 255) if typing else (40, 170, 150), bet_box)
    pygame.draw.rect(screen, (255, 255, 0) if typing else (20, 100, 90), bet_box, 2)
    bet_label = f"${bet}"
    if typing and pygame.time.get_ticks() // 400 % 2 == 0:   # cursor piscando
        bet_label += "|"
    color = (0, 0, 0) if typing else (255, 255, 120)
    label = font_medium.render(bet_label, False, color)
    screen.blit(label, label.get_rect(center=bet_box.center))

    # botões +5, +10, +100
    for amount, r in add_buttons:
        pygame.draw.rect(screen, (255, 230, 80), r)
        pygame.draw.rect(screen, (150, 110, 0), r, 1)
        label = font_small.render(f"+{amount}", False, (0, 0, 0))
        screen.blit(label, label.get_rect(center=r.center))

    draw_text(f"CHANCE {ODDS} PRA 1", font_small, (255, 255, 255), (420, 178))
    draw_text(f"PRÊMIO: ${bet * ODDS}", font_small, (255, 255, 0), (420, 194))
    if bet > money:
        draw_text("SEM DINHEIRO!", font_small, (255, 120, 120), (420, 212))

    # botão de começar a corrida
    button_color = (60, 200, 80) if can_start() else (120, 120, 120)
    pygame.draw.rect(screen, button_color, race_button)
    pygame.draw.rect(screen, (0, 0, 0), race_button, 2)
    draw_text("CORRER!", font_medium, (255, 255, 255), race_button.center)

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.MOUSEBUTTONDOWN and state == "bet":
            mouse = (event.pos[0] // SCALE, event.pos[1] // SCALE)   # a janela é 3x maior que a tela pequena
            typing = bet_box.collidepoint(mouse)
            for horse in horses:
                if bet_arrow(horse).collidepoint(mouse):
                    chosen = horse
            for amount, r in add_buttons:
                if r.collidepoint(mouse):
                    bet = min(money, bet + amount)
            if race_button.collidepoint(mouse):
                start_race()

        elif event.type == pygame.MOUSEBUTTONDOWN and state == "race":
            mouse = (event.pos[0] // SCALE, event.pos[1] // SCALE)
            if restart_button().collidepoint(mouse):
                new_race()

        if event.type == pygame.KEYDOWN and state == "race":
            if event.key in (pygame.K_r, pygame.K_RETURN):   # R ou ENTER: nova corrida
                new_race()

        elif event.type == pygame.KEYDOWN and state == "bet":
            if typing:   # digitando o valor da aposta
                if event.unicode.isdigit():
                    bet = min(money, bet * 10 + int(event.unicode))
                elif event.key == pygame.K_BACKSPACE:
                    bet = bet // 10
                elif event.key == pygame.K_RETURN:
                    typing = False
            elif event.key == pygame.K_SPACE:
                start_race()

        if event.type == pygame.QUIT:
            running = False

    followed = chosen if chosen is not None else horses[0]   # a câmera segue o cavalo da aposta
    camera_x = max(0, followed.x - 184)   # começa em 0 dps segue o cavalo
    finish_x = finish_line - camera_x


    screen.blit(background, (-camera_x, 0))
    x = WIDTH - camera_x    #repetir o fundo
    while x < WIDTH:
        screen.blit(track_tile, (x,0))
        x += track_tile.get_width()

    screen.blit(bridge_img, (BOTTLENECK_START - camera_x, 50))   # ponte do gargalo (começa no y 50, um pouco no céu)

    # placa antes da ponte
    sign_x = BOTTLENECK_START - 90 - camera_x
    screen.blit(sign_img, (sign_x, 62 - sign_img.get_height()))
    sign_text = font_small.render(f"{BOTTLENECK_SIZE} POR VEZ", False, (180, 40, 40))
    screen.blit(sign_text, sign_text.get_rect(center=(sign_x + 32, 15)))

    # placa de seta na largada, com o tamanho da pista
    distance_x = 276 - camera_x
    screen.blit(distance_sign_img, (distance_x, 62 - distance_sign_img.get_height()))
    distance_text = font_small.render(f"{finish_line - (184 + NOSE)} M", False, (90, 30, 0))
    screen.blit(distance_text, distance_text.get_rect(center=(distance_x + 38, 38)))

    # contador do gargalo: quantos estão na ponte e quantos esperam na fila
    inside = sum(1 for horse in horses if horse.bottleneck == "inside")
    in_line = sum(1 for horse in horses if horse.bottleneck == "before" and horse.x + NOSE > BOTTLENECK_START)
    bridge_left = max(BOTTLENECK_START - camera_x, 0)          # parte da ponte que aparece na tela
    bridge_right = min(BOTTLENECK_END - camera_x, WIDTH)
    if bridge_right - bridge_left > 120:   # só escreve quando dá pra ver bem a ponte (senão fica em cima da placa)
        text_x = max(60, min((bridge_left + bridge_right) // 2, WIDTH - 60))
        color = (255, 80, 80) if inside == BOTTLENECK_SIZE else (255, 255, 255)   # vermelho quando lotada
        draw_text(f"GARGALO {inside}/{BOTTLENECK_SIZE}", font_small, color, (text_x, 20))
        if in_line > 0:
            draw_text(f"FILA: {in_line}", font_small, (255, 255, 255), (text_x, 36))

    for y in range(62, HEIGHT, 4):  # linha de chegada xadrez (2 colunas de quadrados de 4 px)
        for column in range(2):
            if (y // 4 + column) % 2 == 0:
                color = (0, 0, 0)
            else:
                color = (255, 255, 255)
            pygame.draw.rect(screen, color, (finish_x + column * 4, y, 4, 4))
    
    pygame.draw.rect(screen, (143, 86, 59), (finish_x, 245, 8, 5))  #redesenhar a cerca


    
    for horse in horses:
        draw_x = horse.x - camera_x

        angle = math.sin(pygame.time.get_ticks() / (650/horse.speed)) * 15 * horse.speed
        
        # neck pivo
        neck_angle = angle - 30
        neck_pivot = pygame.math.Vector2(draw_x + 47, horse.y + 3)
        neck_tip = neck_pivot + pygame.math.Vector2(0, -15).rotate(-neck_angle)
        # leg pivo
        leg_angle = angle
        leg_pivot = pygame.math.Vector2(draw_x + 2, horse.y + 22)
    
        screen.blit(body_img, (draw_x, horse.y))
        screen.blit(leg_img, (draw_x, horse.y + 24))
        screen.blit(leg_img, (draw_x + 39, horse.y + 24))
        screen.blit(tail_img, (draw_x - 25, horse.y))
        blit_rotated(screen, neck_img, neck_pivot, (4, 15), neck_angle)
        blit_rotated(screen, head_img, neck_tip, (4, 11), neck_angle)

    # pódio: a thread principal só lê a lista, mas usa o mesmo semáforo pra ler uma cópia segura
    podium_lock.acquire()
    finished = list(podium)
    podium_lock.release()

    if state == "bet":
        draw_bet_screen()
    else:
        hud = f"APOSTA: ${bet} NO {chosen.name}"
        draw_text(hud, font_small, (255, 255, 0), (4 + font_small.size(hud)[0] // 2, 260))   # alinhado à esquerda
        if len(finished) < len(horses):   # botão pequeno de desistir durante a corrida (a aposta é perdida)
            r = restart_button()
            pygame.draw.rect(screen, (60, 60, 60), r)
            pygame.draw.rect(screen, (0, 0, 0), r, 1)
            draw_text("DESISTIR (R)", font_small, (255, 255, 255), r.center)

    if len(finished) == len(horses):   # todos chegaram
        if not paid:   # paga a aposta uma vez só
            paid = True
            if finished[0] == chosen:
                money += bet + bet * ODDS   # devolve a aposta + o prêmio
                result_text = f"VOCÊ GANHOU ${bet * ODDS}!"
            else:
                result_text = f"VOCÊ PERDEU ${bet}"

        dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dark.fill((0, 0, 0, 150))
        screen.blit(dark, (0, 0))
        draw_text("PÓDIO", font_big, (255, 255, 0), (WIDTH // 2, 50))
        for place in range(3):
            horse = finished[place]
            draw_text(f"{place + 1}.  {horse.name}", font_medium, horse.color, (WIDTH // 2, 95 + place * 24))
        draw_text(result_text, font_medium, (255, 255, 255), (WIDTH // 2, 185))
        draw_text(f"DINHEIRO: ${money}", font_medium, (120, 255, 120), (WIDTH // 2, 210))

        r = restart_button()   # botão grande de nova corrida no pódio
        pygame.draw.rect(screen, (60, 200, 80), r)
        pygame.draw.rect(screen, (0, 0, 0), r, 2)
        draw_text("NOVA CORRIDA", font_medium, (255, 255, 255), r.center)

 
 
    # scale the small screen up to the window size, without blurring
    window.blit(pygame.transform.scale(screen, window.get_size()), (0, 0))
    pygame.display.flip()
    clock.tick(60)   # 60 fps

pygame.quit()