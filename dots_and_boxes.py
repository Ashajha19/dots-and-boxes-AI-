import pygame
import sys
import time
import math
import random
import copy

# ─────────────────────────── CONSTANTS ──────────────────────────────────────
FPS          = 60
WIN_W        = 900
WIN_H        = 700

# Palette
BG           = (15,  17,  26)
BG2          = (22,  26,  40)
CARD         = (28,  33,  52)
CARD2        = (36,  42,  64)
ACCENT_BLUE  = (64, 156, 255)
ACCENT_TEAL  = (72, 229, 196)
ACCENT_PINK  = (255,  82, 154)
ACCENT_AMBER = (255, 185,  55)
ACCENT_PUR   = (149,  99, 255)
WHITE        = (235, 240, 255)
GRAY         = (110, 120, 145)
DARK_GRAY    = ( 55,  60,  80)
P1_COLOR     = ( 64, 156, 255)   # blue
P2_COLOR     = (255,  82, 154)   # pink
DOT_COLOR    = (230, 235, 255)
LINE_HOVER   = (255, 220,  80)
LINE_PLACED  = (100, 108, 140)
SUCCESS      = ( 90, 220, 120)
DANGER       = (255,  85,  85)

DIFFICULTY_DEPTH = {"Easy": 1, "Medium": 3, "Hard": 4}

# ─────────────────────────── PYGAME INIT ────────────────────────────────────#
pygame.init()
pygame.display.set_caption(" Dots & Boxes")
screen = pygame.display.set_mode((WIN_W, WIN_H), pygame.RESIZABLE)
clock  = pygame.time.Clock()

# Fonts
def load_font(size, bold=False):
    candidates = ["Segoe UI Emoji", "Noto Emoji", "Apple Color Emoji",
                  "Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"]
    for name in candidates:
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f: return f
        except: pass
    return pygame.font.Font(None, size)

FONT_HUGE   = load_font(62, bold=True)
FONT_TITLE  = load_font(42, bold=True)
FONT_BIG    = load_font(30, bold=True)
FONT_MED    = load_font(22)
FONT_SM     = load_font(17)
FONT_XS     = load_font(13)

# ─────────────────────────── PARTICLE SYSTEM ────────────────────────────────
class Particle:
    def __init__(self, x, y, color):
        angle  = random.uniform(0, 2*math.pi)
        speed  = random.uniform(60, 200)
        self.x, self.y = x, y
        self.vx = math.cos(angle)*speed
        self.vy = math.sin(angle)*speed - random.uniform(30, 80)
        self.color = color
        self.life  = 1.0
        self.decay = random.uniform(1.0, 2.5)
        self.size  = random.randint(3, 7)

    def update(self, dt):
        self.x  += self.vx * dt
        self.y  += self.vy * dt
        self.vy += 200 * dt
        self.life -= self.decay * dt
        return self.life > 0

    def draw(self, surf):
        alpha = max(0, int(self.life * 220))
        s = pygame.Surface((self.size*2, self.size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, alpha), (self.size, self.size), self.size)
        surf.blit(s, (int(self.x)-self.size, int(self.y)-self.size))

particles = []

def burst(x, y, color, n=20):
    for _ in range(n): particles.append(Particle(x, y, color))

# ─────────────────────────── UI HELPERS ─────────────────────────────────────
def draw_rounded_rect(surf, color, rect, radius=12, border=0, border_color=None):
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border and border_color:
        pygame.draw.rect(surf, border_color, rect, border, border_radius=radius)

def draw_text_center(surf, text, font, color, cx, cy):
    img = font.render(str(text), True, color)
    surf.blit(img, (cx - img.get_width()//2, cy - img.get_height()//2))

def draw_text(surf, text, font, color, x, y):
    img = font.render(str(text), True, color)
    surf.blit(img, (x, y))

def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))

