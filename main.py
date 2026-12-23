import json
import math
import os
import random
import struct
import pygame

pygame.init()

BASE_W, BASE_H = 480, 800


def _get_save_path():
    # Android (python-for-android / Buildozer): usar almacenamiento privado de la app
    android_private = os.environ.get("ANDROID_PRIVATE") or os.environ.get("ANDROID_ARGUMENT")
    if android_private:
        base = android_private
    else:
        # Escritorio: guardar junto al script
        try:
            base = os.path.dirname(os.path.abspath(__file__))
        except NameError:
            base = os.getcwd()
    try:
        os.makedirs(base, exist_ok=True)
    except OSError:
        base = os.getcwd()
    return os.path.join(base, "save_data.json")


SAVE_FILE = _get_save_path()

SKINS_CATALOG = [
    {
        "id": "classic",
        "name": "CLÁSICA",
        "cost": 0,
        "palette": {"A": (56, 189, 248), "C": (224, 242, 254)},
        "border": (56, 189, 248),
        "bullet_style": "bolt",
        "bullet_color": (250, 204, 21),
        "bullet_core": (255, 255, 255),
        "rows": [
            "......C......",
            ".....CCC.....",
            ".....CCC.....",
            ".A..CCCCC..A.",
            "AA.ACCCCCCA.AA",
            "AAAAAAAAAAAAA",
            "AA.AAA.AAA.AA",
            "...AA...AA...",
        ],
    },
    {
        "id": "phoenix",
        "name": "FÉNIX SOLAR",
        "cost": 100,
        "palette": {"A": (251, 146, 60), "C": (254, 240, 138), "W": (248, 113, 113)},
        "border": (251, 146, 60),
        "bullet_style": "flame",
        "bullet_color": (249, 115, 22),
        "bullet_core": (254, 240, 138),
        "rows": [
            "......C......",
            ".....CWC.....",
            "...AA.C.AA...",
            "..AAAACAAAA..",
            "AA.AAWCWAA.AA",
            "AAAA.AAA.AAAA",
            "AA..A...A..AA",
            ".A.........A.",
        ],
    },
    {
        "id": "viper",
        "name": "VIPERA",
        "cost": 100,
        "palette": {"A": (52, 211, 153), "C": (209, 250, 229), "W": (16, 185, 129)},
        "border": (52, 211, 153),
        "bullet_style": "needle",
        "bullet_color": (16, 185, 129),
        "bullet_core": (209, 250, 229),
        "rows": [
            "......C......",
            ".....ACA.....",
            ".....ACA.....",
            "....AACAA....",
            "...AAWCWAA...",
            "..AAAWCWAAA..",
            ".AA..AAA..AA.",
            "AA...A.A...AA",
        ],
    },
    {
        "id": "nebula",
        "name": "NÉBULA",
        "cost": 100,
        "palette": {"A": (192, 132, 252), "C": (250, 232, 255), "W": (34, 211, 238)},
        "border": (192, 132, 252),
        "bullet_style": "orb",
        "bullet_color": (192, 132, 252),
        "bullet_core": (250, 232, 255),
        "rows": [
            "....C...C....",
            "...AAC.CAA...",
            "....AACAA....",
            ".AA.AWWWA.AA.",
            "AAAACCCCCAAAA",
            "AA.AA.A.AA.AA",
            "..A..A.A..A..",
            "....C...C....",
        ],
    },
    {
        "id": "comet",
        "name": "COMETA",
        "cost": 100,
        "palette": {"A": (59, 130, 246), "C": (186, 230, 253), "W": (244, 63, 94)},
        "border": (59, 130, 246),
        "bullet_style": "diamond",
        "bullet_color": (56, 189, 248),
        "bullet_core": (244, 63, 94),
        "rows": [
            "......W......",
            ".....WCW.....",
            "....AACAA....",
            "...AAACAAA...",
            ".AA.AACAA.AA.",
            "AAAA.AAA.AAAA",
            "A.AA..A..AA.A",
            "...A.....A...",
        ],
    },
    {
        "id": "valkyrie",
        "name": "VALKIRIA",
        "cost": 100,
        "palette": {"A": (244, 114, 182), "C": (254, 249, 195), "W": (226, 232, 240)},
        "border": (244, 114, 182),
        "bullet_style": "cross",
        "bullet_color": (244, 114, 182),
        "bullet_core": (254, 249, 195),
        "rows": [
            "......C......",
            ".W...CWC...W.",
            "WW..AACAA..WW",
            ".W.AAACAAA.W.",
            ".AAAAWCWAAAA.",
            "..AA.AAA.AA..",
            "...A.A.A.A...",
            "..W...W...W..",
        ],
    },
]

VALID_SKIN_IDS = [s["id"] for s in SKINS_CATALOG]

sound_enabled = False
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    sound_enabled = True
except pygame.error:
    sound_enabled = False


def get_skin_info(skin_id):
    for s in SKINS_CATALOG:
        if s["id"] == skin_id:
            return s
    return SKINS_CATALOG[0]


def default_slot_data(slot_idx):
    return {
        "name": f"JUGADOR {slot_idx}",
        "high_score": 0,
        "bank_coins": 0,
        "cannon_level": 0,
        "life_level": 0,
        "fire_rate_level": 0,
        "magnet_level": 0,
        "unlocked_skins": ["classic"],
        "selected_skin": "classic",
        "enemies_killed": 0,
        "bosses_defeated": 0,
        "games_played": 0,
        "max_wave": 1,
    }


def sanitize_slot_dict(raw, slot_idx):
    base = default_slot_data(slot_idx)
    if not isinstance(raw, dict):
        return base
    name = str(raw.get("name", base["name"])).strip().upper()[:12]
    if not name:
        name = base["name"]

    raw_unlocked = raw.get("unlocked_skins", ["classic"])
    unlocked = ["classic"]
    if isinstance(raw_unlocked, list):
        for sid in raw_unlocked:
            if sid in VALID_SKIN_IDS and sid not in unlocked:
                unlocked.append(sid)

    selected = raw.get("selected_skin", "classic")
    if selected not in unlocked:
        selected = "classic"

    return {
        "name": name,
        "high_score": max(0, int(raw.get("high_score", 0) or 0)),
        "bank_coins": max(0, int(raw.get("bank_coins", 0) or 0)),
        "cannon_level": max(0, min(3, int(raw.get("cannon_level", 0) or 0))),
        "life_level": max(0, min(7, int(raw.get("life_level", 0) or 0))),
        "fire_rate_level": max(0, min(4, int(raw.get("fire_rate_level", 0) or 0))),
        "magnet_level": max(0, min(4, int(raw.get("magnet_level", 0) or 0))),
        "unlocked_skins": unlocked,
        "selected_skin": selected,
        "enemies_killed": max(0, int(raw.get("enemies_killed", 0) or 0)),
        "bosses_defeated": max(0, int(raw.get("bosses_defeated", 0) or 0)),
        "games_played": max(0, int(raw.get("games_played", 0) or 0)),
        "max_wave": max(1, int(raw.get("max_wave", 1) or 1)),
    }


def create_clean_slots():
    return [default_slot_data(1), default_slot_data(2), default_slot_data(3)], 0


def load_slots_from_disk():
    if not os.path.exists(SAVE_FILE):
        return create_clean_slots()
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        raw_slots = data.get("slots", [])
        slots = [
            sanitize_slot_dict(raw_slots[i] if i < len(raw_slots) else None, i + 1)
            for i in range(3)
        ]
        active = max(0, min(2, int(data.get("active_slot", 0) or 0)))
        return slots, active
    except (OSError, ValueError, TypeError):
        return create_clean_slots()


def save_slots_to_disk(slots, active_slot):
    payload = {
        "active_slot": active_slot,
        "slots": [sanitize_slot_dict(slots[i], i + 1) for i in range(3)],
    }
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return True
    except OSError:
        return False


def make_tone_sound(samples):
    pcm = bytearray()
    for s in samples:
        clamped = max(-1.0, min(1.0, s))
        pcm.extend(struct.pack("<h", int(clamped * 32767)))
    return pygame.mixer.Sound(buffer=bytes(pcm))


def build_retro_sounds():
    if not sound_enabled:
        return {}

    sr = 22050
    sounds = {}

    n = int(sr * 0.08)
    sounds["shoot"] = make_tone_sound([
        math.sin(2.0 * math.pi * (920.0 - 520.0 * (i / n)) * (i / sr)) * (1.0 - i / n) * 0.35
        for i in range(n)
    ])

    n = int(sr * 0.22)
    rng = random.Random(42)
    sounds["explosion"] = make_tone_sound([
        (0.65 * rng.uniform(-1.0, 1.0) + 0.35 * math.sin(2.0 * math.pi * (160.0 - 90.0 * (i / n)) * (i / sr)))
        * ((1.0 - i / n) ** 1.6)
        * 0.45
        for i in range(n)
    ])

    n = int(sr * 0.18)
    sounds["powerup"] = make_tone_sound([
        math.sin(2.0 * math.pi * (440.0 + 440.0 * (i / n)) * (i / sr)) * (1.0 - (i / n) * 0.6) * 0.35
        for i in range(n)
    ])

    n = int(sr * 0.12)
    sounds["coin"] = make_tone_sound([
        math.sin(2.0 * math.pi * (987.77 if (i / n) < 0.45 else 1318.51) * (i / sr))
        * (1.0 - (i / n) * 0.5)
        * 0.32
        for i in range(n)
    ])

    n = int(sr * 0.24)
    hit_samples = []
    for i in range(n):
        t = i / sr
        env = 1.0 - (i / n)
        freq = 210.0 - 130.0 * (i / n)
        sq = 1.0 if math.sin(2.0 * math.pi * freq * t) >= 0 else -1.0
        hit_samples.append(sq * env * 0.35)
    sounds["hit"] = make_tone_sound(hit_samples)

    n = int(sr * 0.45)
    rng_boss = random.Random(99)
    sounds["boss_boom"] = make_tone_sound([
        (0.55 * rng_boss.uniform(-1.0, 1.0) + 0.45 * math.sin(2.0 * math.pi * (110.0 - 65.0 * (i / n)) * (i / sr)))
        * ((1.0 - i / n) ** 1.2)
        * 0.55
        for i in range(n)
    ])

    n = int(sr * 0.20)
    sounds["beam"] = make_tone_sound([
        (0.6 * math.sin(2.0 * math.pi * (760.0 + 280.0 * math.sin(i * 0.04)) * (i / sr))
         + 0.4 * math.sin(2.0 * math.pi * 1520.0 * (i / sr)))
        * (1.0 - (i / n) * 0.4)
        * 0.32
        for i in range(n)
    ])

    n = int(sr * 0.26)
    alert_samples = []
    for i in range(n):
        half = (i / n) < 0.5
        f = 520.0 if half else 360.0
        alert_samples.append(math.sin(2.0 * math.pi * f * (i / sr)) * (1.0 - (i / n) * 0.35) * 0.35)
    sounds["alert"] = make_tone_sound(alert_samples)

    return sounds


def apply_volume_to_sounds(sounds, volume_pct):
    if not sound_enabled:
        return
    vol = max(0.0, min(1.0, volume_pct / 100.0))
    for snd in sounds.values():
        try:
            snd.set_volume(vol)
        except pygame.error:
            pass


def play_snd(sounds, key):
    if sound_enabled and key in sounds:
        try:
            sounds[key].play()
        except pygame.error:
            pass


