import pygame
import math
import threading
import time
import random
import os
import sys
import pymunk   # física (pip install pymunk)

# faz os caminhos "sprites/..." e "fonts/..." funcionarem tanto rodando o .py quanto o .exe
# (o .exe do PyInstaller extrai os arquivos numa pasta temporária, guardada em sys._MEIPASS)
os.chdir(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))))

WIDTH, HEIGHT = 480, 270   # mockup size
NOSE = 70   # distancia pra chegar no focinho do cavalo
BRIDGE_LENGTH = 210   # comprimento da ponte (a posição é sorteada a cada corrida, no meio da pista)
BOTTLENECK_SIZE = 2   # quantos cavalos cabem na ponte ao mesmo tempo

ODDS = 5   # chance de 5 pra 1: quem acerta ganha 5x o valor apostado
# nomes de pássaros: a cada corrida são sorteados 5 diferentes
NAMES = [
    "BEM-TE-VI", "SABIÁ", "JOÃO-DE-BARRO", "QUERO-QUERO", "TICO-TICO", "SERIEMA",
    "CARCARÁ", "CURIÓ", "CANÁRIO", "SANHAÇO", "TESOURINHA", "PARDAL", "BEIJA-FLOR",
    "TUCANO", "ARARA", "PERIQUITO", "MARITACA", "CORUJA", "GAVIÃO", "GARÇA",
    "PICA-PAU", "ANDORINHA", "ROLINHA", "AZULÃO", "PINTASSILGO", "SARACURA",
    "CORRUÍRA", "TEM-FARINHA-AÍ",
]
COLORS = [(60, 90, 230), (40, 180, 60), (230, 50, 80), (200, 160, 0), (190, 60, 200)]

pygame.init()
# SCALED: o pygame amplia a tela de 480x270 pro maior tamanho que cabe no monitor, sem borrar,
# e já converte a posição do mouse pra coordenadas do jogo. F11 alterna a tela cheia.
window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED)
pygame.display.set_caption("Jogo do Cavalo")
screen = pygame.Surface((WIDTH, HEIGHT))   # draw here, at the small size
clock = pygame.time.Clock()

background = pygame.image.load("sprites/fundo.png").convert()
body_img = pygame.image.load("sprites/corpo.png")
head_img = pygame.image.load("sprites/cabeca.png")
leg_img = pygame.image.load("sprites/perna.png")
neck_img = pygame.image.load("sprites/pescoco.png")
tail_img = pygame.image.load("sprites/rabo.png")
full_bridge = pygame.image.load("sprites/ponte.png").convert_alpha()
# ponte mais curta: corta o começo da imagem original e cola o último poste no final (sem esticar, pra não deformar as tábuas)
bridge_img = pygame.Surface((BRIDGE_LENGTH, full_bridge.get_height()), pygame.SRCALPHA)
bridge_img.blit(full_bridge, (0, 0), (0, 0, BRIDGE_LENGTH - 6, full_bridge.get_height()))
bridge_img.blit(full_bridge, (BRIDGE_LENGTH - 6, 0), (full_bridge.get_width() - 6, 0, 6, full_bridge.get_height()))
sign_img = pygame.image.load("sprites/placa.png").convert_alpha()
distance_sign_img = pygame.image.load("sprites/placa_seta.png").convert_alpha()

FONT = "fonts/Silkscreen-Bold.ttf"   # fonte pixel (tamanhos múltiplos de 8 ficam nítidos)
font_small = pygame.font.Font(FONT, 8)
font_medium = pygame.font.Font(FONT, 16)
font_big = pygame.font.Font(FONT, 32)
font_huge = pygame.font.Font(FONT, 64)   # contagem 3, 2, 1, VAI!

def draw_outlined(text, font, color, center, thickness=3):   # texto com contorno preto grosso (aparece em cima de qualquer cor)
    outline = font.render(text, False, (0, 0, 0))
    image = font.render(text, False, color)
    rect = image.get_rect(center=center)
    for dx in range(-thickness, thickness + 1):
        for dy in range(-thickness, thickness + 1):
            screen.blit(outline, rect.move(dx, dy))
    screen.blit(image, rect)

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
 