# ─────────────────────────── BUTTON ─────────────────────────────────────────
class Button:
    def __init__(self, x, y, w, h, label, color=ACCENT_BLUE,
                 text_color=BG, icon="", radius=12, font=None):
        self.rect   = pygame.Rect(x, y, w, h)
        self.label  = label
        self.color  = color
        self.tcolor = text_color
        self.icon   = icon
        self.radius = radius
        self.font   = font or FONT_MED
        self.hover  = False
        self._scale = 1.0
        self._pulse = 0.0

    def update(self, mx, my, dt):
        self.hover = self.rect.collidepoint(mx, my)
        target = 1.05 if self.hover else 1.0
        self._scale += (target - self._scale) * 10 * dt
        self._pulse = (self._pulse + dt*3) % (2*math.pi)

    def draw(self, surf):
        s = self._scale
        cx, cy = self.rect.centerx, self.rect.centery
        w = int(self.rect.width  * s)
        h = int(self.rect.height * s)
        r = pygame.Rect(cx - w//2, cy - h//2, w, h)
        col = lerp_color(self.color, WHITE, 0.18) if self.hover else self.color
        shadow_col = tuple(max(0, c-40) for c in col)
        # shadow
        shadow = r.move(0, 3)
        shadow_s = pygame.Surface((shadow.width, shadow.height), pygame.SRCALPHA)
        pygame.draw.rect(shadow_s, (*shadow_col, 80), shadow_s.get_rect(),
                         border_radius=self.radius)
        surf.blit(shadow_s, shadow.topleft)
        draw_rounded_rect(surf, col, r, self.radius)
        txt = (self.icon + " " if self.icon else "") + self.label
        img = self.font.render(txt, True, self.tcolor)
        surf.blit(img, (r.centerx - img.get_width()//2,
                        r.centery - img.get_height()//2))

    def clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                burst(*self.rect.center, self.color, 12)
                return True
        return False

# ─────────────────────────── TOGGLE ─────────────────────────────────────────
class Toggle:
    """A group of exclusive options displayed as a segmented control."""
    def __init__(self, x, y, w, h, options, default=0, font=None):
        self.x, self.y = x, y
        self.w, self.h = w, h
        self.options = options
        self.selected = default
        self.font = font or FONT_SM
        self.n = len(options)
        self._anim = float(default)   # smooth highlight pos

    def update(self, dt):
        self._anim += (self.selected - self._anim) * 12 * dt

    def draw(self, surf):
        draw_rounded_rect(surf, CARD2, pygame.Rect(self.x, self.y, self.w, self.h), 10)
        bw = self.w / self.n
        hx = self.x + self._anim * bw + 2
        pygame.draw.rect(surf, ACCENT_BLUE,
                         pygame.Rect(int(hx), self.y+2, int(bw-4), self.h-4),
                         border_radius=8)
        for i, opt in enumerate(self.options):
            cx = self.x + int((i+0.5)*bw)
            col = BG if abs(i - self._anim) < 0.6 else GRAY
            draw_text_center(surf, opt, self.font, col, cx, self.y + self.h//2)

    def handle(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if self.y <= my <= self.y+self.h and self.x <= mx <= self.x+self.w:
                idx = int((mx - self.x) / (self.w / self.n))
                idx = max(0, min(self.n-1, idx))
                self.selected = idx
                return True
        return False

# ─────────────────────────── SPINNER ────────────────────────────────────────
class Spinner:
    def __init__(self, x, y, label, min_val, max_val, default):
        self.x, self.y = x, y
        self.label = label
        self.val   = default
        self.min   = min_val
        self.max   = max_val
        W = 50; H = 36
        self.btn_minus = Button(x,     y+24, W, H, "−", CARD2, GRAY)
        self.btn_plus  = Button(x+90,  y+24, W, H, "+", CARD2, GRAY)

    def draw(self, surf):
        draw_text(surf, self.label, FONT_SM, GRAY, self.x, self.y)
        draw_text_center(surf, str(self.val), FONT_BIG, WHITE,
                         self.x + 75, self.y + 42)
        self.btn_minus.draw(surf)
        self.btn_plus.draw(surf)

    def update(self, mx, my, dt):
        self.btn_minus.update(mx, my, dt)
        self.btn_plus.update(mx, my, dt)

    def handle(self, event):
        if self.btn_minus.clicked(event):
            self.val = max(self.min, self.val - 1)
        if self.btn_plus.clicked(event):
            self.val = min(self.max, self.val + 1)

# ─────────────────────────── GAME LOGIC ─────────────────────────────────────
class DotsBoxes:
    def __init__(self, rows, cols):
        self.rows = rows
        self.cols = cols
        # h_lines[r][c]: horizontal line between row r and r+1 at col c  (rows+1 × cols)
        # v_lines[r][c]: vertical line between col c and c+1 at row r    (rows × cols+1)
        self.h_lines = [[False]*cols  for _ in range(rows+1)]
        self.v_lines = [[False]*(cols+1) for _ in range(rows)]
        self.boxes   = [[0]*cols for _ in range(rows)]  # 0=empty,1=P1,2=P2
        self.scores  = [0, 0]
        self.history = []   # list of (line_type, r, c, boxes_completed)

    def clone(self):
        g = DotsBoxes.__new__(DotsBoxes)
        g.rows = self.rows;  g.cols = self.cols
        g.h_lines = [row[:] for row in self.h_lines]
        g.v_lines = [row[:] for row in self.v_lines]
        g.boxes   = [row[:] for row in self.boxes]
        g.scores  = self.scores[:]
        g.history = []
        return g

    def available_moves(self):
        moves = []
        for r in range(self.rows+1):
            for c in range(self.cols):
                if not self.h_lines[r][c]:
                    moves.append(('h', r, c))
        for r in range(self.rows):
            for c in range(self.cols+1):
                if not self.v_lines[r][c]:
                    moves.append(('v', r, c))
        return moves

    def make_move(self, move, player):
        """Apply move. Returns number of boxes completed."""
        kind, r, c = move
        if kind == 'h':
            if self.h_lines[r][c]: return -1
            self.h_lines[r][c] = True
        else:
            if self.v_lines[r][c]: return -1
            self.v_lines[r][c] = True
        completed = self._check_boxes(player)
        self.history.append((kind, r, c, completed))
        return completed

    def undo(self):
        if not self.history: return False
        kind, r, c, completed = self.history.pop()
        if kind == 'h':
            self.h_lines[r][c] = False
        else:
            self.v_lines[r][c] = False
        # Un-claim boxes
        for br in range(self.rows):
            for bc in range(self.cols):
                if self._box_complete(br, bc) and self.boxes[br][bc] != 0:
                    pass  # box still complete, keep it? No — we re-evaluate
        # Easier: just recount from scratch
        p = 1 if len(self.history) % 2 == 0 else 2
        self.boxes  = [[0]*self.cols for _ in range(self.rows)]
        self.scores = [0, 0]
        cp = 1
        for (k2, r2, c2, _) in self.history:
            if k2 == 'h': self.h_lines[r2][c2] = True
            else: self.v_lines[r2][c2] = True
            cnt = self._check_boxes(cp)
            if cnt == 0: cp = 3 - cp
        return True

    def _check_boxes(self, player):
        count = 0
        for r in range(self.rows):
            for c in range(self.cols):
                if self.boxes[r][c] == 0 and self._box_complete(r, c):
                    self.boxes[r][c] = player
                    self.scores[player-1] += 1
                    count += 1
        return count

    def _box_complete(self, r, c):
        return (self.h_lines[r][c] and self.h_lines[r+1][c] and
                self.v_lines[r][c] and self.v_lines[r][c+1])

    def is_over(self):
        return not self.available_moves()

    def winner(self):
        if self.scores[0] > self.scores[1]: return 1
        if self.scores[1] > self.scores[0]: return 2
        return 0  # draw

# ─────────────────────────── MINIMAX AI ─────────────────────────────────────
class AI:
    def __init__(self, depth=5):
        self.depth = depth
        self.calls = 0

    def best_move(self, game):
        self.calls = 0
        original_depth = self.depth
        moves = game.available_moves()
        if len(moves) > 60:
            self.depth = 2
        elif len(moves) > 35:
            self.depth = 3
        else:
            self.depth = original_depth
        pygame.event.pump()  
        _, move = self._minimax(
              game.clone(),
              self.depth,
              True,
              -float('inf'),
              float('inf'),
              2
        )    
        self.depth = original_depth

        return move       
            

    def _minimax(self, g, depth, is_max, alpha, beta, ai_player):
        self.calls += 1
        moves = g.available_moves()
        if depth == 0 or not moves:
            return self._eval(g, ai_player), None

        # Chain rule: a player who completes a box gets another turn
        best_move = None
        if is_max:
            best_val = -float('inf')
            for mv in self._order_moves(g, moves, ai_player):
                gc = g.clone()
                cnt = gc.make_move(mv, ai_player)
                next_max = is_max if cnt > 0 else not is_max
                val, _ = self._minimax(gc, depth-1, next_max, alpha, beta, ai_player)
                if val > best_val:
                    best_val, best_move = val, mv
                alpha = max(alpha, val)
                if beta <= alpha: break
            return best_val, best_move
        else:
            opp = 3 - ai_player
            best_val = float('inf')
            for mv in self._order_moves(g, moves, opp):
                gc = g.clone()
                cnt = gc.make_move(mv, opp)
                next_max = not is_max if cnt == 0 else is_max
                val, _ = self._minimax(gc, depth-1, next_max, alpha, beta, ai_player)
                if val < best_val:
                    best_val, best_move = val, mv
                beta = min(beta, val)
                if beta <= alpha: break
            return best_val, best_move

    def _eval(self, g, ai_player):
        opp = 3 - ai_player
        return g.scores[ai_player-1] - g.scores[opp-1]

    def _order_moves(self, g, moves, player):
        """Prefer moves that complete a box first.
        Safe/risky buckets are shuffled to prevent the AI always picking
        horizontal moves due to the fixed generation order."""
        winning, safe, risky = [], [], []
        for mv in moves:
            gc = g.clone()
            cnt = gc.make_move(mv, player)
            if cnt > 0:
                winning.append(mv)
            elif self._gives_chain(gc, mv):
                risky.append(mv)
            else:
                safe.append(mv)
        random.shuffle(safe)
        random.shuffle(risky)
        return winning + safe + risky

    def _gives_chain(self, g, mv):
        """Check if this move creates a 3-sided box (gifting opponent)."""
        for r in range(g.rows):
            for c in range(g.cols):
                if g.boxes[r][c] == 0:
                    sides = (g.h_lines[r][c] + g.h_lines[r+1][c] +
                             g.v_lines[r][c] + g.v_lines[r][c+1])
                    if sides == 3: return True
        return False

# ─────────────────────────── GAME SCREEN ────────────────────────────────────
class GameScreen:
    def __init__(self, rows, cols, mode, difficulty, p1_name, p2_name):
        self.rows = rows; self.cols = cols
        self.mode = mode           # "HvH" or "HvAI"
        self.difficulty = difficulty
        self.p1_name = p1_name
        self.p2_name = p2_name if mode == "HvH" else " AI"
        self.ai = AI(depth=DIFFICULTY_DEPTH[difficulty]) if mode == "HvAI" else None
        self.game = DotsBoxes(rows, cols)
        self.current_player = 1
        self.ai_thinking = False
        self.ai_think_start = 0
        self.hover_move = None
        self.last_move = None   # most recently placed line
        self.message = ""
        self.message_timer = 0
        self.flash_boxes = {}   # {(r,c): timer}
        self.score_flash = [0.0, 0.0]  # flash timers for scores
        self._build_layout()
        self._build_buttons()

    def _build_layout(self):
        margin = 24
        # Side panel
        self.panel_x = WIN_W - 220
        self.panel_w = 200
        # Grid area
        avail_w = self.panel_x - margin*2
        avail_h = WIN_H - 120
        cell_size = min(avail_w // self.cols, avail_h // self.rows, 100)
        self.cell = cell_size
        self.dot_r = max(5, cell_size // 10)
        self.line_thick = max(4, cell_size // 12)
        gw = self.cols * cell_size
        gh = self.rows * cell_size
        self.gx = margin + (avail_w - gw) // 2
        self.gy = 70 + (avail_h - gh) // 2

    def _build_buttons(self):
        px = self.panel_x + 10
        self.btn_undo = Button(px, 330, 180, 40, "Undo",     CARD2, GRAY)
        self.btn_menu = Button(px, 380, 180, 40, "Main Menu",CARD2, GRAY)
        self.btn_quit = Button(px, 430, 180, 40, "Quit",     DANGER, WHITE)

    def dot_pos(self, r, c):
        return (self.gx + c * self.cell, self.gy + r * self.cell)

    def _move_from_screen(self, mx, my):
        """Return the closest line to mouse, or None."""
        threshold = self.cell * 0.3
        best_dist = threshold
        best_move = None
        for r in range(self.rows+1):
            for c in range(self.cols):
                if not self.game.h_lines[r][c]:
                    x1, y1 = self.dot_pos(r, c)
                    x2, y2 = self.dot_pos(r, c+1)
                    cx_, cy_ = (x1+x2)//2, (y1+y2)//2
                    d = math.hypot(mx-cx_, my-cy_)
                    if d < best_dist:
                        best_dist = d; best_move = ('h', r, c)
        for r in range(self.rows):
            for c in range(self.cols+1):
                if not self.game.v_lines[r][c]:
                    x1, y1 = self.dot_pos(r, c)
                    x2, y2 = self.dot_pos(r+1, c)
                    cx_, cy_ = (x1+x2)//2, (y1+y2)//2
                    d = math.hypot(mx-cx_, my-cy_)
                    if d < best_dist:
                        best_dist = d; best_move = ('v', r, c)
        return best_move

    def handle_event(self, event, state):
        mx, my = pygame.mouse.get_pos()
        if self.btn_undo.clicked(event):
            self._do_undo()
        if self.btn_menu.clicked(event):
            state['screen'] = 'menu'
        if self.btn_quit.clicked(event):
            pygame.quit(); sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.ai_thinking: return
            if self.mode == "HvAI" and self.current_player == 2: return
            if self.hover_move:
                self._place_move(self.hover_move)

    def _do_undo(self):
        if not self.game.history: return
        # If vs AI, undo 2 moves (AI + human)
        times = 2 if (self.mode == "HvAI" and len(self.game.history) >= 2) else 1
        for _ in range(times):
            if self.game.history:
                self.game.undo()
        # Recount current player
        self.current_player = 1
        for (kind, r, c, cnt) in self.game.history:
            if cnt == 0: self.current_player = 3 - self.current_player
        self.flash_boxes.clear()
        self.ai_thinking = False

    def _place_move(self, move):
        cnt = self.game.make_move(move, self.current_player)
        if cnt < 0: return
        self.last_move = move   # track for yellow highlight
        px, py = self._move_midpoint(move)
        burst(px, py, P1_COLOR if self.current_player == 1 else P2_COLOR, 14)
        if cnt > 0:
            for r in range(self.rows):
                for c in range(self.cols):
                    if self.game.boxes[r][c] == self.current_player:
                        self.flash_boxes[(r,c)] = self.flash_boxes.get((r,c), 0) or 1.0
            self.score_flash[self.current_player-1] = 1.0
            self.message = f"{'🎉' if cnt>1 else '✅'}  +{cnt} box{'es' if cnt>1 else ''}!"
            self.message_timer = 1.8
            # player keeps turn
        else:
            self.current_player = 3 - self.current_player

        if self.game.is_over():
            return  # handled in update

    def _move_midpoint(self, move):
        kind, r, c = move
        if kind == 'h':
            x1,y1 = self.dot_pos(r,c); x2,y2 = self.dot_pos(r,c+1)
        else:
            x1,y1 = self.dot_pos(r,c); x2,y2 = self.dot_pos(r+1,c)
        return ((x1+x2)//2, (y1+y2)//2)

    def update(self, dt, state):
        mx, my = pygame.mouse.get_pos()
        self.btn_undo.update(mx, my, dt)
        self.btn_menu.update(mx, my, dt)
        self.btn_quit.update(mx, my, dt)

        if self.message_timer > 0: self.message_timer -= dt
        for k in list(self.flash_boxes):
            self.flash_boxes[k] -= dt * 1.5
            if self.flash_boxes[k] <= 0: del self.flash_boxes[k]
        for i in range(2):
            if self.score_flash[i] > 0: self.score_flash[i] -= dt*2

        if self.game.is_over():
            state['winner']   = self.game.winner()
            state['scores']   = self.game.scores[:]
            state['p1_name']  = self.p1_name
            state['p2_name']  = self.p2_name
            state['prev']     = (self.rows, self.cols, self.mode,
                                 self.difficulty, self.p1_name, self.p2_name)
            state['screen']   = 'result'
            return

        if self.mode == "HvAI" and self.current_player == 2:
            if not self.ai_thinking:
                self.ai_thinking = True
                self.ai_think_start = time.time()
            elif time.time() - self.ai_think_start > 0.3:  # small delay for feel
                move = self.ai.best_move(self.game)
                if move:
                    self._place_move(move)
                self.ai_thinking = False
        else:
            if not self.ai_thinking:
                self.hover_move = self._move_from_screen(mx, my)

    def draw(self, surf):
        self._draw_panel(surf)
        self._draw_grid(surf)
        self._draw_hud(surf)

    def _draw_hud(self, surf):
        # Top bar
        draw_rounded_rect(surf, CARD, pygame.Rect(0, 0, WIN_W, 58), 0)
        title = f"Dots & Boxes  •  {self.rows}×{self.cols}"
        draw_text(surf, title, FONT_MED, GRAY, 20, 18)
        turn_col = P1_COLOR if self.current_player == 1 else P2_COLOR
        name = self.p1_name if self.current_player == 1 else self.p2_name
        if self.ai_thinking:
            t = time.time()
            dots = "." * (int(t*3)%4)
            turn_txt = f"🤖  Thinking{dots}"
        else:
            turn_txt = f"👉  {name}'s turn"
        draw_text_center(surf, turn_txt, FONT_MED, turn_col, WIN_W//2, 29)

        if self.message and self.message_timer > 0:
            alpha = min(1.0, self.message_timer) * 255
            msg_s = FONT_BIG.render(self.message, True, ACCENT_AMBER)
            msg_s.set_alpha(int(alpha))
            surf.blit(msg_s, (WIN_W//2 - msg_s.get_width()//2, 64))

    def _draw_panel(self, surf):
        draw_rounded_rect(surf, CARD,
                          pygame.Rect(self.panel_x-8, 0, 228, WIN_H), 0)
        px = self.panel_x + 10

        # Score cards
        for i, (name, col, sf) in enumerate([
            (self.p1_name, P1_COLOR, self.score_flash[0]),
            (self.p2_name, P2_COLOR, self.score_flash[1])]):
            y = 70 + i * 115
            c_bg = lerp_color(CARD2, col, 0.15 + 0.25*sf)
            draw_rounded_rect(surf, c_bg, pygame.Rect(px, y, 180, 100), 12,
                              2 if self.current_player == i+1 else 0, col)
            # avatar circle
            av_col = lerp_color(BG, col, 0.5)
            pygame.draw.circle(surf, av_col, (px+30, y+30), 20)
            emoji = "👤" if i==0 else ("🤖" if self.mode=="HvAI" else "👤")
            draw_text_center(surf, emoji, FONT_SM, WHITE, px+30, y+30)
            draw_text(surf, name[:12], FONT_SM, WHITE, px+58, y+20)
            score = self.game.scores[i]
            draw_text(surf, str(score), FONT_TITLE,
                      lerp_color(WHITE, col, 0.7), px+58, y+42)
            boxes_total = self.rows * self.cols
            pct = score / max(1, boxes_total)
            bar_w = 160
            pygame.draw.rect(surf, BG, pygame.Rect(px+10, y+82, bar_w, 8),
                             border_radius=4)
            pygame.draw.rect(surf, col,
                             pygame.Rect(px+10, y+82, int(bar_w*pct), 8),
                             border_radius=4)

        # Mode & difficulty badge
        badge_txt = f"{'vs AI' if self.mode=='HvAI' else 'vs Human'}  •  {self.difficulty}"
        draw_text_center(surf, badge_txt, FONT_XS, GRAY, px+90, 300)

        self.btn_undo.draw(surf)
        self.btn_menu.draw(surf)
        self.btn_quit.draw(surf)

    def _draw_grid(self, surf):
        # Box fills
        for r in range(self.rows):
            for c in range(self.cols):
                owner = self.game.boxes[r][c]
                if owner:
                    x1,y1 = self.dot_pos(r,c)
                    x2,y2 = self.dot_pos(r+1,c+1)
                    col = P1_COLOR if owner==1 else P2_COLOR
                    flash_t = self.flash_boxes.get((r,c), 0)
                    alpha = int(80 + 120 * max(0, flash_t))
                    box_s = pygame.Surface((x2-x1, y2-y1), pygame.SRCALPHA)
                    box_s.fill((*col, alpha))
                    surf.blit(box_s, (x1,y1))
                    # owner initial
                    mx_, my_ = (x1+x2)//2, (y1+y2)//2
                    icon = "🔵" if owner==1 else "🔴"
                    draw_text_center(surf, icon, FONT_SM, WHITE, mx_, my_)

        # Lines – all placed lines share one colour; most recent is yellow
        LINE_PLACED_COL = ACCENT_TEAL          # single colour for all drawn lines
        LINE_LAST_COL   = ACCENT_AMBER         # yellow for the last move

        for r in range(self.rows+1):
            for c in range(self.cols):
                x1,y1 = self.dot_pos(r,c)
                x2,y2 = self.dot_pos(r,c+1)
                if self.game.h_lines[r][c]:
                    col = LINE_LAST_COL if self.last_move == ('h',r,c) else LINE_PLACED_COL
                    pygame.draw.line(surf, col, (x1,y1), (x2,y2), self.line_thick)
                elif self.hover_move == ('h',r,c):
                    s = pygame.Surface((abs(x2-x1)+10, self.line_thick+10), pygame.SRCALPHA)
                    pygame.draw.line(s, (*LINE_PLACED_COL, 160),
                                     (5, s.get_height()//2),
                                     (s.get_width()-5, s.get_height()//2), self.line_thick)
                    surf.blit(s, (min(x1,x2)-5, y1-self.line_thick//2-5))
                else:
                    pygame.draw.line(surf, DARK_GRAY, (x1,y1), (x2,y2), 1)

        for r in range(self.rows):
            for c in range(self.cols+1):
                x1,y1 = self.dot_pos(r,c)
                x2,y2 = self.dot_pos(r+1,c)
                if self.game.v_lines[r][c]:
                    col = LINE_LAST_COL if self.last_move == ('v',r,c) else LINE_PLACED_COL
                    pygame.draw.line(surf, col, (x1,y1), (x2,y2), self.line_thick)
                elif self.hover_move == ('v',r,c):
                    s = pygame.Surface((self.line_thick+10, abs(y2-y1)+10), pygame.SRCALPHA)
                    pygame.draw.line(s, (*LINE_PLACED_COL, 160),
                                     (s.get_width()//2, 5),
                                     (s.get_width()//2, s.get_height()-5), self.line_thick)
                    surf.blit(s, (x1-self.line_thick//2-5, min(y1,y2)-5))
                else:
                    pygame.draw.line(surf, DARK_GRAY, (x1,y1), (x2,y2), 1)

        # Dots
        for r in range(self.rows+1):
            for c in range(self.cols+1):
                x,y = self.dot_pos(r,c)
                pygame.draw.circle(surf, DOT_COLOR, (x,y), self.dot_r)
                pygame.draw.circle(surf, BG2, (x,y), max(1,self.dot_r-2))
                pygame.draw.circle(surf, DOT_COLOR, (x,y), max(1,self.dot_r-3))

# ─────────────────────────── MENU SCREEN ────────────────────────────────────
class MenuScreen:
    def __init__(self):
        self._build()

    def _build(self):
        cx = WIN_W//2
        self.toggle_mode = Toggle(cx-180, 200, 360, 44,
                                  ["Human vs Human"," Human vs AI"], 1)
        self.toggle_diff = Toggle(cx-180, 330, 360, 44,
                                  ["Easy ","Medium ","Hard "], 1)
        self.spin_rows = Spinner(cx-220, 400, "Rows",    2, 8, 4)
        self.spin_cols = Spinner(cx+70,  400, "Columns", 2, 8, 4)
        self.btn_play  = Button(cx-140, 510, 280, 54, "Play!", ACCENT_BLUE, BG,
                                  radius=14, font=FONT_BIG)
        self.btn_quit  = Button(cx-80,  580, 160, 40, "Quit", DANGER, WHITE)
        self.p1_name = "Player 1"
        self.p2_name = "Player 2"
        self._t = 0.0

    def handle_event(self, event, state):
        self.toggle_mode.handle(event)
        self.toggle_diff.handle(event)
        self.spin_rows.handle(event)
        self.spin_cols.handle(event)
        if self.btn_play.clicked(event):
            modes = ["HvH","HvAI"]
            diffs = ["Easy","Medium","Hard"]
            state['screen']     = 'game'
            state['mode']       = modes[self.toggle_mode.selected]
            state['difficulty'] = diffs[self.toggle_diff.selected]
            state['rows']       = self.spin_rows.val
            state['cols']       = self.spin_cols.val
            state['p1_name']    = self.p1_name
            state['p2_name']    = self.p2_name
        if self.btn_quit.clicked(event):
            pygame.quit(); sys.exit()

    def update(self, dt, state):
        mx, my = pygame.mouse.get_pos()
        self._t += dt
        self.toggle_mode.update(dt)
        self.toggle_diff.update(dt)
        self.spin_rows.update(mx,my,dt)
        self.spin_cols.update(mx,my,dt)
        self.btn_play.update(mx,my,dt)
        self.btn_quit.update(mx,my,dt)

    def draw(self, surf):
        t = self._t
        cx = WIN_W//2

        # Title (static, no pulse)
        y0 = 60
        title_s = FONT_HUGE.render("Dots & Boxes", True, WHITE)
        surf.blit(title_s, (cx - title_s.get_width()//2, y0))

        sub = FONT_SM.render(" ", True, GRAY)
        surf.blit(sub, (cx - sub.get_width()//2, y0+68))

        # Sections
        draw_text_center(surf, "Game Mode", FONT_SM, GRAY, cx, 184)
        self.toggle_mode.draw(surf)

        draw_text_center(surf, "AI Difficulty", FONT_SM, GRAY, cx, 314)
        self.toggle_diff.draw(surf)

        draw_text_center(surf, "Grid Size", FONT_SM, GRAY, cx, 384)
        self.spin_rows.draw(surf)
        self.spin_cols.draw(surf)

        self.btn_play.draw(surf)
        self.btn_quit.draw(surf)

# ─────────────────────────── RESULT SCREEN ──────────────────────────────────
class ResultScreen:
    def __init__(self, winner, scores, p1_name, p2_name, prev):
        self.winner   = winner
        self.scores   = scores
        self.p1_name  = p1_name
        self.p2_name  = p2_name
        self.prev     = prev
        self._t       = 0.0
        self._burst_done = False
        cx = WIN_W//2
        self.btn_restart = Button(cx-230, 500, 200, 52, "Restart",  SUCCESS, BG)
        self.btn_menu    = Button(cx- 10, 500, 200, 52, "Main Menu",ACCENT_BLUE, BG)
        self.btn_quit    = Button(cx+210, 500, 140, 52, "Quit",     DANGER, WHITE)

    def handle_event(self, event, state):
        mx,my = pygame.mouse.get_pos()
        if self.btn_restart.clicked(event):
            r,c,mode,diff,p1,p2 = self.prev
            state['game_obj'] = None   # force fresh GameScreen creation
            state['screen'] = 'game'
            state['rows'] = r; state['cols'] = c
            state['mode'] = mode; state['difficulty'] = diff
            state['p1_name'] = p1; state['p2_name'] = p2
        if self.btn_menu.clicked(event):
            state['screen'] = 'menu'
        if self.btn_quit.clicked(event):
            pygame.quit(); sys.exit()

    def update(self, dt, state):
        mx,my = pygame.mouse.get_pos()
        self._t += dt
        self.btn_restart.update(mx,my,dt)
        self.btn_menu.update(mx,my,dt)
        self.btn_quit.update(mx,my,dt)
        if not self._burst_done and self._t > 0.2:
            col = P1_COLOR if self.winner==1 else (P2_COLOR if self.winner==2 else ACCENT_AMBER)
            for _ in range(5):
                x = random.randint(100, WIN_W-100)
                y = random.randint(100, WIN_H//2)
                burst(x, y, col, 25)
            self._burst_done = True

    def draw(self, surf):
        t = self._t
        cx = WIN_W//2

        if self.winner == 0:
            headline = " It's a Draw!"
        else:
            wname = self.p1_name if self.winner==1 else self.p2_name
            headline = f"🏆  {wname} Wins!"

        draw_text_center(surf, headline, FONT_TITLE, WHITE, cx, 150)

        # Score display
        for i,(name,col) in enumerate([(self.p1_name,P1_COLOR),(self.p2_name,P2_COLOR)]):
            bx = cx - 220 + i*220
            by = 240
            bw, bh = 180, 110
            draw_rounded_rect(surf, CARD, pygame.Rect(bx,by,bw,bh), 14,
                              3 if i+1==self.winner else 0,
                              P1_COLOR if i==0 else P2_COLOR)
            draw_text_center(surf, name[:14], FONT_SM, GRAY, bx+bw//2, by+28)
            draw_text_center(surf, str(self.scores[i]), FONT_TITLE,
                             col, bx+bw//2, by+68)
            if i+1 == self.winner:
                draw_text_center(surf, "👑", FONT_MED, WHITE, bx+bw//2, by+98)

        self.btn_restart.draw(surf)
        self.btn_menu.draw(surf)
        self.btn_quit.draw(surf)

# ─────────────────────────── MAIN LOOP ──────────────────────────────────────
def draw_background(surf):
    surf.fill(BG)
    # subtle grid
    for x in range(0, WIN_W, 60):
        pygame.draw.line(surf, (20,23,35), (x,0),(x,WIN_H))
    for y in range(0, WIN_H, 60):
        pygame.draw.line(surf, (20,23,35), (0,y),(WIN_W,y))

def main():
    state = {'screen': 'menu', 'game_obj': None}
    menu   = MenuScreen()
    game   = None
    result = None

    while True:
        dt = clock.tick(FPS) / 1000.0

        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                if state['screen'] == 'game':
                    state['screen'] = 'menu'
                elif state['screen'] == 'result':
                    state['screen'] = 'menu'
            if event.type == pygame.VIDEORESIZE:
                pass  # handled by RESIZABLE flag

            if state['screen'] == 'menu':
                menu.handle_event(event, state)
            elif state['screen'] == 'game' and game:
                game.handle_event(event, state)
            elif state['screen'] == 'result' and result:
                result.handle_event(event, state)

        # Transitions
        if state['screen'] == 'game' and (game is None or state.get('game_obj') is None):
            # Create a fresh game (covers both first launch and Restart)
            game = GameScreen(state['rows'], state['cols'],
                              state['mode'], state['difficulty'],
                              state['p1_name'], state['p2_name'])
            state['game_obj'] = game   # mark as created
            result = None
        elif state['screen'] == 'menu':
            game = None; result = None
            state['game_obj'] = None
            menu.update(dt, state)
        elif state['screen'] == 'result' and result is None:
            result = ResultScreen(state['winner'], state['scores'],
                                  state['p1_name'], state['p2_name'],
                                  state['prev'])
        elif state['screen'] == 'game':
            game.update(dt, state)
            if state['screen'] == 'result':
                result = None  # will be built next frame

        if state['screen'] == 'result' and result:
            result.update(dt, state)
            if state['screen'] != 'result':
                result = None

        # ── DRAW ──
        draw_background(screen)
        if state['screen'] == 'menu':
            menu.draw(screen)
        elif state['screen'] == 'game' and game:
            game.draw(screen)
        elif state['screen'] == 'result' and result:
            result.draw(screen)

        # Particles (global)
        particles[:] = [p for p in particles if p.update(dt)]
        for p in particles: p.draw(screen)

        pygame.display.flip()

if __name__ == "__main__":
    main()