def sprite_from_matrix(rows, palette, pixel_size):
    h_cells = len(rows)
    w_cells = max((len(r) for r in rows), default=0)
    surf = pygame.Surface((w_cells * pixel_size, h_cells * pixel_size), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in palette:
                pygame.draw.rect(
                    surf,
                    palette[ch],
                    pygame.Rect(x * pixel_size, y * pixel_size, pixel_size, pixel_size),
                )
    return surf


def build_pixel_sprites():
    sprites = {}

    player_skins = {}
    for skin in SKINS_CATALOG:
        player_skins[skin["id"]] = sprite_from_matrix(
            skin["rows"],
            skin["palette"],
            pixel_size=4,
        )
    sprites["player_skins"] = player_skins
    sprites["player"] = player_skins["classic"]

    crab_f0 = [
        "..G.....G..",
        "...G...G...",
        "..GGGGGGG..",
        ".GG.GGG.GG.",
        "GGGGGGGGGGG",
        "G.GGGGGGG.G",
        "G.G.....G.G",
        "...GG.GG...",
    ]
    crab_f1 = [
        "..G.....G..",
        "G..G...G..G",
        "G.GGGGGGG.G",
        "GGG.GGG.GGG",
        "GGGGGGGGGGG",
        ".GGGGGGGGG.",
        "..G.....G..",
        ".G.......G.",
    ]
    sprites["crab"] = [
        sprite_from_matrix(crab_f0, {"G": (74, 222, 128)}, pixel_size=4),
        sprite_from_matrix(crab_f1, {"G": (74, 222, 128)}, pixel_size=4),
    ]

    squid_f0 = [
        "...YY...",
        "..YYYY..",
        ".YYYYYY.",
        "YY.YY.YY",
        "YYYYYYYY",
        "..Y..Y..",
        ".Y.YY.Y.",
        "Y.Y..Y.Y",
    ]
    squid_f1 = [
        "...YY...",
        "..YYYY..",
        ".YYYYYY.",
        "YY.YY.YY",
        "YYYYYYYY",
        ".Y.YY.Y.",
        "Y......Y",
        ".Y....Y.",
    ]
    sprites["squid"] = [
        sprite_from_matrix(squid_f0, {"Y": (250, 204, 21)}, pixel_size=4),
        sprite_from_matrix(squid_f1, {"Y": (250, 204, 21)}, pixel_size=4),
    ]

    zigzag_f0 = [
        "...MMMM...",
        "..MWWWWM..",
        ".MMMMMMMM.",
        "MM.MMMM.MM",
        ".MMMMMMMM.",
        "..M.MM.M..",
        ".M......M.",
        "M........M",
    ]
    zigzag_f1 = [
        "...MMMM...",
        "..MWWWWM..",
        ".MMMMMMMM.",
        "MM.MMMM.MM",
        ".MMMMMMMM.",
        "...M..M...",
        "..M....M..",
        ".M......M.",
    ]
    sprites["zigzag"] = [
        sprite_from_matrix(zigzag_f0, {"M": (192, 132, 252), "W": (243, 232, 255)}, pixel_size=4),
        sprite_from_matrix(zigzag_f1, {"M": (192, 132, 252), "W": (243, 232, 255)}, pixel_size=4),
    ]

    boss_rows = [
        "...R...........R...",
        "....R..OOOOO..R....",
        "..RRRRRRRRRRRRRRR..",
        ".RR.RRRRRRRRRRR.RR.",
        "RRRRR.ROOOOR.RRRRRR",
        "RR.RRRRRRRRRRR.RR..",
        "..R..RR.RRR.RR..R..",
        ".....R.......R.....",
    ]
    sprites["boss"] = sprite_from_matrix(
        boss_rows,
        {
            "R": (248, 113, 113),
            "O": (251, 146, 60),
        },
        pixel_size=5,
    )

    triple_rows = [
        "BBBBBBB",
        "B..W..B",
        "B.W.W.B",
        "BW.W.WB",
        "B..W..B",
        "B..W..B",
        "BBBBBBB",
    ]
    sprites["powerup_triple"] = sprite_from_matrix(
        triple_rows, {"B": (14, 116, 144), "W": (165, 243, 252)}, pixel_size=4
    )

    shield_rows = [
        ".PPPPP.",
        "PWWWWWP",
        "PW...WP",
        "PW.P.WP",
        "PW...WP",
        "PWWWWWP",
        ".PPPP.",
    ]
    sprites["powerup_shield"] = sprite_from_matrix(
        shield_rows, {"P": (147, 51, 234), "W": (243, 232, 255)}, pixel_size=4
    )

    beam_rows = [
        "...W...",
        "..WCW..",
        ".WCCCW.",
        "..WCW..",
        ".WCCCW.",
        "..WCW..",
        "...W...",
    ]
    sprites["powerup_beam"] = sprite_from_matrix(
        beam_rows, {"C": (34, 211, 238), "W": (255, 255, 255)}, pixel_size=4
    )

    coin_rows = [
        ".YYYY.",
        "YYWWYY",
        "YW..WY",
        "YW..WY",
        "YYWWYY",
        ".YYYY.",
    ]
    sprites["powerup_coin"] = sprite_from_matrix(
        coin_rows, {"Y": (250, 204, 21), "W": (254, 249, 195)}, pixel_size=4
    )

    return sprites


def draw_styled_bullet(target_surf, b, skin_info, triple_active):
    style = skin_info.get("bullet_style", "bolt")
    main_col = (34, 211, 238) if triple_active else skin_info.get("bullet_color", (250, 204, 21))
    core_col = (255, 255, 255) if triple_active else skin_info.get("bullet_core", (255, 255, 255))
    bx, by, bw, bh = int(b["x"]), int(b["y"]), int(b["w"]), int(b["h"])
    cx, cy = bx + bw // 2, by + bh // 2

    if style == "flame":
        pts = [(cx, by), (bx + bw, by + bh - 4), (cx, by + bh + 3), (bx, by + bh - 4)]
        pygame.draw.polygon(target_surf, main_col, pts)
        pygame.draw.rect(target_surf, core_col, pygame.Rect(cx - 1, by + 3, 2, 6))
    elif style == "needle":
        pygame.draw.rect(target_surf, main_col, pygame.Rect(cx - 1, by - 2, 3, bh + 4))
        pygame.draw.rect(target_surf, core_col, pygame.Rect(cx, by, 1, bh))
    elif style == "orb":
        pygame.draw.circle(target_surf, main_col, (cx, cy), 5)
        pygame.draw.circle(target_surf, core_col, (cx, cy), 2)
    elif style == "diamond":
        pts = [(cx, by - 1), (bx + bw + 1, cy), (cx, by + bh + 1), (bx - 1, cy)]
        pygame.draw.polygon(target_surf, main_col, pts)
        pygame.draw.circle(target_surf, core_col, (cx, cy), 2)
    elif style == "cross":
        pygame.draw.rect(target_surf, main_col, pygame.Rect(cx - 1, by, 3, bh))
        pygame.draw.rect(target_surf, main_col, pygame.Rect(bx - 2, cy - 2, bw + 4, 3))
        pygame.draw.rect(target_surf, core_col, pygame.Rect(cx - 1, cy - 1, 2, 2))
    else:
        pygame.draw.rect(target_surf, main_col, pygame.Rect(bx, by, bw, bh), border_radius=2)
        pygame.draw.rect(target_surf, core_col, pygame.Rect(cx - 1, by + 2, 2, bh - 4))


game_surface = pygame.Surface((BASE_W, BASE_H))
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
pygame.display.set_caption("Space Invaders")


def compute_viewport(win_w, win_h):
    if win_w <= 0 or win_h <= 0:
        return 1.0, BASE_W, BASE_H, 0, 0
    scale = min(win_w / BASE_W, win_h / BASE_H)
    scaled_w = max(1, int(BASE_W * scale))
    scaled_h = max(1, int(BASE_H * scale))
    offset_x = (win_w - scaled_w) // 2
    offset_y = (win_h - scaled_h) // 2
    return scale, scaled_w, scaled_h, offset_x, offset_y


def screen_to_game_pos(mx, my, scale, offset_x, offset_y):
    gx = (mx - offset_x) / scale
    gy = (my - offset_y) / scale
    return max(0.0, min(float(BASE_W), gx)), max(0.0, min(float(BASE_H), gy))


def create_starfield():
    stars = []
    layers = [
        (36, 22.0, 40.0, 1, (71, 85, 105)),
        (24, 52.0, 82.0, 2, (148, 163, 184)),
        (12, 105.0, 150.0, 3, (226, 232, 240)),
    ]
    for count, min_spd, max_spd, size, color in layers:
        for _ in range(count):
            stars.append({
                "x": random.uniform(0.0, float(BASE_W)),
                "y": random.uniform(0.0, float(BASE_H)),
                "speed": random.uniform(min_spd, max_spd),
                "size": size,
                "color": color,
            })
    return stars


def update_and_draw_starfield(target_surf, stars, dt, move=True):
    for st in stars:
        if move:
            st["y"] += st["speed"] * dt
            if st["y"] > BASE_H + st["size"]:
                st["y"] = -float(st["size"])
                st["x"] = random.uniform(0.0, float(BASE_W))
        pygame.draw.rect(
            target_surf,
            st["color"],
            pygame.Rect(int(st["x"]), int(st["y"]), st["size"], st["size"]),
        )


clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 32)
small_font = pygame.font.SysFont(None, 24)
big_font = pygame.font.SysFont(None, 48)
title_font = pygame.font.SysFont(None, 56)


def draw_text(target_surf, text, font_obj, color, center_pos):
    surf = font_obj.render(text, True, color)
    rect = surf.get_rect(center=center_pos)
    target_surf.blit(surf, rect)


def draw_button(target_surf, rect, text, bg_color, border_color, text_color=(255, 255, 255), text_font=None):
    pygame.draw.rect(target_surf, bg_color, rect, border_radius=10)
    pygame.draw.rect(target_surf, border_color, rect, 2, border_radius=10)
    draw_text(target_surf, text, text_font or font, text_color, rect.center)


def spawn_explosion(particles, cx, cy, base_color=(74, 222, 128), count=16, max_spd=250.0):
    palette = [base_color, (250, 204, 21), (251, 146, 60), (248, 113, 113)]
    for _ in range(count):
        angle = random.uniform(0.0, 2.0 * math.pi)
        speed = random.uniform(65.0, max_spd)
        life = random.uniform(0.28, 0.65)
        particles.append({
            "x": cx,
            "y": cy,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed - 35.0,
            "life": life,
            "max_life": life,
            "size": random.randint(3, 8),
            "color": random.choice(palette),
        })


def spawn_floating_text(popups, text, x, y, color=(250, 204, 21), duration=0.85):
    popups.append({
        "text": text,
        "x": float(x),
        "y": float(y),
        "vy": -52.0,
        "life": duration,
        "max_life": duration,
        "color": color,
    })


def roll_enemy_drop():
    """Probabilidad total 25%: moneda 12%, rayo 5%, triple 4%, escudo 4%."""
    r = random.random()
    if r < 0.12:
        return "coin"
    if r < 0.17:
        return "beam"
    if r < 0.21:
        return "triple"
    if r < 0.25:
        return "shield"
    return None


BOSS_PATTERNS = ("fan", "burst", "diag", "charge")