SKY = (95, 205, 228)   # azul do céu no fundo.png
background.set_colorkey(SKY)   # o céu do fundo fica transparente: as nuvens são desenhadas antes, atrás da arquibancada
track_tile = background.subsurface((291, 0, 189, HEIGHT)) #pegar o fundo dps da linha inicial
track_tile.set_colorkey(SKY)

# ---------- cerca na frente dos cavalos ----------
# O cavalo da última raia pisa abaixo da cerca, então a cerca precisa ser desenhada DEPOIS dos cavalos.
# Aqui separamos só os pixels marrons da cerca (barra e postes) numa camada com o resto transparente.
FENCE_TOP = 240   # a cerca fica do y 245 pra baixo
RAIL_COLORS = [(143, 86, 59), (100, 58, 38)]   # marrom da cerca e o marrom escuro do guarda-corpo da ponte

def front_layer(img, first_row):   # cópia só com os pixels da cerca, das linhas de baixo
    layer = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    for x in range(img.get_width()):
        for y in range(first_row, img.get_height()):
            pixel = img.get_at((x, y))
            if pixel.a and (pixel.r, pixel.g, pixel.b) in RAIL_COLORS:
                layer.set_at((x, y), pixel)
    return layer

fence_front = front_layer(background, FENCE_TOP)
fence_front_tile = fence_front.subsurface((291, 0, 189, HEIGHT))   # mesmo pedaço que se repete na pista
bridge_front = front_layer(bridge_img, FENCE_TOP - 50)             # guarda-corpo de baixo da ponte (a ponte começa no y 50)

def draw_fence_front(camera_x):
    bridge_left = bottleneck_start - camera_x
    bridge_right = bottleneck_end - camera_x
    # a cerca do fundo não aparece em cima da ponte (lá quem fica na frente é o guarda-corpo da ponte)
    for clip in (pygame.Rect(0, 0, max(0, bridge_left), HEIGHT), pygame.Rect(bridge_right, 0, max(0, WIDTH - bridge_right), HEIGHT)):
        screen.set_clip(clip)
        screen.blit(fence_front, (-camera_x, 0))
        x = WIDTH - camera_x
        while x < WIDTH:
            screen.blit(fence_front_tile, (x, 0))
            x += fence_front_tile.get_width()
    screen.set_clip(None)
    screen.blit(bridge_front, (bridge_left, 50))

# ---------- nuvens ----------
CLOUD_PARALLAX = 0.25   # as nuvens andam 4x mais devagar que a pista (parecem longe)
CLOUD_DRIFT = 4         # pixels por segundo que as nuvens andam sozinhas com o vento
CLOUD_SPAN = 1200       # largura da "faixa" de nuvens que se repete

