import pygame
import random
import urllib.request
import io
import os

pygame.init()
pygame.mixer.init()

# Pantalla
ANCHO, ALTO = 900, 700
pantalla = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("CO Search - Juego educativo")

# Colores
BLANCO = (255, 255, 255)
NEGRO = (0, 0, 0)
GRIS_OSCURO = (30, 30, 30)
VERDE = (0, 200, 100)
ROJO = (200, 30, 30)
AMARILLO = (230, 190, 20)
AZUL = (0, 120, 200)

# Área de juego (centrada, no ocupa toda la pantalla)
MARGIN_X = 80
MARGIN_Y = 60
PLAY_W = ANCHO - 2 * MARGIN_X   # ancho del área jugable
PLAY_H = ALTO - 2 * MARGIN_Y    # alto del área jugable
PLAY_RECT = pygame.Rect(MARGIN_X, MARGIN_Y, PLAY_W, PLAY_H)

# Fuentes
fuente = pygame.font.SysFont("Arial", 26)
fuente_grande = pygame.font.SysFont("Arial", 44, bold=True)

# Música (intenta descargar; si falla, continúa)
try:
    url = "https://files.catbox.moe/nv7sw9.mp3"
    data = urllib.request.urlopen(url, timeout=6).read()
    with open("temp_music.mp3", "wb") as f:
        f.write(data)
    pygame.mixer.music.load("temp_music.mp3")
    pygame.mixer.music.set_volume(0.4)
    pygame.mixer.music.play(-1)
except Exception as e:
    # no crítico
    print("No se pudo cargar la música:", e)

# Función auxiliar para cargar imágenes desde URL (si falla, genera superficie)
def cargar_imagen(url, tamaño, color_fallback):
    try:
        with urllib.request.urlopen(url, timeout=6) as respuesta:
            imagen_bytes = respuesta.read()
        img = pygame.image.load(io.BytesIO(imagen_bytes)).convert_alpha()
        return pygame.transform.smoothscale(img, tamaño)
    except Exception:
        s = pygame.Surface(tamaño, pygame.SRCALPHA)
        s.fill(color_fallback)
        return s

# Imágenes (intento de URLs; si falla, se usan superficies)
player_img = cargar_imagen("https://i.imgur.com/kH7EETf.png", (48, 48), (80, 160, 255))
good_img   = cargar_imagen("https://i.imgur.com/xQfj07U.png", (40, 40), (0, 200, 100))  # ventana/detector
bad_img    = cargar_imagen("https://i.imgur.com/1mYOxYF.png", (40, 40), (200, 60, 60))   # humo/lata
deadly_img = cargar_imagen("https://i.imgur.com/2QvYbLr.png", (46, 46), (120, 20, 20))    # objeto letal

# Jugador
class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = player_img
        self.rect = self.image.get_rect(center=(PLAY_RECT.centerx, PLAY_RECT.bottom - 80))
        self.speed = 5
        self.last_pick_time = 0  # cooldown para recoger
    def update(self):
        keys = pygame.key.get_pressed()
        dx = dy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy = -self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy = self.speed
        self.rect.x += dx
        self.rect.y += dy
        # mantener dentro del área de juego
        if self.rect.left < PLAY_RECT.left:
            self.rect.left = PLAY_RECT.left
        if self.rect.right > PLAY_RECT.right:
            self.rect.right = PLAY_RECT.right
        if self.rect.top < PLAY_RECT.top:
            self.rect.top = PLAY_RECT.top
        if self.rect.bottom > PLAY_RECT.bottom:
            self.rect.bottom = PLAY_RECT.bottom

# Objeto recolectable / peligroso
class Item(pygame.sprite.Sprite):
    def __init__(self, tipo):
        super().__init__()
        # tipo: "good", "bad", "deadly"
        self.tipo = tipo
        if tipo == "good":
            self.image = good_img
        elif tipo == "bad":
            self.image = bad_img
        else:
            self.image = deadly_img
        w, h = self.image.get_size()
        x = random.randint(PLAY_RECT.left + 10, PLAY_RECT.right - 10 - w)
        y = random.randint(PLAY_RECT.top + 10, PLAY_RECT.bottom - 10 - h)
        self.rect = pygame.Rect(x, y, w, h)
        self.spawn_time = pygame.time.get_ticks()

# Grupos
player = Player()
player_group = pygame.sprite.Group(player)
items = pygame.sprite.Group()

# Juego: variables
CO_level = 40.0   # porcentaje inicial
collected_goods = 0
GOAL_GOODS = 8    # objetivo: recoger 8 objetos buenos
last_spawn = 0
SPAWN_DELAY = 1000  # ms entre posibles spawns
game_over = False
game_win = False
clock = pygame.time.Clock()

# Generar items iniciales
def spawn_item():
    r = random.random()
    if r < 0.55:
        tipo = "good"
    elif r < 0.95:
        tipo = "bad"
    else:
        tipo = "deadly"
    it = Item(tipo)
    items.add(it)