def create_boss_entity(wave_num, boss_sprite):
    tier = max(1, wave_num // 5)
    max_hp = 3 * tier
    bw, bh = boss_sprite.get_width(), boss_sprite.get_height()
    return {
        "x": BASE_W / 2 - bw / 2,
        "y": 105.0,
        "w": bw,
        "h": bh,
        "hp": max_hp,
        "max_hp": max_hp,
        "speed": 95.0 + (tier - 1) * 18.0,
        "dir": 1,
        "pattern": "fan",
        "pattern_timer": 3.5,
        "attack_timer": 0.9,
        "burst_left": 0,
        "burst_gap": 0.0,
        "flash_timer": 0.0,
    }


def create_wave(wave_num, boss_sprite):
    w_base = BASE_W
    if wave_num % 5 == 0:
        return [], 0.0, None, True

    common_hp_mult = 2 ** (wave_num // 10)

    cols = 6
    rows = min(5, 3 + (wave_num - 1) // 2)
    inv_w, inv_h = 44, 32
    gap_x, gap_y = 18, 16
    grid_w = cols * inv_w + (cols - 1) * gap_x
    start_x = (w_base - grid_w) // 2
    start_y = 90

    enemies = []
    for r in range(rows):
        for c in range(cols):
            if wave_num >= 2 and (r + c) % 4 == 0:
                kind = "zigzag"
            elif r == 0:
                kind = "squid"
            else:
                kind = "crab"

            base_x = float(start_x + c * (inv_w + gap_x))
            base_y = float(start_y + r * (inv_h + gap_y))
            enemies.append({
                "x": base_x,
                "y": base_y,
                "base_x": base_x,
                "w": inv_w,
                "h": inv_h,
                "kind": kind,
                "hp": common_hp_mult,
                "max_hp": common_hp_mult,
                "flash_timer": 0.0,
                "zig_phase": c * 0.85 + r * 0.45,
                "zig_amp": 16.0 if kind == "zigzag" else 0.0,
            })

    return enemies, 48.0 + (wave_num - 1) * 11.0, None, False


def build_player_bullets(player_x, player_w, player_y, cannon_level, triple_active):
    cx = player_x + player_w / 2 - 3
    sy = player_y - 14
    shots = []

    if cannon_level <= 0:
        shots.append({"x": cx, "y": sy, "w": 6, "h": 14, "vx": 0.0})
    elif cannon_level == 1:
        shots.append({"x": cx - 7, "y": sy, "w": 6, "h": 14, "vx": 0.0})
        shots.append({"x": cx + 7, "y": sy, "w": 6, "h": 14, "vx": 0.0})
    elif cannon_level == 2:
        shots.append({"x": cx, "y": sy - 3, "w": 6, "h": 14, "vx": 0.0})
        shots.append({"x": cx - 12, "y": sy + 2, "w": 6, "h": 14, "vx": 0.0})
        shots.append({"x": cx + 12, "y": sy + 2, "w": 6, "h": 14, "vx": 0.0})
    else:
        shots.append({"x": cx - 6, "y": sy - 3, "w": 6, "h": 14, "vx": 0.0})
        shots.append({"x": cx + 6, "y": sy - 3, "w": 6, "h": 14, "vx": 0.0})
        shots.append({"x": cx - 16, "y": sy + 3, "w": 6, "h": 14, "vx": 0.0})
        shots.append({"x": cx + 16, "y": sy + 3, "w": 6, "h": 14, "vx": 0.0})

    if triple_active:
        shots.append({"x": cx - 10, "y": sy + 4, "w": 6, "h": 14, "vx": -130.0})
        shots.append({"x": cx + 10, "y": sy + 4, "w": 6, "h": 14, "vx": 130.0})

    return shots


def draw_boss_hud(target_surf, boss, wave_num):
    bar_w = BASE_W - 48
    bar_h = 14
    bar_x = 24
    bar_y = 84

    ratio = max(0.0, boss["hp"] / boss["max_hp"])
    if ratio > 0.5:
        fill_color = (248, 113, 113)
    elif ratio > 0.25:
        fill_color = (251, 146, 60)
    else:
        fill_color = (239, 68, 68)

    label_surf = small_font.render(
        f"JEFE OLEADA {wave_num}  ({boss['hp']}/{boss['max_hp']}) · {boss['pattern'].upper()}",
        True,
        (254, 202, 202),
    )
    target_surf.blit(label_surf, (bar_x, bar_y - 18))

    pygame.draw.rect(target_surf, (51, 65, 85), pygame.Rect(bar_x, bar_y, bar_w, bar_h), border_radius=4)
    if ratio > 0.0:
        pygame.draw.rect(
            target_surf,
            fill_color,
            pygame.Rect(bar_x, bar_y, int(bar_w * ratio), bar_h),
            border_radius=4,
        )
    pygame.draw.rect(target_surf, (226, 232, 240), pygame.Rect(bar_x, bar_y, bar_w, bar_h), 2, border_radius=4)


def get_beam_rect(player_x, player_w, player_y):
    beam_w = 18
    bx = int(player_x + player_w / 2 - beam_w / 2)
    by = 0
    bh = max(1, int(player_y))
    return pygame.Rect(bx, by, beam_w, bh)


def draw_light_beam(target_surf, player_x, player_w, player_y, beam_timer):
    cx = int(player_x + player_w / 2)
    top_y = 0
    bot_y = int(player_y)
    if bot_y <= top_y:
        return

    pulse = 0.85 + 0.15 * math.sin(beam_timer * 28.0)
    outer_w = max(10, int(22 * pulse))
    core_w = max(4, int(8 * pulse))

    outer_surf = pygame.Surface((outer_w, bot_y), pygame.SRCALPHA)
    outer_surf.fill((34, 211, 238, 95))
    target_surf.blit(outer_surf, (cx - outer_w // 2, top_y))

    mid_w = max(6, int(14 * pulse))
    pygame.draw.rect(target_surf, (125, 211, 252), pygame.Rect(cx - mid_w // 2, top_y, mid_w, bot_y))
    pygame.draw.rect(target_surf, (255, 255, 255), pygame.Rect(cx - core_w // 2, top_y, core_w, bot_y))


def build_onscreen_keypad():
    rows = [
        list("1234567890"),
        list("QWERTYUIOP"),
        list("ASDFGHJKL"),
        list("ZXCVBNM"),
    ]
    buttons = []
    key_w, key_h, gap = 40, 42, 5
    start_y = 335
    for r_idx, keys in enumerate(rows):
        row_w = len(keys) * key_w + (len(keys) - 1) * gap
        sx = (BASE_W - row_w) // 2
        y = start_y + r_idx * (key_h + gap)
        for c_idx, ch in enumerate(keys):
            rect = pygame.Rect(sx + c_idx * (key_w + gap), y, key_w, key_h)
            buttons.append((rect, ch))

    del_rect = pygame.Rect(34, start_y + 4 * (key_h + gap) + 4, 128, 44)
    space_rect = pygame.Rect(172, start_y + 4 * (key_h + gap) + 4, 136, 44)
    ok_rect = pygame.Rect(318, start_y + 4 * (key_h + gap) + 4, 128, 44)
    return buttons, del_rect, space_rect, ok_rect


def main():
    MAX_CANNON_LEVEL = 3
    MAX_LIFE_LEVEL = 7
    MAX_FIRE_RATE_LEVEL = 4
    MAX_MAGNET_LEVEL = 4
    DEFAULT_VOLUME_PCT = 75
    KEY_MOVE_SPEED = 360.0

    sounds = build_retro_sounds()
    sprites = build_pixel_sprites()
    stars = create_starfield()

    slots, active_slot = load_slots_from_disk()
    slot_rects = [
        pygame.Rect(26, 168, BASE_W - 52, 82),
        pygame.Rect(26, 258, BASE_W - 52, 82),
        pygame.Rect(26, 348, BASE_W - 52, 82),
    ]
    slot_rename_btn_rect = pygame.Rect(26, 442, 136, 46)
    slot_save_btn_rect = pygame.Rect(172, 442, 136, 46)
    slot_delete_btn_rect = pygame.Rect(318, 442, 136, 46)
    slot_back_rect = pygame.Rect(BASE_W // 2 - 110, 504, 220, 50)

    keypad_buttons, keypad_del_rect, keypad_space_rect, keypad_ok_rect = build_onscreen_keypad()
    rename_cancel_rect = pygame.Rect(BASE_W // 2 - 110, 610, 220, 44)

    unsaved_save_rect = pygame.Rect(44, 345, BASE_W - 88, 46)
    unsaved_discard_rect = pygame.Rect(44, 401, BASE_W - 88, 46)
    unsaved_cancel_rect = pygame.Rect(44, 457, BASE_W - 88, 46)

    delete_confirm_rect = pygame.Rect(44, 368, BASE_W - 88, 48)
    delete_cancel_rect = pygame.Rect(44, 428, BASE_W - 88, 48)

    player_name = ""
    high_score = 0
    bank_coins = 0
    cannon_level = 0
    life_level = 0
    fire_rate_level = 0
    magnet_level = 0
    unlocked_skins = ["classic"]
    selected_skin = "classic"
    enemies_killed = 0
    bosses_defeated = 0
    games_played = 0
    max_wave = 1

    draft_name = ""
    new_record = False
    save_banner_timer = 0.0
    save_banner_text = ""

    pending_unsaved_action = None
    pending_target_slot = None
    state_before_unsaved = "menu"

    def get_active_player_sprite():
        return sprites["player_skins"].get(selected_skin, sprites["player"])

    def current_session_dict():
        clean_name = player_name.strip().upper()[:12]
        if not clean_name:
            clean_name = f"JUGADOR {active_slot + 1}"
        clean_unlocked = ["classic"]
        for sid in unlocked_skins:
            if sid in VALID_SKIN_IDS and sid not in clean_unlocked:
                clean_unlocked.append(sid)
        clean_selected = selected_skin if selected_skin in clean_unlocked else "classic"
        return {
            "name": clean_name,
            "high_score": max(0, int(high_score)),
            "bank_coins": max(0, int(bank_coins)),
            "cannon_level": max(0, min(MAX_CANNON_LEVEL, int(cannon_level))),
            "life_level": max(0, min(MAX_LIFE_LEVEL, int(life_level))),
            "fire_rate_level": max(0, min(MAX_FIRE_RATE_LEVEL, int(fire_rate_level))),
            "magnet_level": max(0, min(MAX_MAGNET_LEVEL, int(magnet_level))),
            "unlocked_skins": clean_unlocked,
            "selected_skin": clean_selected,
            "enemies_killed": max(0, int(enemies_killed)),
            "bosses_defeated": max(0, int(bosses_defeated)),
            "games_played": max(0, int(games_played)),
            "max_wave": max(1, int(max_wave)),
        }

    def has_unsaved_changes():
        saved_snap = sanitize_slot_dict(slots[active_slot], active_slot + 1)
        return current_session_dict() != saved_snap

    def load_session_from_slot(slot_index):
        nonlocal active_slot, player_name, high_score, bank_coins
        nonlocal cannon_level, life_level, fire_rate_level, magnet_level
        nonlocal unlocked_skins, selected_skin, new_record
        nonlocal enemies_killed, bosses_defeated, games_played, max_wave
        active_slot = max(0, min(2, slot_index))
        data = sanitize_slot_dict(slots[active_slot], active_slot + 1)
        slots[active_slot] = data
        player_name = data["name"]
        high_score = data["high_score"]
        bank_coins = data["bank_coins"]
        cannon_level = data["cannon_level"]
        life_level = data["life_level"]
        fire_rate_level = data["fire_rate_level"]
        magnet_level = data["magnet_level"]
        unlocked_skins = list(data["unlocked_skins"])
        selected_skin = data["selected_skin"]
        enemies_killed = data["enemies_killed"]
        bosses_defeated = data["bosses_defeated"]
        games_played = data["games_played"]
        max_wave = data["max_wave"]
        new_record = False

    def save_session_to_slot(custom_msg=None):
        nonlocal save_banner_timer, save_banner_text, player_name
        snap = current_session_dict()
        player_name = snap["name"]
        slots[active_slot] = snap
        ok = save_slots_to_disk(slots, active_slot)
        if ok:
            save_banner_text = custom_msg or f"GUARDADO EN {SAVE_FILE} (S{active_slot + 1})"
            play_snd(sounds, "powerup")
        else:
            save_banner_text = "ERROR AL ESCRIBIR save_data.json"
            play_snd(sounds, "hit")
        save_banner_timer = 1.6

    def delete_active_slot():
        nonlocal save_banner_timer, save_banner_text
        slots[active_slot] = default_slot_data(active_slot + 1)
        load_session_from_slot(active_slot)
        save_slots_to_disk(slots, active_slot)
        save_banner_text = f"SLOT {active_slot + 1} BORRADO"
        save_banner_timer = 1.6
        play_snd(sounds, "hit")

    def prompt_unsaved_guard(action_name, target_slot=None):
        nonlocal pending_unsaved_action, pending_target_slot, state_before_unsaved, state
        if has_unsaved_changes():
            pending_unsaved_action = action_name
            pending_target_slot = target_slot
            state_before_unsaved = state
            state = "unsaved_prompt"
            play_snd(sounds, "alert")
            return True
        return False

    load_session_from_slot(active_slot)

    volume_pct = DEFAULT_VOLUME_PCT
    apply_volume_to_sounds(sounds, volume_pct)

    win_w, win_h = screen.get_size()
    scale, scaled_w, scaled_h, offset_x, offset_y = compute_viewport(win_w, win_h)

    pause_btn_rect = pygame.Rect(BASE_W - 62, 12, 46, 42)
    start_btn_rect = pygame.Rect(BASE_W // 2 - 120, 314, 240, 46)
    menu_shop_btn_rect = pygame.Rect(BASE_W // 2 - 120, 366, 115, 44)
    menu_skins_btn_rect = pygame.Rect(BASE_W // 2 + 5, 366, 115, 44)
    menu_slots_btn_rect = pygame.Rect(BASE_W // 2 - 120, 416, 240, 44)
    menu_save_btn_rect = pygame.Rect(BASE_W // 2 - 120, 466, 115, 42)
    menu_options_btn_rect = pygame.Rect(BASE_W // 2 + 5, 466, 115, 42)
    menu_credits_btn_rect = pygame.Rect(BASE_W // 2 - 120, 514, 240, 42)

    skin_rects = [
        pygame.Rect(28, 174 + i * 66, BASE_W - 56, 58)
        for i in range(len(SKINS_CATALOG))
    ]
    skins_back_rect = pygame.Rect(BASE_W // 2 - 110, 590, 220, 50)

    resume_btn_rect = pygame.Rect(BASE_W // 2 - 115, BASE_H // 2 - 84, 230, 46)
    pause_save_btn_rect = pygame.Rect(BASE_W // 2 - 115, BASE_H // 2 - 30, 230, 46)
    restart_pause_btn_rect = pygame.Rect(BASE_W // 2 - 115, BASE_H // 2 + 24, 230, 46)
    pause_menu_save_btn_rect = pygame.Rect(BASE_W // 2 - 115, BASE_H // 2 + 78, 230, 46)

    gameover_play_rect = pygame.Rect(BASE_W // 2 - 115, BASE_H // 2 + 22, 230, 44)
    gameover_shop_rect = pygame.Rect(BASE_W // 2 - 115, BASE_H // 2 + 72, 230, 44)
    gameover_save_rect = pygame.Rect(BASE_W // 2 - 115, BASE_H // 2 + 122, 230, 44)
    gameover_menu_save_rect = pygame.Rect(BASE_W // 2 - 115, BASE_H // 2 + 172, 230, 44)

    shop_cannon_rect = pygame.Rect(28, 198, BASE_W - 56, 62)
    shop_life_rect = pygame.Rect(28, 270, BASE_W - 56, 62)
    shop_firerate_rect = pygame.Rect(28, 342, BASE_W - 56, 62)
    shop_magnet_rect = pygame.Rect(28, 414, BASE_W - 56, 62)
    shop_back_rect = pygame.Rect(BASE_W // 2 - 110, 502, 220, 52)

    vol_down_rect = pygame.Rect(64, 290, 90, 54)
    vol_mute_rect = pygame.Rect(174, 290, 132, 54)
    vol_up_rect = pygame.Rect(326, 290, 90, 54)
    panel_back_rect = pygame.Rect(BASE_W // 2 - 110, 465, 220, 52)

    player_w, player_h = sprites["player"].get_width(), sprites["player"].get_height()
    player_x = BASE_W // 2 - player_w // 2
    player_y = BASE_H - 95
    target_x = None

    lives = 3 + life_level
    score = 0
    run_coins = 0
    wave = 1
    state = "menu"
    return_state_from_panel = "menu"

    streak_kills = 0
    score_mult = 1

    boss_warning_timer = 0.0

    shake_timer = 0.0
    shake_magnitude = 0.0

    anim_timer = 0.0
    anim_frame = 0
    zig_clock = 0.0

    bullets = []
    enemy_bullets = []
    drops = []
    particles = []
    popups = []

    triple_timer = 0.0
    temp_shield_timer = 0.0

    BEAM_DURATION = 3.0
    BEAM_TICK_INTERVAL = 1.0
    beam_timer = 0.0
    beam_tick_timer = 0.0

    shoot_cooldown = 0.0
    base_shoot_interval = 0.34
    enemy_shoot_timer = 0.0

    enemies, enemy_speed, boss, _ = create_wave(wave, sprites["boss"])
    enemy_dir = 1

    def get_current_shoot_interval():
        cadence_mult = 1.0 + 0.25 * fire_rate_level
        return base_shoot_interval / cadence_mult

    def get_cannon_upgrade_cost():
        if cannon_level >= MAX_CANNON_LEVEL:
            return None
        return 15 * (cannon_level + 1)

    def get_life_upgrade_cost():
        if life_level >= MAX_LIFE_LEVEL:
            return None
        return 10 * (life_level + 1)

    def get_fire_rate_upgrade_cost():
        if fire_rate_level >= MAX_FIRE_RATE_LEVEL:
            return None
        return 12 * (fire_rate_level + 1)

    def get_magnet_upgrade_cost():
        if magnet_level >= MAX_MAGNET_LEVEL:
            return None
        return 12 * (magnet_level + 1)

    def select_or_buy_skin(skin_info):
        nonlocal bank_coins, selected_skin, save_banner_timer, save_banner_text
        sid = skin_info["id"]
        if sid in unlocked_skins:
            selected_skin = sid
            play_snd(sounds, "coin")
            save_banner_text = f"SKIN {skin_info['name']} EQUIPADA"
            save_banner_timer = 1.3
            return True

        cost = skin_info["cost"]
        if bank_coins < cost:
            play_snd(sounds, "hit")
            save_banner_text = f"NECESITAS {cost} MONEDAS"
            save_banner_timer = 1.3
            return False

        bank_coins -= cost
        unlocked_skins.append(sid)
        selected_skin = sid
        play_snd(sounds, "powerup")
        save_banner_text = f"¡DESBLOQUEASTE {skin_info['name']}!"
        save_banner_timer = 1.5
        return True

    def set_volume(new_vol):
        nonlocal volume_pct
        volume_pct = max(0, min(100, int(new_vol)))
        apply_volume_to_sounds(sounds, volume_pct)
        if volume_pct > 0:
            play_snd(sounds, "coin")

    def trigger_shake(duration=0.18, magnitude=5.0):
        nonlocal shake_timer, shake_magnitude
        shake_timer = max(shake_timer, duration)
        shake_magnitude = max(shake_magnitude, magnitude)

    def sync_highscore():
        nonlocal high_score, new_record
        if score > high_score:
            high_score = score
            new_record = True

    def add_coin():
        nonlocal run_coins, bank_coins
        run_coins += 1
        bank_coins += 1

    def award_points(base_pts, px=None, py=None, color=(250, 204, 21)):
        nonlocal score
        gained = int(base_pts * score_mult)
        score += gained
        sync_highscore()
        if px is not None and py is not None:
            label = f"+{gained}" if score_mult == 1 else f"+{gained} (x{score_mult})"
            spawn_floating_text(popups, label, px, py, color=color)

    def register_enemy_kill():
        nonlocal streak_kills, score_mult, enemies_killed
        enemies_killed += 1
        streak_kills += 1
        new_mult = 1 + (streak_kills // 10)
        if new_mult > score_mult:
            score_mult = new_mult
            spawn_floating_text(
                popups,
                f"¡MULTI x{score_mult}!",
                player_x + player_w / 2,
                player_y - 28,
                color=(56, 189, 248),
                duration=1.1,
            )

    def handle_boss_defeated():
        nonlocal boss, bosses_defeated
        bosses_defeated += 1
        play_snd(sounds, "boss_boom")
        trigger_shake(0.32, 9.0)
        spawn_explosion(
            particles,
            boss["x"] + boss["w"] / 2,
            boss["y"] + boss["h"] / 2,
            base_color=(248, 113, 113),
            count=45,
            max_spd=340.0,
        )
        award_points(150, boss["x"] + boss["w"] / 2, boss["y"] + boss["h"] / 2, color=(251, 146, 60))
        drop_x = boss["x"] + boss["w"] / 2 - 14
        drop_y = boss["y"] + boss["h"]
        boss = None
        setup_wave(wave + 1)
        drops.append({
            "x": drop_x,
            "y": drop_y,
            "w": 28,
            "h": 28,
            "kind": random.choice(["coin", "triple", "shield", "beam"]),
        })

    def handle_common_enemy_hit(enemy, dmg, surviving_list):
        enemy["hp"] -= dmg
        enemy["flash_timer"] = 0.08
        if enemy["hp"] <= 0:
            register_enemy_kill()
            base_e = 25 if enemy["kind"] == "zigzag" else (20 if enemy["kind"] == "squid" else 10)
            award_points(base_e, enemy["x"] + enemy["w"] / 2, enemy["y"])
            play_snd(sounds, "explosion")
            trigger_shake(0.07, 2.0)
            exp_col = (
                (192, 132, 252)
                if enemy["kind"] == "zigzag"
                else ((250, 204, 21) if enemy["kind"] == "squid" else (74, 222, 128))
            )
            spawn_explosion(
                particles,
                enemy["x"] + enemy["w"] / 2,
                enemy["y"] + enemy["h"] / 2,
                base_color=exp_col,
                count=18,
            )
            drop_kind = roll_enemy_drop()
            if drop_kind:
                drops.append({
                    "x": enemy["x"] + enemy["w"] / 2 - 14,
                    "y": enemy["y"] + enemy["h"],
                    "w": 24 if drop_kind == "coin" else 28,
                    "h": 24 if drop_kind == "coin" else 28,
                    "kind": drop_kind,
                })
            return True
        surviving_list.append(enemy)
        return False

    def apply_damage_to_player():
        nonlocal lives, streak_kills, score_mult, state
        lives -= 1
        streak_kills = 0
        score_mult = 1
        play_snd(sounds, "hit")
        trigger_shake(0.24, 7.0)
        spawn_floating_text(
            popups,
            "-1 VIDA",
            player_x + player_w / 2,
            player_y - 18,
            color=(248, 113, 113),
            duration=1.0,
        )
        spawn_explosion(
            particles,
            player_x + player_w / 2,
            player_y + player_h / 2,
            base_color=get_skin_info(selected_skin)["palette"]["A"],
            count=14,
        )
        if lives <= 0:
            lives = 0
            sync_highscore()
            state = "gameover"

    def trigger_single_use_beam():
        nonlocal beam_timer, beam_tick_timer
        beam_timer = BEAM_DURATION
        beam_tick_timer = 0.0
        play_snd(sounds, "beam")
        trigger_shake(0.14, 3.0)

    def setup_wave(next_wave_num):
        nonlocal wave, max_wave, enemy_bullets, drops, enemies, enemy_speed, boss, enemy_dir, boss_warning_timer
        wave = next_wave_num
        if wave > max_wave:
            max_wave = wave
        enemy_bullets = []
        drops = []
        enemy_dir = 1
        enemies, enemy_speed, boss, needs_warning = create_wave(wave, sprites["boss"])
        if needs_warning:
            boss_warning_timer = 1.35
            play_snd(sounds, "alert")
        else:
            boss_warning_timer = 0.0

    def reset_game(start_now=True):
        nonlocal player_x, target_x, lives, score, run_coins, wave, state, new_record
        nonlocal streak_kills, score_mult, boss_warning_timer, shake_timer, shake_magnitude
        nonlocal anim_timer, anim_frame, zig_clock, games_played
        nonlocal bullets, enemy_bullets, drops, particles, popups
        nonlocal triple_timer, temp_shield_timer, beam_timer, beam_tick_timer
        nonlocal shoot_cooldown, enemy_shoot_timer

        if start_now:
            games_played += 1
        player_x = BASE_W // 2 - player_w // 2
        target_x = None
        lives = 3 + life_level
        score = 0
        run_coins = 0
        streak_kills = 0
        score_mult = 1
        boss_warning_timer = 0.0
        shake_timer = 0.0
        shake_magnitude = 0.0
        new_record = False
        state = "playing" if start_now else "menu"
        anim_timer = 0.0
        anim_frame = 0
        zig_clock = 0.0
        bullets = []
        enemy_bullets = []
        drops = []
        particles = []
        popups = []
        triple_timer = 0.0
        temp_shield_timer = 0.0
        beam_timer = 0.0
        beam_tick_timer = 0.0
        shoot_cooldown = 0.0
        enemy_shoot_timer = 0.0

        setup_wave(1)

    def buy_cannon_upgrade():
        nonlocal bank_coins, cannon_level
        cost = get_cannon_upgrade_cost()
        if cost is None or bank_coins < cost:
            play_snd(sounds, "hit")
            return False
        bank_coins -= cost
        cannon_level += 1
        play_snd(sounds, "powerup")
        return True

    def buy_life_upgrade():
        nonlocal bank_coins, life_level
        cost = get_life_upgrade_cost()
        if cost is None or bank_coins < cost:
            play_snd(sounds, "hit")
            return False
        bank_coins -= cost
        life_level += 1
        play_snd(sounds, "powerup")
        return True

    def buy_fire_rate_upgrade():
        nonlocal bank_coins, fire_rate_level
        cost = get_fire_rate_upgrade_cost()
        if cost is None or bank_coins < cost:
            play_snd(sounds, "hit")
            return False
        bank_coins -= cost
        fire_rate_level += 1
        play_snd(sounds, "powerup")
        return True

    def buy_magnet_upgrade():
        nonlocal bank_coins, magnet_level
        cost = get_magnet_upgrade_cost()
        if cost is None or bank_coins < cost:
            play_snd(sounds, "hit")
            return False
        bank_coins -= cost
        magnet_level += 1
        play_snd(sounds, "powerup")
        return True

    def confirm_draft_name():
        nonlocal player_name, state
        cleaned = draft_name.strip().upper()[:12]
        player_name = cleaned if cleaned else f"JUGADOR {active_slot + 1}"
        state = "slots"
        play_snd(sounds, "coin")

    def execute_pending_action(action_name, target_slot):
        nonlocal running, state
        if action_name == "quit":
            running = False
        elif action_name == "back_to_menu":
            state = "menu"
        elif action_name == "switch_slot" and target_slot is not None:
            load_session_from_slot(target_slot)
            play_snd(sounds, "coin")
            state = "slots"
        elif action_name == "delete_slot":
            delete_active_slot()
            state = "slots"
        else:
            state = state_before_unsaved

    def save_and_go_menu():
        nonlocal state, target_x
        sync_highscore()
        save_session_to_slot(f"GUARDADO Y AL MENÚ · S{active_slot + 1}")
        target_x = None
        state = "menu"

    running = True
    while running:
        dt = clock.tick(60) / 1000.0

        cur_w, cur_h = screen.get_size()
        if (cur_w, cur_h) != (win_w, win_h):
            win_w, win_h = cur_w, cur_h
            scale, scaled_w, scaled_h, offset_x, offset_y = compute_viewport(win_w, win_h)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if state == "unsaved_prompt":
                    running = False
                elif not prompt_unsaved_guard("quit"):
                    running = False

            elif event.type == pygame.KEYDOWN:
                if state == "rename":
                    if event.key == pygame.K_RETURN:
                        confirm_draft_name()
                    elif event.key == pygame.K_BACKSPACE:
                        draft_name = draft_name[:-1]
                    elif event.key == pygame.K_ESCAPE:
                        state = "slots"
                    elif event.unicode and event.unicode.isalnum() and len(draft_name) < 12:
                        draft_name += event.unicode.upper()
                    elif event.unicode == " " and len(draft_name) < 12 and draft_name:
                        draft_name += " "
                elif state == "playing":
                    if event.key in (pygame.K_ESCAPE, pygame.K_p):
                        state = "paused"
                elif state == "paused":
                    if event.key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_RETURN, pygame.K_SPACE):
                        state = "playing"
                elif state == "menu":
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        reset_game(start_now=True)
                    elif event.key == pygame.K_ESCAPE:
                        if not prompt_unsaved_guard("quit"):
                            running = False
                elif state == "gameover":
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        reset_game(start_now=True)
                elif state in ("shop", "skins", "options", "credits", "slots"):
                    if event.key == pygame.K_ESCAPE:
                        if state == "slots":
                            if not prompt_unsaved_guard("back_to_menu"):
                                state = "menu"
                        else:
                            state = return_state_from_panel

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                gx, gy = screen_to_game_pos(event.pos[0], event.pos[1], scale, offset_x, offset_y)
                tap_pos = (int(gx), int(gy))

                if state == "delete_slot_prompt":
                    if delete_confirm_rect.collidepoint(tap_pos):
                        delete_active_slot()
                        state = "slots"
                    elif delete_cancel_rect.collidepoint(tap_pos):
                        state = "slots"

                elif state == "unsaved_prompt":
                    if unsaved_save_rect.collidepoint(tap_pos):
                        save_session_to_slot()
                        act = pending_unsaved_action
                        t_slot = pending_target_slot
                        pending_unsaved_action = None
                        pending_target_slot = None
                        execute_pending_action(act, t_slot)
                    elif unsaved_discard_rect.collidepoint(tap_pos):
                        act = pending_unsaved_action
                        t_slot = pending_target_slot
                        pending_unsaved_action = None
                        pending_target_slot = None
                        if act == "switch_slot" and t_slot is not None:
                            load_session_from_slot(t_slot)
                            state = "slots"
                        elif act == "back_to_menu":
                            load_session_from_slot(active_slot)
                            state = "menu"
                        elif act == "delete_slot":
                            delete_active_slot()
                            state = "slots"
                        elif act == "quit":
                            running = False
                        else:
                            state = state_before_unsaved
                    elif unsaved_cancel_rect.collidepoint(tap_pos):
                        pending_unsaved_action = None
                        pending_target_slot = None
                        state = state_before_unsaved

                elif state == "menu":
                    if start_btn_rect.collidepoint(tap_pos):
                        reset_game(start_now=True)
                    elif menu_shop_btn_rect.collidepoint(tap_pos):
                        return_state_from_panel = "menu"
                        state = "shop"
                    elif menu_skins_btn_rect.collidepoint(tap_pos):
                        return_state_from_panel = "menu"
                        state = "skins"
                    elif menu_slots_btn_rect.collidepoint(tap_pos):
                        state = "slots"
                    elif menu_save_btn_rect.collidepoint(tap_pos):
                        save_session_to_slot()
                    elif menu_options_btn_rect.collidepoint(tap_pos):
                        return_state_from_panel = "menu"
                        state = "options"
                    elif menu_credits_btn_rect.collidepoint(tap_pos):
                        return_state_from_panel = "menu"
                        state = "credits"

                elif state == "skins":
                    handled_skin = False
                    for idx, s_rect in enumerate(skin_rects):
                        if s_rect.collidepoint(tap_pos):
                            select_or_buy_skin(SKINS_CATALOG[idx])
                            handled_skin = True
                            break
                    if not handled_skin and skins_back_rect.collidepoint(tap_pos):
                        state = return_state_from_panel

                elif state == "slots":
                    clicked_slot_idx = None
                    for idx, s_rect in enumerate(slot_rects):
                        if s_rect.collidepoint(tap_pos):
                            clicked_slot_idx = idx
                            break

                    if clicked_slot_idx is not None:
                        if clicked_slot_idx == active_slot:
                            play_snd(sounds, "coin")
                        elif not prompt_unsaved_guard("switch_slot", target_slot=clicked_slot_idx):
                            load_session_from_slot(clicked_slot_idx)
                            play_snd(sounds, "coin")
                    elif slot_rename_btn_rect.collidepoint(tap_pos):
                        draft_name = player_name
                        state = "rename"
                    elif slot_save_btn_rect.collidepoint(tap_pos):
                        save_session_to_slot()
                    elif slot_delete_btn_rect.collidepoint(tap_pos):
                        state = "delete_slot_prompt"
                        play_snd(sounds, "alert")
                    elif slot_back_rect.collidepoint(tap_pos):
                        if not prompt_unsaved_guard("back_to_menu"):
                            state = "menu"

                elif state == "rename":
                    handled_key = False
                    for k_rect, ch in keypad_buttons:
                        if k_rect.collidepoint(tap_pos):
                            if len(draft_name) < 12:
                                draft_name += ch
                                play_snd(sounds, "coin")
                            handled_key = True
                            break
                    if not handled_key:
                        if keypad_del_rect.collidepoint(tap_pos):
                            draft_name = draft_name[:-1]
                        elif keypad_space_rect.collidepoint(tap_pos):
                            if len(draft_name) < 12 and draft_name and not draft_name.endswith(" "):
                                draft_name += " "
                        elif keypad_ok_rect.collidepoint(tap_pos):
                            confirm_draft_name()
                        elif rename_cancel_rect.collidepoint(tap_pos):
                            state = "slots"

                elif state == "shop":
                    if shop_cannon_rect.collidepoint(tap_pos):
                        buy_cannon_upgrade()
                    elif shop_life_rect.collidepoint(tap_pos):
                        buy_life_upgrade()
                    elif shop_firerate_rect.collidepoint(tap_pos):
                        buy_fire_rate_upgrade()
                    elif shop_magnet_rect.collidepoint(tap_pos):
                        buy_magnet_upgrade()
                    elif shop_back_rect.collidepoint(tap_pos):
                        state = return_state_from_panel

                elif state == "options":
                    if vol_down_rect.collidepoint(tap_pos):
                        set_volume(volume_pct - 25)
                    elif vol_mute_rect.collidepoint(tap_pos):
                        set_volume(0 if volume_pct > 0 else DEFAULT_VOLUME_PCT)
                    elif vol_up_rect.collidepoint(tap_pos):
                        set_volume(volume_pct + 25)
                    elif panel_back_rect.collidepoint(tap_pos):
                        state = return_state_from_panel

                elif state == "credits":
                    if panel_back_rect.collidepoint(tap_pos):
                        state = return_state_from_panel

                elif state == "playing":
                    if pause_btn_rect.collidepoint(tap_pos):
                        state = "paused"
                    else:
                        target_x = gx - player_w / 2

                elif state == "paused":
                    if resume_btn_rect.collidepoint(tap_pos):
                        state = "playing"
                    elif pause_save_btn_rect.collidepoint(tap_pos):
                        save_session_to_slot()
                    elif restart_pause_btn_rect.collidepoint(tap_pos):
                        reset_game(start_now=True)
                    elif pause_menu_save_btn_rect.collidepoint(tap_pos):
                        save_and_go_menu()

                elif state == "gameover":
                    if gameover_shop_rect.collidepoint(tap_pos):
                        return_state_from_panel = "gameover"
                        state = "shop"
                    elif gameover_save_rect.collidepoint(tap_pos):
                        save_session_to_slot()
                    elif gameover_play_rect.collidepoint(tap_pos):
                        reset_game(start_now=True)
                    elif gameover_menu_save_rect.collidepoint(tap_pos):
                        save_and_go_menu()

            elif event.type == pygame.MOUSEMOTION:
                if state == "playing" and event.buttons[0]:
                    gx, gy = screen_to_game_pos(event.pos[0], event.pos[1], scale, offset_x, offset_y)
                    if not pause_btn_rect.collidepoint((int(gx), int(gy))):
                        target_x = gx - player_w / 2

        if state == "playing":
            anim_timer += dt
            if anim_timer >= 0.42:
                anim_timer = 0.0
                anim_frame = 1 - anim_frame

            if triple_timer > 0.0:
                triple_timer = max(0.0, triple_timer - dt)
            if temp_shield_timer > 0.0:
                temp_shield_timer = max(0.0, temp_shield_timer - dt)

            keys = pygame.key.get_pressed()
            move_dir = 0.0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                move_dir -= 1.0
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                move_dir += 1.0

            if move_dir != 0.0:
                target_x = None
                player_x += move_dir * KEY_MOVE_SPEED * dt
            else:
                if pygame.mouse.get_pressed()[0]:
                    mx, my = pygame.mouse.get_pos()
                    gx, gy = screen_to_game_pos(mx, my, scale, offset_x, offset_y)
                    if not pause_btn_rect.collidepoint((int(gx), int(gy))):
                        target_x = gx - player_w / 2

                if target_x is not None:
                    diff = target_x - player_x
                    player_x += diff * min(1.0, dt * 18)

            player_x = max(10, min(BASE_W - player_w - 10, player_x))

            shoot_cooldown -= dt
            if shoot_cooldown <= 0.0:
                shoot_cooldown = get_current_shoot_interval()
                bullets.extend(
                    build_player_bullets(player_x, player_w, player_y, cannon_level, triple_timer > 0.0)
                )
                play_snd(sounds, "shoot")

            if boss_warning_timer > 0.0:
                boss_warning_timer -= dt
                if boss_warning_timer <= 0.0:
                    boss_warning_timer = 0.0
                    boss = create_boss_entity(wave, sprites["boss"])
                    trigger_shake(0.20, 4.0)

            elif boss is not None:
                if boss["flash_timer"] > 0.0:
                    boss["flash_timer"] = max(0.0, boss["flash_timer"] - dt)

                spd_mult = 1.65 if boss["pattern"] == "charge" else 1.0
                boss["x"] += boss["speed"] * spd_mult * boss["dir"] * dt
                if boss["x"] <= 14:
                    boss["x"] = 14
                    boss["dir"] = 1
                elif boss["x"] + boss["w"] >= BASE_W - 14:
                    boss["x"] = BASE_W - 14 - boss["w"]
                    boss["dir"] = -1

                boss["pattern_timer"] -= dt
                if boss["pattern_timer"] <= 0.0:
                    boss["pattern_timer"] = 3.6
                    next_choices = [p for p in BOSS_PATTERNS if p != boss["pattern"]]
                    boss["pattern"] = random.choice(next_choices)
                    boss["attack_timer"] = 0.45
                    boss["burst_left"] = 0

                if boss["pattern"] == "fan":
                    boss["attack_timer"] -= dt
                    if boss["attack_timer"] <= 0.0:
                        boss["attack_timer"] = 1.25
                        bx = boss["x"] + boss["w"] / 2 - 4
                        by = boss["y"] + boss["h"] + 2
                        for vx in (-125.0, 0.0, 125.0):
                            enemy_bullets.append({
                                "x": bx, "y": by, "w": 8, "h": 14, "vx": vx, "vy": 310.0,
                            })
                elif boss["pattern"] == "diag":
                    boss["attack_timer"] -= dt
                    if boss["attack_timer"] <= 0.0:
                        boss["attack_timer"] = 0.85
                        bx = boss["x"] + boss["w"] / 2 - 4
                        by = boss["y"] + boss["h"] + 2
                        for vx in (-190.0, -90.0, 90.0, 190.0):
                            enemy_bullets.append({
                                "x": bx, "y": by, "w": 7, "h": 13, "vx": vx, "vy": 290.0,
                            })
                elif boss["pattern"] == "charge":
                    boss["attack_timer"] -= dt
                    if boss["attack_timer"] <= 0.0:
                        boss["attack_timer"] = 0.65
                        by = boss["y"] + boss["h"] + 2
                        for ox in (boss["w"] * 0.25, boss["w"] * 0.75):
                            enemy_bullets.append({
                                "x": boss["x"] + ox - 3, "y": by, "w": 7, "h": 15, "vx": 0.0, "vy": 360.0,
                            })
                else:
                    if boss["burst_left"] > 0:
                        boss["burst_gap"] -= dt
                        if boss["burst_gap"] <= 0.0:
                            boss["burst_left"] -= 1
                            boss["burst_gap"] = 0.22
                            bx = boss["x"] + boss["w"] / 2 - 3
                            by = boss["y"] + boss["h"] + 2
                            enemy_bullets.append({
                                "x": bx, "y": by, "w": 7, "h": 15, "vx": 0.0, "vy": 395.0,
                            })
                    else:
                        boss["attack_timer"] -= dt
                        if boss["attack_timer"] <= 0.0:
                            boss["attack_timer"] = 1.4
                            boss["burst_left"] = 3
                            boss["burst_gap"] = 0.0
            else:
                for e in enemies:
                    if e["flash_timer"] > 0.0:
                        e["flash_timer"] = max(0.0, e["flash_timer"] - dt)

                zig_clock += dt * 4.0
                hit_edge = False
                step_x = enemy_speed * enemy_dir * dt
                for e in enemies:
                    e["base_x"] += step_x
                    zig_offset = math.sin(zig_clock + e["zig_phase"]) * e["zig_amp"]
                    nx = e["base_x"] + zig_offset
                    if nx <= 10 or nx + e["w"] >= BASE_W - 10:
                        hit_edge = True

                if hit_edge:
                    enemy_dir *= -1
                    for e in enemies:
                        e["base_x"] += enemy_speed * enemy_dir * dt * 1.4
                        e["y"] += 10
                        zig_offset = math.sin(zig_clock + e["zig_phase"]) * e["zig_amp"]
                        e["x"] = max(10.0, min(BASE_W - e["w"] - 10.0, e["base_x"] + zig_offset))
                else:
                    for e in enemies:
                        zig_offset = math.sin(zig_clock + e["zig_phase"]) * e["zig_amp"]
                        e["x"] = max(10.0, min(BASE_W - e["w"] - 10.0, e["base_x"] + zig_offset))

                for e in enemies:
                    if e["y"] + e["h"] >= player_y:
                        if temp_shield_timer > 0.0:
                            spawn_explosion(particles, e["x"] + e["w"] / 2, e["y"] + e["h"] / 2)
                            e["y"] = 95
                            temp_shield_timer = 0.0
                            play_snd(sounds, "hit")
                        else:
                            streak_kills = 0
                            score_mult = 1
                            play_snd(sounds, "hit")
                            trigger_shake(0.25, 7.0)
                            spawn_floating_text(popups, "-1 VIDA", player_x + player_w / 2, player_y - 18, color=(248, 113, 113))
                            sync_highscore()
                            state = "gameover"
                            break

                enemy_shoot_timer += dt
                enemy_shoot_interval = max(0.65, 1.45 - (wave - 1) * 0.08)
                if enemies and enemy_shoot_timer >= enemy_shoot_interval:
                    enemy_shoot_timer = 0.0
                    shooter = random.choice(enemies)
                    enemy_bullets.append({
                        "x": shooter["x"] + shooter["w"] / 2 - 3,
                        "y": shooter["y"] + shooter["h"] + 4,
                        "w": 6,
                        "h": 14,
                        "vx": 0.0,
                        "vy": 340.0,
                    })

            next_bullets = []
            for b in bullets:
                b["x"] += b["vx"] * dt
                b["y"] -= 620.0 * dt
                if b["y"] + b["h"] < 0 or b["x"] < 0 or b["x"] > BASE_W:
                    continue
                next_bullets.append(b)
            bullets = next_bullets

            player_rect = pygame.Rect(int(player_x), int(player_y), player_w, player_h)
            shield_aura_rect = pygame.Rect(
                int(player_x - 8), int(player_y - 12), player_w + 16, player_h + 18
            )
            next_enemy_bullets = []

            for eb in enemy_bullets:
                eb["x"] += eb["vx"] * dt
                eb["y"] += eb["vy"] * dt
                if eb["y"] >= BASE_H or eb["x"] < -15 or eb["x"] > BASE_W + 15:
                    continue
                eb_rect = pygame.Rect(int(eb["x"]), int(eb["y"]), eb["w"], eb["h"])

                if temp_shield_timer > 0.0 and shield_aura_rect.colliderect(eb_rect):
                    continue

                if player_rect.colliderect(eb_rect):
                    apply_damage_to_player()
                    if state == "gameover":
                        break
                else:
                    next_enemy_bullets.append(eb)

            enemy_bullets = next_enemy_bullets

            if beam_timer > 0.0 and state == "playing":
                beam_tick_timer -= dt
                if beam_tick_timer <= 0.0:
                    beam_tick_timer += BEAM_TICK_INTERVAL
                    beam_rect = get_beam_rect(player_x, player_w, player_y)

                    if boss is not None:
                        boss_rect = pygame.Rect(int(boss["x"]), int(boss["y"]), boss["w"], boss["h"])
                        if beam_rect.colliderect(boss_rect):
                            boss["hp"] -= 1
                            boss["flash_timer"] = 0.09
                            trigger_shake(0.10, 3.0)
                            award_points(15, beam_rect.centerx, boss["y"] + boss["h"], color=(34, 211, 238))
                            spawn_explosion(
                                particles,
                                beam_rect.centerx,
                                boss["y"] + boss["h"] / 2,
                                base_color=(34, 211, 238),
                                count=8,
                                max_spd=180.0,
                            )
                            if boss["hp"] <= 0:
                                handle_boss_defeated()
                    else:
                        surviving_after_beam = []
                        any_killed = False
                        for e in enemies:
                            e_rect = pygame.Rect(int(e["x"]), int(e["y"]), e["w"], e["h"])
                            if beam_rect.colliderect(e_rect):
                                died = handle_common_enemy_hit(e, 1, surviving_after_beam)
                                if died:
                                    any_killed = True
                            else:
                                surviving_after_beam.append(e)
                        if any_killed:
                            enemy_speed = min(240.0, enemy_speed + 2.0)
                        enemies = surviving_after_beam
                        if not enemies and boss_warning_timer <= 0.0 and state == "playing":
                            setup_wave(wave + 1)

                beam_timer = max(0.0, beam_timer - dt)

            if boss is not None and state == "playing":
                boss_rect = pygame.Rect(int(boss["x"]), int(boss["y"]), boss["w"], boss["h"])
                kept_bullets = []
                for b in bullets:
                    b_rect = pygame.Rect(int(b["x"]), int(b["y"]), b["w"], b["h"])
                    if boss_rect.colliderect(b_rect):
                        boss["hp"] -= 1
                        boss["flash_timer"] = 0.07
                        trigger_shake(0.08, 2.5)
                        award_points(15, b["x"] + b["w"] / 2, boss["y"] + boss["h"], color=(251, 146, 60))
                        spawn_explosion(
                            particles,
                            b["x"] + b["w"] / 2,
                            boss["y"] + boss["h"],
                            base_color=(251, 146, 60),
                            count=6,
                            max_spd=160.0,
                        )
                        if boss["hp"] <= 0:
                            handle_boss_defeated()
                            kept_bullets = []
                            break
                    else:
                        kept_bullets.append(b)
                bullets = kept_bullets
            elif state == "playing":
                surviving_enemies = []
                active_bullets = list(bullets)
                for e in enemies:
                    e_rect = pygame.Rect(int(e["x"]), int(e["y"]), e["w"], e["h"])
                    dmg_taken = 0
                    remaining_after_enemy = []
                    for b in active_bullets:
                        b_rect = pygame.Rect(int(b["x"]), int(b["y"]), b["w"], b["h"])
                        if e_rect.colliderect(b_rect):
                            dmg_taken += 1
                        else:
                            remaining_after_enemy.append(b)
                    active_bullets = remaining_after_enemy

                    if dmg_taken > 0:
                        died = handle_common_enemy_hit(e, dmg_taken, surviving_enemies)
                        if died:
                            enemy_speed = min(240.0, enemy_speed + 2.0)
                    else:
                        surviving_enemies.append(e)

                bullets = active_bullets
                enemies = surviving_enemies

                if not enemies and boss_warning_timer <= 0.0 and state == "playing":
                    setup_wave(wave + 1)

            magnet_strength = 0.25 * magnet_level
            magnet_radius = 120.0 + 55.0 * magnet_level
            p_cx = player_x + player_w / 2.0
            p_cy = player_y + player_h / 2.0

            next_drops = []
            for d in drops:
                d["y"] += 190.0 * dt
                if d["kind"] == "coin" and magnet_strength > 0.0:
                    d_cx = d["x"] + d["w"] / 2.0
                    d_cy = d["y"] + d["h"] / 2.0
                    dx = p_cx - d_cx
                    dy = p_cy - d_cy
                    dist = math.hypot(dx, dy)
                    if 0.0 < dist <= magnet_radius:
                        pull_speed = 460.0 * magnet_strength
                        d["x"] += (dx / dist) * pull_speed * dt
                        d["y"] += (dy / dist) * pull_speed * dt

                if d["y"] > BASE_H:
                    continue
                d_rect = pygame.Rect(int(d["x"]), int(d["y"]), d["w"], d["h"])
                if player_rect.colliderect(d_rect) or (
                    temp_shield_timer > 0.0 and shield_aura_rect.colliderect(d_rect)
                ):
                    if d["kind"] == "coin":
                        add_coin()
                        award_points(25, d["x"] + d["w"] / 2, d["y"], color=(250, 204, 21))
                        play_snd(sounds, "coin")
                    elif d["kind"] == "triple":
                        triple_timer = 7.0
                        award_points(15, d["x"] + d["w"] / 2, d["y"], color=(34, 211, 238))
                        play_snd(sounds, "powerup")
                    elif d["kind"] == "shield":
                        temp_shield_timer = 6.0
                        award_points(15, d["x"] + d["w"] / 2, d["y"], color=(192, 132, 252))
                        play_snd(sounds, "powerup")
                    elif d["kind"] == "beam":
                        trigger_single_use_beam()
                        award_points(15, d["x"] + d["w"] / 2, d["y"], color=(125, 211, 252))
                else:
                    next_drops.append(d)
            drops = next_drops

        if state in ("playing", "gameover"):
            next_particles = []
            for pt in particles:
                pt["life"] -= dt
                if pt["life"] > 0.0:
                    pt["vy"] += 260.0 * dt
                    pt["x"] += pt["vx"] * dt
                    pt["y"] += pt["vy"] * dt
                    next_particles.append(pt)
            particles = next_particles

            next_popups = []
            for pop in popups:
                pop["life"] -= dt
                if pop["life"] > 0.0:
                    pop["y"] += pop["vy"] * dt
                    next_popups.append(pop)
            popups = next_popups

        if save_banner_timer > 0.0:
            save_banner_timer = max(0.0, save_banner_timer - dt)

        if shake_timer > 0.0:
            shake_timer = max(0.0, shake_timer - dt)
            if shake_timer == 0.0:
                shake_magnitude = 0.0

        game_surface.fill((10, 14, 26))
        update_and_draw_starfield(game_surface, stars, dt, move=(state != "paused"))

        if state not in ("menu", "shop", "skins", "options", "credits", "slots", "rename", "unsaved_prompt", "delete_slot_prompt"):
            if beam_timer > 0.0:
                draw_light_beam(game_surface, player_x, player_w, player_y, beam_timer)

            game_surface.blit(get_active_player_sprite(), (int(player_x), int(player_y)))

            if temp_shield_timer > 0.0:
                pygame.draw.ellipse(
                    game_surface,
                    (192, 132, 252),
                    pygame.Rect(int(player_x - 8), int(player_y - 10), player_w + 16, player_h + 16),
                    3,
                )

            if boss is not None:
                game_surface.blit(sprites["boss"], (int(boss["x"]), int(boss["y"])))
                if boss["flash_timer"] > 0.0:
                    flash_rect = pygame.Rect(int(boss["x"]), int(boss["y"]), boss["w"], boss["h"])
                    pygame.draw.rect(game_surface, (255, 255, 255), flash_rect, 2, border_radius=4)
            elif boss_warning_timer <= 0.0:
                for e in enemies:
                    inv_surf = sprites[e["kind"]][anim_frame]
                    draw_x = int(e["x"] + (e["w"] - inv_surf.get_width()) / 2)
                    draw_y = int(e["y"] + (e["h"] - inv_surf.get_height()) / 2)
                    game_surface.blit(inv_surf, (draw_x, draw_y))
                    if e["flash_timer"] > 0.0:
                        pygame.draw.rect(
                            game_surface,
                            (255, 255, 255),
                            pygame.Rect(int(e["x"]), int(e["y"]), e["w"], e["h"]),
                            2,
                            border_radius=3,
                        )

            for d in drops:
                if d["kind"] == "coin":
                    pu_key = "powerup_coin"
                elif d["kind"] == "triple":
                    pu_key = "powerup_triple"
                elif d["kind"] == "shield":
                    pu_key = "powerup_shield"
                else:
                    pu_key = "powerup_beam"
                game_surface.blit(sprites[pu_key], (int(d["x"]), int(d["y"])))

            active_skin_info = get_skin_info(selected_skin)
            for b in bullets:
                draw_styled_bullet(game_surface, b, active_skin_info, triple_timer > 0.0)

            for eb in enemy_bullets:
                pygame.draw.rect(
                    game_surface,
                    (248, 113, 113),
                    pygame.Rect(int(eb["x"]), int(eb["y"]), eb["w"], eb["h"]),
                    border_radius=2,
                )

            for pt in particles:
                ratio = max(0.0, pt["life"] / pt["max_life"])
                cur_size = max(1, int(pt["size"] * ratio))
                pygame.draw.rect(
                    game_surface,
                    pt["color"],
                    pygame.Rect(int(pt["x"]), int(pt["y"]), cur_size, cur_size),
                    border_radius=1,
                )

            for pop in popups:
                draw_text(
                    game_surface,
                    pop["text"],
                    small_font,
                    pop["color"],
                    (int(pop["x"]), int(pop["y"])),
                )

            hud_surf = font.render(
                f"Pts:{score}  Mon:{bank_coins}  V:{lives}  Ol:{wave}", True, (241, 245, 249)
            )
            game_surface.blit(hud_surf, (14, 18))

            draw_button(
                game_surface,
                pause_btn_rect,
                "II",
                (30, 41, 59),
                (148, 163, 184),
                (248, 250, 252),
            )

            if boss is not None:
                draw_boss_hud(game_surface, boss, wave)

            hp_mult_disp = 2 ** (wave // 10)
            status_parts = [f"S{active_slot + 1}:{player_name}", f"x{score_mult}"]
            if hp_mult_disp > 1:
                status_parts.append(f"HP:x{hp_mult_disp}")
            if magnet_level > 0:
                status_parts.append(f"Imán:{25 * magnet_level}%")
            if beam_timer > 0.0:
                status_parts.append(f"Rayo:{beam_timer:.1f}s")
            if triple_timer > 0.0:
                status_parts.append(f"Triple:{triple_timer:.1f}s")
            if temp_shield_timer > 0.0:
                status_parts.append(f"Escudo:{temp_shield_timer:.1f}s")
            buff_y = 104 if boss is not None else 54
            buff_surf = small_font.render("  |  ".join(status_parts), True, (226, 232, 240))
            game_surface.blit(buff_surf, (16, buff_y))

            if boss_warning_timer > 0.0:
                blink = int(boss_warning_timer * 10) % 2 == 0
                warn_bg = (127, 29, 29) if blink else (69, 10, 10)
                warn_rect = pygame.Rect(40, BASE_H // 2 - 48, BASE_W - 80, 92)
                pygame.draw.rect(game_surface, warn_bg, warn_rect, border_radius=12)
                pygame.draw.rect(game_surface, (248, 113, 113), warn_rect, 3, border_radius=12)
                draw_text(game_surface, "¡AVISO DE JEFE!", big_font, (254, 202, 202), (BASE_W // 2, BASE_H // 2 - 14))
                draw_text(
                    game_surface,
                    f"Oleada {wave} · Vida: {3 * max(1, wave // 5)}",
                    small_font,
                    (250, 204, 21),
                    (BASE_W // 2, BASE_H // 2 + 22),
                )

        if state == "menu":
            game_surface.blit(sprites["squid"][0], (BASE_W // 2 - 115, 86))
            game_surface.blit(sprites["crab"][0], (BASE_W // 2 - 42, 86))
            game_surface.blit(sprites["zigzag"][0], (BASE_W // 2 + 32, 86))
            game_surface.blit(sprites["squid"][1], (BASE_W // 2 + 98, 86))
            game_surface.blit(get_active_player_sprite(), (BASE_W // 2 - player_w // 2, BASE_H - 92))

            draw_text(game_surface, "SPACE INVADERS", title_font, (56, 189, 248), (BASE_W // 2, 152))
            unsaved_tag = " *" if has_unsaved_changes() else ""
            active_skin_name = get_skin_info(selected_skin)["name"]
            draw_text(
                game_surface,
                f"Slot {active_slot + 1}: {player_name}{unsaved_tag} · Récord: {high_score}",
                small_font,
                (250, 204, 21),
                (BASE_W // 2, 192),
            )
            draw_text(
                game_surface,
                f"Monedas: {bank_coins}  ·  Skin: {active_skin_name}  ·  Vidas: {3 + life_level}",
                small_font,
                (203, 213, 225),
                (BASE_W // 2, 222),
            )
            draw_text(
                game_surface,
                f"Cañ: {cannon_level + 1}  ·  Cad: +{25 * fire_rate_level}%  ·  Imán: {25 * magnet_level}%",
                small_font,
                (148, 163, 184),
                (BASE_W // 2, 250),
            )
            draw_text(
                game_surface,
                "PC: Flechas/A-D mover · P/Esc pausa · Enter jugar",
                small_font,
                (148, 163, 184),
                (BASE_W // 2, 278),
            )

            draw_button(game_surface, start_btn_rect, "INICIAR PARTIDA", (22, 163, 74), (134, 239, 172), text_font=font)
            draw_button(game_surface, menu_shop_btn_rect, "TIENDA", (161, 98, 7), (253, 224, 71), text_font=small_font)
            draw_button(game_surface, menu_skins_btn_rect, "SKINS", (15, 118, 110), (94, 234, 212), text_font=small_font)
            draw_button(game_surface, menu_slots_btn_rect, "SLOTS DE GUARDADO", (88, 28, 135), (216, 180, 254), text_font=small_font)
            draw_button(game_surface, menu_save_btn_rect, "GUARDAR", (14, 116, 144), (103, 232, 249), text_font=small_font)
            draw_button(game_surface, menu_options_btn_rect, "OPCIONES", (30, 64, 175), (147, 197, 253), text_font=small_font)
            draw_button(game_surface, menu_credits_btn_rect, "CRÉDITOS", (51, 65, 85), (148, 163, 184), text_font=small_font)

        elif state == "skins":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((8, 12, 24, 235))
            game_surface.blit(overlay, (0, 0))

            draw_text(game_surface, "SKINS DE NAVE", big_font, (94, 234, 212), (BASE_W // 2, 74))
            draw_text(
                game_surface,
                f"Monedas disponibles: {bank_coins}",
                font,
                (254, 249, 195),
                (BASE_W // 2, 114),
            )
            draw_text(
                game_surface,
                "Cada skin incluye su propio disparo · Recuerda GUARDAR",
                small_font,
                (251, 146, 60),
                (BASE_W // 2, 146),
            )

            for idx, skin_info in enumerate(SKINS_CATALOG):
                s_rect = skin_rects[idx]
                sid = skin_info["id"]
                is_unlocked = sid in unlocked_skins
                is_equipped = sid == selected_skin
                can_afford = bank_coins >= skin_info["cost"]

                bg_col = (19, 78, 74) if is_equipped else (30, 41, 59)
                border_col = (250, 204, 21) if is_equipped else (skin_info["border"] if (is_unlocked or can_afford) else (71, 85, 105))

                pygame.draw.rect(game_surface, bg_col, s_rect, border_radius=10)
                pygame.draw.rect(game_surface, border_col, s_rect, 2, border_radius=10)

                preview_surf = sprites["player_skins"][sid]
                prev_x = s_rect.x + 14 + (player_w - preview_surf.get_width()) // 2
                prev_y = s_rect.centery - preview_surf.get_height() // 2
                game_surface.blit(preview_surf, (prev_x, prev_y))

                demo_bullet = {"x": s_rect.right - 34, "y": s_rect.centery - 7, "w": 6, "h": 14}
                draw_styled_bullet(game_surface, demo_bullet, skin_info, False)

                title_x = s_rect.x + 86
                name_render = small_font.render(skin_info["name"], True, (248, 250, 252))
                game_surface.blit(name_render, name_render.get_rect(midleft=(title_x, s_rect.centery - 11)))

                if is_equipped:
                    status_txt = "EQUIPADA"
                    status_col = (250, 204, 21)
                elif is_unlocked:
                    status_txt = "DESBLOQUEADA · EQUIPAR"
                    status_col = (110, 231, 183)
                else:
                    status_txt = f"BLOQUEADA · {skin_info['cost']} MONEDAS"
                    status_col = (254, 202, 202) if can_afford else (148, 163, 184)

                sub_render = small_font.render(status_txt, True, status_col)
                game_surface.blit(sub_render, sub_render.get_rect(midleft=(title_x, s_rect.centery + 12)))

            draw_button(
                game_surface,
                skins_back_rect,
                "VOLVER",
                (37, 99, 235),
                (147, 197, 253),
            )

        elif state == "slots":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((8, 12, 24, 235))
            game_surface.blit(overlay, (0, 0))

            draw_text(game_surface, "SLOTS DE GUARDADO", big_font, (216, 180, 254), (BASE_W // 2, 74))
            draw_text(
                game_surface,
                f"Guardado local en: {SAVE_FILE}",
                small_font,
                (148, 163, 184),
                (BASE_W // 2, 112),
            )
            pending_txt = " (CAMBIOS SIN GUARDAR)" if has_unsaved_changes() else ""
            draw_text(
                game_surface,
                f"Activo: Slot {active_slot + 1} ({player_name}){pending_txt}",
                small_font,
                (251, 146, 60) if has_unsaved_changes() else (250, 204, 21),
                (BASE_W // 2, 140),
            )

            for idx, s_rect in enumerate(slot_rects):
                s_data = sanitize_slot_dict(slots[idx], idx + 1)
                is_act = idx == active_slot
                pygame.draw.rect(
                    game_surface,
                    (46, 16, 101) if is_act else (30, 41, 59),
                    s_rect,
                    border_radius=10,
                )
                pygame.draw.rect(
                    game_surface,
                    (250, 204, 21) if is_act else (100, 116, 139),
                    s_rect,
                    2,
                    border_radius=10,
                )
                skin_label = get_skin_info(s_data["selected_skin"])["name"]
                draw_text(
                    game_surface,
                    f"SLOT {idx + 1}: {s_data['name']} [{skin_label}]" + ("  [ACTIVO]" if is_act else ""),
                    small_font,
                    (254, 249, 195) if is_act else (241, 245, 249),
                    (s_rect.centerx, s_rect.centery - 20),
                )
                draw_text(
                    game_surface,
                    f"Récord: {s_data['high_score']}  ·  Mon: {s_data['bank_coins']}  ·  Ol.Máx: {s_data['max_wave']}",
                    small_font,
                    (203, 213, 225),
                    (s_rect.centerx, s_rect.centery + 3),
                )
                draw_text(
                    game_surface,
                    f"Partidas: {s_data['games_played']}  ·  Bajas: {s_data['enemies_killed']}  ·  Jefes: {s_data['bosses_defeated']}",
                    small_font,
                    (148, 163, 184),
                    (s_rect.centerx, s_rect.centery + 24),
                )

            draw_button(
                game_surface,
                slot_rename_btn_rect,
                "NOMBRE",
                (30, 64, 175),
                (147, 197, 253),
                text_font=small_font,
            )
            draw_button(
                game_surface,
                slot_save_btn_rect,
                "GUARDAR",
                (14, 116, 144),
                (103, 232, 249),
                text_font=small_font,
            )
            draw_button(
                game_surface,
                slot_delete_btn_rect,
                "BORRAR",
                (127, 29, 29),
                (248, 113, 113),
                text_font=small_font,
            )
            draw_button(
                game_surface,
                slot_back_rect,
                "VOLVER",
                (37, 99, 235),
                (147, 197, 253),
            )

        elif state == "delete_slot_prompt":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((5, 8, 18, 240))
            game_surface.blit(overlay, (0, 0))

            modal_rect = pygame.Rect(28, 235, BASE_W - 56, 265)
            pygame.draw.rect(game_surface, (15, 23, 42), modal_rect, border_radius=14)
            pygame.draw.rect(game_surface, (248, 113, 113), modal_rect, 3, border_radius=14)

            draw_text(game_surface, "¿BORRAR SLOT?", big_font, (248, 113, 113), (BASE_W // 2, 276))
            draw_text(
                game_surface,
                f"Se reiniciará el Slot {active_slot + 1} ({player_name}).",
                small_font,
                (241, 245, 249),
                (BASE_W // 2, 314),
            )
            draw_text(
                game_surface,
                "Esta acción eliminará su guardado actual.",
                small_font,
                (254, 202, 202),
                (BASE_W // 2, 338),
            )

            draw_button(
                game_surface,
                delete_confirm_rect,
                "SÍ, BORRAR SLOT",
                (127, 29, 29),
                (248, 113, 113),
                text_font=small_font,
            )
            draw_button(
                game_surface,
                delete_cancel_rect,
                "CANCELAR",
                (51, 65, 85),
                (148, 163, 184),
                text_font=small_font,
            )

        elif state == "unsaved_prompt":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((5, 8, 18, 240))
            game_surface.blit(overlay, (0, 0))

            modal_rect = pygame.Rect(28, 215, BASE_W - 56, 305)
            pygame.draw.rect(game_surface, (15, 23, 42), modal_rect, border_radius=14)
            pygame.draw.rect(game_surface, (251, 146, 60), modal_rect, 3, border_radius=14)

            draw_text(game_surface, "¡SIN GUARDAR!", big_font, (251, 146, 60), (BASE_W // 2, 258))
            draw_text(
                game_surface,
                "Tienes cambios sin guardar en",
                small_font,
                (241, 245, 249),
                (BASE_W // 2, 296),
            )
            draw_text(
                game_surface,
                f"Slot {active_slot + 1} ({player_name}). Si sales se perderán.",
                small_font,
                (254, 202, 202),
                (BASE_W // 2, 320),
            )

            draw_button(
                game_surface,
                unsaved_save_rect,
                "GUARDAR Y CONTINUAR",
                (22, 163, 74),
                (134, 239, 172),
                text_font=small_font,
            )
            draw_button(
                game_surface,
                unsaved_discard_rect,
                "SALIR SIN GUARDAR",
                (127, 29, 29),
                (248, 113, 113),
                text_font=small_font,
            )
            draw_button(
                game_surface,
                unsaved_cancel_rect,
                "CANCELAR",
                (51, 65, 85),
                (148, 163, 184),
                text_font=small_font,
            )

        elif state == "rename":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((8, 12, 24, 240))
            game_surface.blit(overlay, (0, 0))

            draw_text(game_surface, f"NOMBRE · SLOT {active_slot + 1}", big_font, (56, 189, 248), (BASE_W // 2, 95))
            draw_text(
                game_surface,
                "Usa el teclado o toca las teclas (máx. 12)",
                small_font,
                (148, 163, 184),
                (BASE_W // 2, 138),
            )

            box_rect = pygame.Rect(44, 175, BASE_W - 88, 62)
            pygame.draw.rect(game_surface, (15, 23, 42), box_rect, border_radius=10)
            pygame.draw.rect(game_surface, (250, 204, 21), box_rect, 2, border_radius=10)
            display_name = draft_name if draft_name else "_"
            draw_text(game_surface, display_name, big_font, (254, 249, 195), box_rect.center)

            draw_text(
                game_surface,
                "Se guardará al presionar GUARDAR en Slots/Menú",
                small_font,
                (251, 146, 60),
                (BASE_W // 2, 272),
            )

            for k_rect, ch in keypad_buttons:
                draw_button(game_surface, k_rect, ch, (30, 41, 59), (100, 116, 139), text_font=small_font)

            draw_button(game_surface, keypad_del_rect, "BORRAR", (127, 29, 29), (248, 113, 113), text_font=small_font)
            draw_button(game_surface, keypad_space_rect, "ESPACIO", (51, 65, 85), (148, 163, 184), text_font=small_font)
            draw_button(game_surface, keypad_ok_rect, "LISTO", (22, 163, 74), (134, 239, 172), text_font=small_font)
            draw_button(game_surface, rename_cancel_rect, "CANCELAR", (37, 99, 235), (147, 197, 253), text_font=small_font)

        elif state == "shop":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((8, 12, 24, 230))
            game_surface.blit(overlay, (0, 0))

            draw_text(game_surface, "TIENDA ARCADE", big_font, (250, 204, 21), (BASE_W // 2, 88))
            draw_text(
                game_surface,
                f"Monedas disponibles: {bank_coins}",
                font,
                (254, 249, 195),
                (BASE_W // 2, 130),
            )
            draw_text(
                game_surface,
                "¡Recuerda GUARDAR para conservar compras!",
                small_font,
                (251, 146, 60),
                (BASE_W // 2, 164),
            )

            cannon_cost = get_cannon_upgrade_cost()
            cannon_title = (
                f"Cañones: Máx ({MAX_CANNON_LEVEL}/{MAX_CANNON_LEVEL}) · {cannon_level + 1} cañones"
                if cannon_cost is None
                else f"Cañones Nv.{cannon_level}->{cannon_level + 1} ({cannon_cost} mon) · {cannon_level + 1} cañ."
            )
            cannon_can_buy = cannon_cost is not None and bank_coins >= cannon_cost
            pygame.draw.rect(game_surface, (30, 41, 59), shop_cannon_rect, border_radius=10)
            pygame.draw.rect(
                game_surface,
                (56, 189, 248) if cannon_can_buy else (71, 85, 105),
                shop_cannon_rect,
                2,
                border_radius=10,
            )
            draw_text(
                game_surface,
                cannon_title,
                small_font,
                (241, 245, 249) if cannon_can_buy or cannon_cost is None else (148, 163, 184),
                shop_cannon_rect.center,
            )

            life_cost = get_life_upgrade_cost()
            life_title = (
                f"Vidas: Máx ({MAX_LIFE_LEVEL}/{MAX_LIFE_LEVEL}) · Inicio {3 + life_level} vidas"
                if life_cost is None
                else f"Vidas Nv.{life_level}->{life_level + 1} ({life_cost} mon) · Inicio {3 + life_level}->{4 + life_level}"
            )
            life_can_buy = life_cost is not None and bank_coins >= life_cost
            pygame.draw.rect(game_surface, (30, 41, 59), shop_life_rect, border_radius=10)
            pygame.draw.rect(
                game_surface,
                (74, 222, 128) if life_can_buy else (71, 85, 105),
                shop_life_rect,
                2,
                border_radius=10,
            )
            draw_text(
                game_surface,
                life_title,
                small_font,
                (241, 245, 249) if life_can_buy or life_cost is None else (148, 163, 184),
                shop_life_rect.center,
            )

            fr_cost = get_fire_rate_upgrade_cost()
            fr_title = (
                f"Cadencia: Máx ({MAX_FIRE_RATE_LEVEL}/{MAX_FIRE_RATE_LEVEL}) · +{25 * fire_rate_level}%"
                if fr_cost is None
                else f"Cadencia Nv.{fire_rate_level}->{fire_rate_level + 1} ({fr_cost} mon) · +{25 * (fire_rate_level + 1)}%"
            )
            fr_can_buy = fr_cost is not None and bank_coins >= fr_cost
            pygame.draw.rect(game_surface, (30, 41, 59), shop_firerate_rect, border_radius=10)
            pygame.draw.rect(
                game_surface,
                (251, 146, 60) if fr_can_buy else (71, 85, 105),
                shop_firerate_rect,
                2,
                border_radius=10,
            )
            draw_text(
                game_surface,
                fr_title,
                small_font,
                (241, 245, 249) if fr_can_buy or fr_cost is None else (148, 163, 184),
                shop_firerate_rect.center,
            )

            mag_cost = get_magnet_upgrade_cost()
            mag_title = (
                f"Imán Monedas: Máx ({MAX_MAGNET_LEVEL}/{MAX_MAGNET_LEVEL}) · {25 * magnet_level}%"
                if mag_cost is None
                else f"Imán Nv.{magnet_level}->{magnet_level + 1} ({mag_cost} mon) · {25 * (magnet_level + 1)}%"
            )
            mag_can_buy = mag_cost is not None and bank_coins >= mag_cost
            pygame.draw.rect(game_surface, (30, 41, 59), shop_magnet_rect, border_radius=10)
            pygame.draw.rect(
                game_surface,
                (250, 204, 21) if mag_can_buy else (71, 85, 105),
                shop_magnet_rect,
                2,
                border_radius=10,
            )
            draw_text(
                game_surface,
                mag_title,
                small_font,
                (241, 245, 249) if mag_can_buy or mag_cost is None else (148, 163, 184),
                shop_magnet_rect.center,
            )

            draw_button(
                game_surface,
                shop_back_rect,
                "VOLVER",
                (37, 99, 235),
                (147, 197, 253),
                (255, 255, 255),
            )

        elif state == "options":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((8, 12, 24, 230))
            game_surface.blit(overlay, (0, 0))

            draw_text(game_surface, "OPCIONES", big_font, (56, 189, 248), (BASE_W // 2, 135))
            draw_text(game_surface, "VOLUMEN DE AUDIO", font, (241, 245, 249), (BASE_W // 2, 205))
            draw_text(
                game_surface,
                f"{volume_pct}%" if sound_enabled else "Audio no disponible",
                big_font,
                (250, 204, 21),
                (BASE_W // 2, 250),
            )

            draw_button(game_surface, vol_down_rect, "-25%", (30, 41, 59), (148, 163, 184))
            draw_button(
                game_surface,
                vol_mute_rect,
                "SILENCIO" if volume_pct > 0 else "ACTIVAR",
                (127, 29, 29) if volume_pct > 0 else (22, 163, 74),
                (248, 113, 113) if volume_pct > 0 else (134, 239, 172),
                (255, 255, 255),
                text_font=small_font,
            )
            draw_button(game_surface, vol_up_rect, "+25%", (30, 41, 59), (148, 163, 184))

            draw_button(
                game_surface,
                panel_back_rect,
                "VOLVER",
                (37, 99, 235),
                (147, 197, 253),
            )

        elif state == "credits":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((8, 12, 24, 230))
            game_surface.blit(overlay, (0, 0))

            draw_text(game_surface, "CRÉDITOS", big_font, (250, 204, 21), (BASE_W // 2, 150))
            draw_text(game_surface, "GameDev: Dakotaz", title_font, (56, 189, 248), (BASE_W // 2, 245))
            draw_text(
                game_surface,
                "Space Invaders · PC & Móvil",
                font,
                (226, 232, 240),
                (BASE_W // 2, 305),
            )
            draw_text(
                game_surface,
                "Audio sintético retro · Arte pixel-art",
                small_font,
                (148, 163, 184),
                (BASE_W // 2, 350),
            )

            draw_button(
                game_surface,
                panel_back_rect,
                "VOLVER",
                (37, 99, 235),
                (147, 197, 253),
            )

        elif state == "paused":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 175))
            game_surface.blit(overlay, (0, 0))
            draw_text(game_surface, "PAUSA", big_font, (250, 204, 21), (BASE_W // 2, BASE_H // 2 - 135))
            draw_button(game_surface, resume_btn_rect, "CONTINUAR", (37, 99, 235), (147, 197, 253), text_font=small_font)
            draw_button(game_surface, pause_save_btn_rect, "GUARDAR SLOT", (14, 116, 144), (103, 232, 249), text_font=small_font)
            draw_button(game_surface, restart_pause_btn_rect, "REINICIAR", (51, 65, 85), (148, 163, 184), text_font=small_font)
            draw_button(game_surface, pause_menu_save_btn_rect, "MENÚ (GUARDAR)", (88, 28, 135), (216, 180, 254), text_font=small_font)

        elif state == "gameover":
            overlay = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 185))
            game_surface.blit(overlay, (0, 0))
            draw_text(game_surface, "GAME OVER", big_font, (248, 113, 113), (BASE_W // 2, BASE_H // 2 - 125))
            draw_text(
                game_surface,
                f"Puntos: {score}  |  Monedas partida: {run_coins}",
                small_font,
                (250, 204, 21),
                (BASE_W // 2, BASE_H // 2 - 78),
            )
            record_txt = f"¡NUEVO RÉCORD!: {high_score}" if new_record else f"Récord: {high_score}  ·  Banco: {bank_coins}"
            record_col = (74, 222, 128) if new_record else (226, 232, 240)
            draw_text(game_surface, record_txt, small_font, record_col, (BASE_W // 2, BASE_H // 2 - 42))
            draw_text(
                game_surface,
                "Guarda ahora para conservar puntos, monedas y mejoras",
                small_font,
                (251, 146, 60),
                (BASE_W // 2, BASE_H // 2 - 12),
            )

            draw_button(
                game_surface,
                gameover_play_rect,
                "JUGAR DE NUEVO",
                (22, 163, 74),
                (134, 239, 172),
                (255, 255, 255),
                text_font=small_font,
            )
            draw_button(
                game_surface,
                gameover_shop_rect,
                f"TIENDA ({bank_coins} mon)",
                (161, 98, 7),
                (253, 224, 71),
                (255, 255, 255),
                text_font=small_font,
            )
            draw_button(
                game_surface,
                gameover_save_rect,
                f"GUARDAR EN SLOT {active_slot + 1}",
                (14, 116, 144),
                (103, 232, 249),
                (255, 255, 255),
                text_font=small_font,
            )
            draw_button(
                game_surface,
                gameover_menu_save_rect,
                "MENÚ (GUARDAR)",
                (88, 28, 135),
                (216, 180, 254),
                (255, 255, 255),
                text_font=small_font,
            )

        if save_banner_timer > 0.0:
            banner_rect = pygame.Rect(BASE_W // 2 - 170, BASE_H - 54, 340, 34)
            pygame.draw.rect(game_surface, (15, 23, 42), banner_rect, border_radius=8)
            pygame.draw.rect(game_surface, (74, 222, 128), banner_rect, 2, border_radius=8)
            draw_text(game_surface, save_banner_text, small_font, (134, 239, 172), banner_rect.center)

        screen.fill((5, 8, 16))
        shake_x = 0
        shake_y = 0
        if shake_timer > 0.0 and shake_magnitude > 0.0:
            shake_x = int(random.uniform(-shake_magnitude, shake_magnitude) * scale)
            shake_y = int(random.uniform(-shake_magnitude, shake_magnitude) * scale)

        scaled_surf = pygame.transform.smoothscale(game_surface, (scaled_w, scaled_h))
        screen.blit(scaled_surf, (offset_x + shake_x, offset_y + shake_y))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