def make_cloud(width):   # nuvem em pixel art: umas bolas brancas juntas, com a parte de baixo mais escura
    height = width // 2
    shape = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.ellipse(shape, (255, 255, 255), (0, height // 2, width, height // 2))   # base achatada
    for _ in range(3):   # "bolas" em cima da base
        r = random.randint(height // 4, height // 2)
        cx = random.randint(r, width - r)
        pygame.draw.circle(shape, (255, 255, 255), (cx, height - r - 2), r)
    for x in range(width):   # sombra azulada nas 3 linhas de baixo
        for y in range(height - 3, height):
            if shape.get_at((x, y)).a:
                shape.set_at((x, y), (215, 235, 245))
    return shape

clouds = []   # (x, y, imagem) espalhadas numa faixa de CLOUD_SPAN pixels
x = 0
while x < CLOUD_SPAN:
    clouds.append((x, random.randint(2, 30), make_cloud(random.randint(24, 56))))
    x += random.randint(110, 220)

def draw_sky(camera_x):
    screen.fill(SKY)
    drift = pygame.time.get_ticks() / 1000 * CLOUD_DRIFT
    for cloud_x, cloud_y, img in clouds:
        # posição com efeito de profundidade + vento; o % faz a faixa de nuvens se repetir pra sempre
        x = (cloud_x - camera_x * CLOUD_PARALLAX - drift) % CLOUD_SPAN - 60
        if x < WIDTH:
            screen.blit(img, (x, cloud_y))

# ---------- cavalos gerados aleatoriamente ----------
# Cada cavalo sorteia pelagem, crina, manchas, meias, listra na cara e tamanho do pescoço/rabo.
# As cópias pintadas dos sprites são feitas UMA vez, quando o cavalo é criado (nunca a cada frame).
COAT = (143, 86, 59)          # cor do pelo nos sprites originais
COAT_DARK = (90, 53, 35)      # sombra do pelo (dentro da orelha)
BLACK = (0, 0, 0)             # crina, rabo, cascos e focinho
WHITE_MARK = (240, 235, 225)  # cor das meias, da listra e das manchas claras

COATS = [
    (143, 86, 59),    # castanho
    (175, 92, 42),    # alazão
    (92, 58, 42),     # castanho escuro
    (55, 45, 42),     # preto
    (205, 165, 105),  # baio
    (225, 190, 95),   # palomino
    (165, 165, 160),  # tordilho
    (228, 222, 210),  # branco
]
MANES = [(0, 0, 0), (45, 30, 22), (240, 230, 190), (120, 118, 115)]   # preta, marrom, loira, grisalha

def shade(color, factor):   # cor mais clara (factor > 1) ou mais escura (factor < 1)
    return tuple(max(0, min(255, round(c * factor))) for c in color)

def paint(img, rule):   # copia o sprite trocando as cores: rule(x, y, cor) devolve a cor nova (ou None pra manter)
    new = img.copy()
    for x in range(new.get_width()):
        for y in range(new.get_height()):
            pixel = new.get_at((x, y))
            if pixel.a == 0:
                continue
            color = rule(x, y, (pixel.r, pixel.g, pixel.b))
            if color:
                new.set_at((x, y), (*color, pixel.a))
    return new

def make_look():
    coat = random.choice(COATS)
    mane = random.choice(MANES)

    # manchas no corpo: lista de círculos (x, y, raio)
    pattern = random.choice(["liso", "liso", "pintado", "malhado"])
    spot_color = random.choice([WHITE_MARK, shade(coat, 0.55)])
    if pattern == "pintado":
        spots = [(random.uniform(2, 46), random.uniform(2, 22), random.uniform(1.5, 3)) for _ in range(random.randint(4, 8))]
    elif pattern == "malhado":
        spots = [(random.uniform(4, 44), random.uniform(2, 22), random.uniform(5, 9)) for _ in range(random.randint(2, 3))]
    else:
        spots = []

    def body_rule(x, y, color):
        if color == COAT:
            for sx, sy, r in spots:
                if (x - sx) ** 2 + (y - sy) ** 2 <= r * r:
                    return spot_color
            return coat
        return None

    blaze = random.random() < 0.4   # listra branca na cara
    def head_rule(x, y, color):
        if color == COAT:
            if blaze and 19 <= x <= 26 and abs((y - 6) - (x - 19) * 0.9) <= 1:
                return WHITE_MARK
            return coat
        if color == COAT_DARK:
            return shade(coat, 0.63)
        if color == BLACK and x < 20 and (x, y) != (15, 8):   # crina (o preto da direita é o focinho e (15, 8) é a pupila)
            return mane
        return None

    def leg_rule(sock):
        def rule(x, y, color):
            if color == COAT:
                return WHITE_MARK if sock and y >= 14 else coat   # meia branca na parte de baixo da perna
            return None
        return rule

    # proporções exageradas: cada parte tem o próprio tamanho sorteado
    body_size = (round(48 * random.uniform(0.7, 1.55)), round(24 * random.uniform(0.7, 1.4)))   # comprido/curto, gordo/fino
    leg_scale = random.uniform(0.55, 1.4)       # de toquinho a perna de pau
    leg_thick = random.uniform(0.8, 1.6)        # perna fina ou grossa
    neck_scale = random.uniform(0.5, 2.2)       # de pescoço curtinho a girafa
    neck_thick = random.uniform(0.8, 1.6)
    head_scale = random.uniform(0.7, 1.7)
    head_stretch = random.uniform(0.85, 1.2)    # cabeça mais achatada ou mais alta
    tail_scale = random.uniform(0.6, 1.8)

    legs = []
    for i in range(4):
        leg = paint(leg_img, leg_rule(random.random() < 0.3))
        leg = pygame.transform.scale(leg, (round(9 * leg_thick), round(LEG_LENGTH * leg_scale)))
        if i in (1, 3):   # pernas do outro lado, mais escuras
            leg.fill((140, 140, 140), special_flags=pygame.BLEND_RGB_MULT)
        legs.append(leg)

    neck = paint(neck_img, lambda x, y, color: coat if color == COAT else None)
    neck = pygame.transform.scale(neck, (round(8 * neck_thick), round(16 * neck_scale)))
    head = paint(head_img, head_rule)
    head = pygame.transform.scale(head, (round(28 * head_scale), round(15 * head_scale * head_stretch)))
    tail = paint(tail_img, lambda x, y, color: mane if color == BLACK else None)
    tail = pygame.transform.scale(tail, (round(25 * tail_scale), round(15 * tail_scale)))

    return {
        "body": pygame.transform.scale(paint(body_img, body_rule), body_size),
        "body_size": body_size,
        "leg_scale": leg_scale,
        "legs": legs,
        "leg_origin": (round(4 * leg_thick), 0),      # encaixe da perna no quadril
        "head": head,
        "head_origin": (round(4 * head_scale), round(11 * head_scale * head_stretch)),
        "neck": neck,
        "neck_origin": (neck.get_width() // 2, neck.get_height() - 1),   # encaixe no corpo (parte de baixo do pescoço)
        "neck_length": neck.get_height() - 1,         # distância até onde a cabeça encaixa
        "tail": tail,
        "tail_origin": (round(23 * tail_scale), round(2 * tail_scale)),
    }

# ---------- física (pymunk) ----------
# A física roda SÓ na thread principal. As threads dos cavalos só decidem os comandos
# (correr, parar, tropeçar, levantar), e a thread principal aplica esses comandos nas pernas.
HIPS = [(-20, 10), (-16, 10), (19, 10), (15, 10)]   # onde cada perna encaixa no corpo: trás perto, trás longe, frente perto, frente longe
LEG_LENGTH = 25
GRIP = 1.5           # atrito da pata que está empurrando o chão
TRIP_CHANCE = 0.0015 # chance de tropeçar a cada passo da thread
FALL_WAIT = 5        # segundos caído antes de levantar

class Horse:
    def __init__(self, number, name):
        self.number = number
        self.name = name
        self.color = COLORS[number - 1]
        self.x = 184
        self.y = 7 + 40 * number
        self.bottleneck = "before" #antes de entrar no gargalo"
        self.cancelled = False   # vira True quando a corrida é reiniciada no meio

        # comandos que a thread do cavalo escreve e a thread principal lê
        self.command = "stop"    # "run", "stop" ou "trip"
        self.direction = 1       # inverte a cada meio passo: quais pernas empurram e quais voltam
        self.stride = random.uniform(0.28, 0.30)    # tempo de meio passo (segundos)
        self.fallen = False      # a thread principal marca quando o cavalo cai
        self.want_reset = False  # a thread do cavalo pede pra levantar
        self.look = make_look()  # visual sorteado: pelagem, crina, manchas, meias e proporções de cada parte
        self.draw_cloth()

        # o corpo e as pernas da física têm o mesmo tamanho sorteado do desenho
        body_w, body_h = self.look["body_size"]
        leg_scale = self.look["leg_scale"]
        leg_length = LEG_LENGTH * leg_scale
        # perna comprida gira mais devagar (senão a pata anda rápido demais e o cavalo vive caindo)
        self.leg_force = random.uniform(2.5, 2.8) / leg_scale ** 1.2
        self.hips = [(hip_x * body_w / 48, body_h / 2 - 2) for hip_x, _ in HIPS]   # quadris acompanham o tamanho do corpo

        # cada cavalo tem o próprio "mundo" de física, com o chão da raia dele
        self.space = pymunk.Space()
        self.space.gravity = (0, 900)
        ground_y = self.y + 49   # altura das patas (igual pra todos os cavalos da raia)
        ground = pymunk.Segment(self.space.static_body, (-200, ground_y), (10000, ground_y), 0)
        ground.friction = GRIP
        self.space.add(ground)
        self.start_y = ground_y - leg_length - (body_h / 2 - 2)   # centro do corpo com as patas no chão

        same_horse = pymunk.ShapeFilter(group=1)   # peças do mesmo cavalo não batem entre si
        self.body = pymunk.Body(3, pymunk.moment_for_box(3, (body_w, body_h)))   # mesmo peso pra todos (senão o gordo não anda)
        self.body.position = (self.x + 24, self.start_y)   # centro do corpo
        body_shape = pymunk.Poly.create_box(self.body, (body_w, body_h))
        body_shape.friction = 0.6
        body_shape.filter = same_horse
        self.space.add(self.body, body_shape)

        self.legs, self.motors, self.feet = [], [], []
        for hip in self.hips:
            leg_mass = 0.3 * leg_scale
            leg = pymunk.Body(leg_mass, pymunk.moment_for_segment(leg_mass, (0, 0), (0, leg_length), 2))
            leg.position = self.body.local_to_world(hip)
            foot = pymunk.Segment(leg, (0, 0), (0, leg_length), 2)   # a perna é um "palito" que encosta no chão
            foot.friction = GRIP
            foot.filter = same_horse
            hinge = pymunk.PivotJoint(self.body, leg, leg.position)       # dobradiça no quadril
            limit = pymunk.RotaryLimitJoint(self.body, leg, -0.6, 0.6)    # a perna só gira uns 35° pra cada lado
            motor = pymunk.SimpleMotor(self.body, leg, 0)                 # o "músculo" que gira a perna
            motor.max_force = 40000
            self.space.add(leg, foot, hinge, limit, motor)
            self.legs.append(leg)
            self.motors.append(motor)
            self.feet.append(foot)

    def draw_cloth(self):   # paninho com o número, na cor do cavalo, desenhado em cima do corpo (gira junto com ele)
        body = self.look["body"]
        body_w, body_h = self.look["body_size"]
        cloth = pygame.Rect(round(body_w * 0.3), 0, max(12, round(body_w * 0.35)), max(10, round(body_h * 0.55)))
        pygame.draw.rect(body, self.color, cloth)
        pygame.draw.rect(body, shade(self.color, 0.6), cloth, 1)   # borda mais escura
        r, g, b = self.color
        brightness = 0.3 * r + 0.59 * g + 0.11 * b   # o olho acha o verde mais claro que o azul
        text_color = (0, 0, 0) if brightness > 140 else (255, 255, 255)   # número escuro em pano claro (o amarelo)
        font = font_medium if cloth.height >= 18 else font_small
        number = font.render(str(self.number), False, text_color)
        body.blit(number, number.get_rect(center=cloth.center))

    def run(self):
        start_gate.acquire() # como é 0, a thread espera
        self.command = "run"
        next_step = time.time()
        check_time, check_x = time.time(), self.x   # pra descobrir se o cavalo travou
        while self.x + NOSE < finish_line:
            if self.cancelled:   # corrida reiniciada: a thread sai antes de mexer em qualquer semáforo
                return
            if self.bottleneck == "before" and bottleneck_start < self.x + NOSE < bottleneck_end:
                self.command = "stop"   # para as pernas enquanto espera a vaga na ponte
                bottleneck.acquire()
                self.bottleneck = "inside"
                self.command = "run"
                check_time, check_x = time.time(), self.x   # o tempo parado na fila não conta como travado
            elif self.bottleneck == "inside" and self.x + NOSE > bottleneck_end:
                bottleneck.release()
                self.bottleneck = "after"

            stuck = False
            if time.time() - check_time > 3:   # 3 s sem sair do lugar (sem ter caído) = travado
                stuck = self.x - check_x < 10
                check_time, check_x = time.time(), self.x

            if self.fallen or stuck:   # caiu (ou travou): fica um tempo no chão e pede pra levantar
                self.command = "stop"
                for _ in range(FALL_WAIT * 60):   # espera caído, mas sai na hora se a corrida for reiniciada
                    if self.cancelled:
                        return
                    time.sleep(1 / 60)
                self.want_reset = True
                while self.want_reset and not self.cancelled:   # espera a thread principal levantar o cavalo
                    time.sleep(1 / 60)
                self.command = "run"
                check_time, check_x = time.time(), self.x
            elif random.random() < TRIP_CHANCE:   # tropeço: as pernas se debatem por um tempo
                self.command = "trip"
                time.sleep(random.uniform(0.4, 0.8))
                self.command = "run"

            if time.time() >= next_step:   # meio passo: troca as pernas que empurram
                self.direction = -self.direction
                next_step = time.time() + self.stride
            time.sleep(1 / 60)
        self.command = "stop"
        podium_lock.acquire()   #semáforo do pódio
        podium.append(self)
        print(len(podium))
        podium_lock.release()   #se nunca liberasse seria um deadlock
        
            
# ---------- aposta ----------
money = 100
bet = 10
chosen = None        # cavalo escolhido pra apostar
typing = False       # True quando a caixa da aposta foi clicada
state = "bet"        # "bet" (tela de aposta), "countdown" (3, 2, 1, VAI!) ou "race" (corrida)
COUNT_STEP = 700     # milissegundos de cada número da contagem
countdown_start = 0  # quando a contagem começou
go_time = -10000     # quando foi o "VAI!" (pra mostrar o texto um pouco)
paid = False         # pra pagar a aposta só uma vez
result_text = ""

# ---------- corrida ----------
horses = []
threads = []
finished = []   # cópia do pódio, lida a cada frame
final_order = None   # ordem final quando a corrida é terminada antes de todos chegarem

def new_race():
    global horses, threads, podium, start_gate, podium_lock, bottleneck, finish_line, bottleneck_start, bottleneck_end
    global money, bet, chosen, state, paid, result_text, typing, final_order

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

    # ponte no meio da pista: até lá os cavalos já se espalharam, então a fila é menor
    # (logo depois da largada os 5 chegavam juntos e os 2 últimos sempre esperavam)
    start_nose = 184 + NOSE
    bottleneck_start = round(start_nose + (finish_line - start_nose) * random.uniform(0.45, 0.55))
    bottleneck_end = bottleneck_start + BRIDGE_LENGTH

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
    final_order = None

new_race()

def race_over():   # todos chegaram, ou a corrida foi terminada depois que o cavalo da aposta chegou
    return final_order is not None or len(finished) == len(horses)

def podium_order():
    return final_order if final_order is not None else finished

def end_race_early():   # o cavalo da aposta já chegou: termina a corrida mantendo o resultado
    global final_order
    rest = [horse for horse in horses if horse not in finished]
    rest.sort(key=lambda horse: horse.x, reverse=True)   # quem não chegou fica na ordem em que está na pista
    final_order = finished + rest
    for horse in rest:   # as threads de quem não chegou param
        horse.cancelled = True
        horse.command = "stop"

def race_button_action():   # botão do canto (ou R / ENTER) durante a corrida e no pódio
    if race_over():
        new_race()            # pódio: nova corrida
    elif chosen in finished:
        end_race_early()      # seu cavalo já chegou: termina e mostra o resultado
    else:
        new_race()            # desistir: perde a aposta

def restart_button():   # botão de nova corrida: grande no pódio, pequeno durante a corrida
    if race_over():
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

def start_race():   # botão CORRER!: desconta a aposta e começa a contagem
    global money, state, countdown_start
    if can_start():
        money -= bet
        state = "countdown"
        countdown_start = pygame.time.get_ticks()

def update_countdown():   # chamada a cada frame; no "VAI!" abre o portão da largada
    global state, go_time
    if state == "countdown" and pygame.time.get_ticks() - countdown_start >= 3 * COUNT_STEP:
        state = "race"
        go_time = pygame.time.get_ticks()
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

def reset_horse(horse):   # levanta o cavalo caído, no mesmo lugar da pista
    body = horse.body
    body.angle = 0
    body.angular_velocity = 0
    body.velocity = (0, 0)
    body.position = (body.position.x, horse.start_y)
    for leg, hip in zip(horse.legs, horse.hips):
        leg.angle = 0
        leg.angular_velocity = 0
        leg.velocity = (0, 0)
        leg.position = body.local_to_world(hip)
    horse.want_reset = False

def update_physics(horse):   # roda na thread principal: aplica os comandos da thread do cavalo
    if horse.want_reset:
        reset_horse(horse)
    for i, (motor, foot) in enumerate(zip(horse.motors, horse.feet)):
        if horse.command == "run":
            pair = 1 if i in (0, 2) else -1        # pernas de um lado vão juntas, as do outro lado ao contrário
            pushing = horse.direction * pair > 0   # True = pata indo pra trás, empurrando o chão
            motor.rate = -horse.leg_force if pushing else horse.leg_force
            foot.friction = GRIP if pushing else 0.05   # a pata que volta pra frente "levanta" (quase sem atrito)
        elif horse.command == "trip":
            motor.rate = random.uniform(-12, 12)   # pernas se debatendo
            foot.friction = GRIP
        else:   # "stop": pernas travadas, cavalo parado em pé
            motor.rate = 0
            foot.friction = GRIP
    for _ in range(3):   # 3 passinhos de física por frame deixam a simulação mais estável
        horse.space.step(1 / 180)
    horse.x = horse.body.position.x - 24   # a thread do cavalo lê só esse número
    horse.fallen = abs(horse.body.angle) > 1.2   # mais de ~70° inclinado = caiu

def to_screen(point, camera_x):
    return (point[0] - camera_x, point[1])

def draw_horse(horse, camera_x):
    body = horse.body
    body_angle = -math.degrees(body.angle)   # o pygame gira no sentido contrário do pymunk
    bob = math.sin(horse.x / 12) * 10        # balanço do pescoço e do rabo (para quando o cavalo para)
    look = horse.look                        # sprites pintados só deste cavalo
    body_w, body_h = look["body_size"]

    for i in (1, 3):   # pernas do outro lado, atrás de tudo
        leg = horse.legs[i]
        blit_rotated(screen, look["legs"][i], to_screen(leg.position, camera_x), look["leg_origin"], -math.degrees(leg.angle))
    tail_pivot = to_screen(body.local_to_world((-body_w / 2 - 2, -body_h / 2 + 2)), camera_x)   # canto de trás, em cima
    blit_rotated(screen, look["tail"], tail_pivot, look["tail_origin"], body_angle + bob)
    for i in (0, 2):   # pernas deste lado
        leg = horse.legs[i]
        blit_rotated(screen, look["legs"][i], to_screen(leg.position, camera_x), look["leg_origin"], -math.degrees(leg.angle))
    blit_rotated(screen, look["body"], to_screen(body.position, camera_x), (body_w / 2, body_h / 2), body_angle)

    neck_angle = -30 + bob + body_angle
    neck_pivot = pygame.math.Vector2(to_screen(body.local_to_world((body_w / 2 - 1, -body_h / 2 + 3)), camera_x))   # canto da frente, em cima
    neck_tip = neck_pivot + pygame.math.Vector2(0, -look["neck_length"]).rotate(-neck_angle)
    blit_rotated(screen, look["neck"], neck_pivot, look["neck_origin"], neck_angle)
    blit_rotated(screen, look["head"], neck_tip, look["head_origin"], neck_angle)

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.MOUSEBUTTONDOWN and state == "bet":
            mouse = event.pos   # o modo SCALED já entrega a posição em pixels do jogo (480x270)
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
            mouse = event.pos
            if restart_button().collidepoint(mouse):
                race_button_action()

        if event.type == pygame.KEYDOWN and state == "race":
            if event.key in (pygame.K_r, pygame.K_RETURN):   # R ou ENTER: o mesmo que o botão
                race_button_action()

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

        if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:   # F11: liga/desliga tela cheia
            pygame.display.toggle_fullscreen()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and pygame.display.is_fullscreen():   # ESC sai da tela cheia
            pygame.display.toggle_fullscreen()

        if event.type == pygame.QUIT:
            running = False

    for horse in horses:   # física de todos os cavalos (só a thread principal mexe nela)
        update_physics(horse)

    followed = chosen if chosen is not None else horses[0]   # a câmera segue o cavalo da aposta
    camera_x = max(0, followed.x - 184)   # começa em 0 dps segue o cavalo
    finish_x = finish_line - camera_x


    draw_sky(camera_x)   # céu e nuvens primeiro (o céu do fundo é transparente)
    screen.blit(background, (-camera_x, 0))
    x = WIDTH - camera_x    #repetir o fundo
    while x < WIDTH:
        screen.blit(track_tile, (x,0))
        x += track_tile.get_width()

    screen.blit(bridge_img, (bottleneck_start - camera_x, 50))   # ponte do gargalo (começa no y 50, um pouco no céu)

    # placa antes da ponte
    sign_x = bottleneck_start - 90 - camera_x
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
    in_line = sum(1 for horse in horses if horse.bottleneck == "before" and horse.x + NOSE > bottleneck_start)
    bridge_left = max(bottleneck_start - camera_x, 0)          # parte da ponte que aparece na tela
    bridge_right = min(bottleneck_end - camera_x, WIDTH)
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
        draw_horse(horse, camera_x)
    draw_fence_front(camera_x)   # cerca por cima dos cavalos (o da última raia fica atrás dela)

    # pódio: a thread principal só lê a lista, mas usa o mesmo semáforo pra ler uma cópia segura
    podium_lock.acquire()
    finished = list(podium)
    podium_lock.release()

    update_countdown()

    if state == "bet":
        draw_bet_screen()
    else:
        hud = f"APOSTA: ${bet} NO {chosen.name}"
        draw_text(hud, font_small, (255, 255, 0), (4 + font_small.size(hud)[0] // 2, 260))   # alinhado à esquerda

        if state == "countdown":   # 3, 2, 1 grandão no meio da tela
            number = 3 - (pygame.time.get_ticks() - countdown_start) // COUNT_STEP
            draw_outlined(str(number), font_huge, (255, 255, 255), (WIDTH // 2, HEIGHT // 2))
        elif pygame.time.get_ticks() - go_time < COUNT_STEP:   # "VAI!" logo depois da largada
            draw_outlined("VAI!", font_huge, (255, 230, 0), (WIDTH // 2, HEIGHT // 2))

        if state == "race" and not race_over():   # botão pequeno durante a corrida
            r = restart_button()
            if chosen in finished:   # seu cavalo já chegou: dá pra terminar sem perder o resultado
                pygame.draw.rect(screen, (40, 140, 60), r)
                label = "TERMINAR (R)"
            else:                    # ainda correndo: desistir perde a aposta
                pygame.draw.rect(screen, (60, 60, 60), r)
                label = "DESISTIR (R)"
            pygame.draw.rect(screen, (0, 0, 0), r, 1)
            draw_text(label, font_small, (255, 255, 255), r.center)

    if race_over():   # todos chegaram (ou a corrida foi terminada)
        order = podium_order()
        if not paid:   # paga a aposta uma vez só
            paid = True
            if order[0] == chosen:
                money += bet + bet * ODDS   # devolve a aposta + o prêmio
                result_text = f"VOCÊ GANHOU ${bet * ODDS}!"
            else:
                result_text = f"VOCÊ PERDEU ${bet}"

        dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dark.fill((0, 0, 0, 150))
        screen.blit(dark, (0, 0))
        draw_text("PÓDIO", font_big, (255, 255, 0), (WIDTH // 2, 50))
        for place in range(3):
            horse = order[place]
            draw_text(f"{place + 1}.  {horse.name}", font_medium, horse.color, (WIDTH // 2, 95 + place * 24))
        draw_text(result_text, font_medium, (255, 255, 255), (WIDTH // 2, 185))
        draw_text(f"DINHEIRO: ${money}", font_medium, (120, 255, 120), (WIDTH // 2, 210))

        r = restart_button()   # botão grande de nova corrida no pódio
        pygame.draw.rect(screen, (60, 200, 80), r)
        pygame.draw.rect(screen, (0, 0, 0), r, 2)
        draw_text("NOVA CORRIDA", font_medium, (255, 255, 255), r.center)

    window.blit(screen, (0, 0))   # o modo SCALED amplia sozinho pro tamanho da janela
    pygame.display.flip()
    clock.tick(60)   # 60 fps

pygame.quit()