for _ in range(6):
    spawn_item()

# Mensaje final
def mostrar_mensaje(titulo, subtitulo, color):
    pantalla.fill(BLANCO)
    text1 = fuente_grande.render(titulo, True, color)
    text2 = fuente.render(subtitulo, True, NEGRO)
    pantalla.blit(text1, (ANCHO//2 - text1.get_width()//2, ALTO//2 - 50))
    pantalla.blit(text2, (ANCHO//2 - text2.get_width()//2, ALTO//2 + 20))
    pygame.display.flip()
    pygame.time.delay(3500)

# Bucle principal
running = True
while running:
    dt = clock.tick(60)
    ahora = pygame.time.get_ticks()
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            running = False

    if not game_over and not game_win:
        # spawn controlado
        if ahora - last_spawn > SPAWN_DELAY and len(items) < 12:
            spawn_item()
            last_spawn = ahora

        # actualizar jugador
        player_group.update()

        # colisiones: recoger items
        collided = [it for it in items if player.rect.colliderect(it.rect)]
        for it in collided:
            # cooldown: evitar pickup repetido
            if ahora - player.last_pick_time < 300:
                continue
            player.last_pick_time = ahora

            if it.tipo == "good":
                collected_goods += 1
                CO_level = max(0.0, CO_level - 12.5)  # bajar CO al agarrar buen objeto
                items.remove(it)
            elif it.tipo == "bad":
                CO_level = min(100.0, CO_level + 15.0)
                items.remove(it)
            else:  # deadly
                # letal instantáneo -> juego perdido con mensaje moral
                game_over = True
                moral = "El monóxido de carbono puede matar en silencio. Protegé a tu gente."
                mostrar_mensaje("💀 PERDISTE: Objeto letal 💀", moral, ROJO)
                break

        # condición de perder por CO
        if CO_level >= 100.0 and not game_over:
            game_over = True
            moral = "El CO no se ve. Una falta de prevención cuesta vidas."
            mostrar_mensaje("💥 PERDISTE - CO al 100% 💥", moral, ROJO)

        # condición de ganar
        if collected_goods >= GOAL_GOODS and not game_win:
            game_win = True
            msg = "Recolectaste suficientes objetos útiles. La prevención salva vidas."
            mostrar_mensaje("🏆 GANASTE 🏆", msg, VERDE)

    # --- DIBUJADO ---
    pantalla.fill(GRIS_OSCURO)  # borde exterior
    # área jugable con fondo claro
    pygame.draw.rect(pantalla, (210, 230, 255), PLAY_RECT)
    # borde del área
    pygame.draw.rect(pantalla, AZUL, PLAY_RECT, 3)

    # dibujar items
    for it in items:
        pantalla.blit(it.image, it.rect.topleft)

    # dibujar jugador
    player_group.draw(pantalla)

    # HUD lateral superior
    # CO bar background
    bar_x = MARGIN_X
    bar_y = 10
    bar_w = PLAY_W
    bar_h = 18
    pygame.draw.rect(pantalla, (200,200,200), (bar_x, bar_y, bar_w, bar_h))
    # barra CO (rojo creciente)
    ancho_co = int((CO_level / 100.0) * bar_w)
    pygame.draw.rect(pantalla, (min(255, int(2.5*CO_level)), 50, 30), (bar_x, bar_y, ancho_co, bar_h))
    texto_co = fuente.render(f"CO: {int(CO_level)}%", True, BLANCO)
    pantalla.blit(texto_co, (bar_x + 6, bar_y - 2))

    # contador de objetos buenos
    txt_goods = fuente.render(f"Objetos útiles: {collected_goods}/{GOAL_GOODS}", True, BLANCO)
    pantalla.blit(txt_goods, (bar_x, bar_y + 24))

    # instrucciones
    instr = fuente.render("Mover: ← → ↑ ↓ o WASD    -    Recoger al tocar el objeto", True, BLANCO)
    pantalla.blit(instr, (MARGIN_X, ALTO - 30))

    # pequeños iconos explicativos (leyenda)
    ley_x = PLAY_RECT.right + 10
    if ley_x + 150 < ANCHO:
        pantalla.blit(good_img, (ley_x, MARGIN_Y))
        pantalla.blit(fuente.render("- útil (baja CO)", True, BLANCO), (ley_x + 50, MARGIN_Y + 6))
        pantalla.blit(bad_img, (ley_x, MARGIN_Y + 50))
        pantalla.blit(fuente.render("- peligro (sube CO)", True, BLANCO), (ley_x + 50, MARGIN_Y + 56))
        pantalla.blit(deadly_img, (ley_x, MARGIN_Y + 100))
        pantalla.blit(fuente.render("- letal (pierde al instante)", True, BLANCO), (ley_x + 50, MARGIN_Y + 106))

    pygame.display.flip()

# limpieza
pygame.quit()
