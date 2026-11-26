"""TikTok formatında (1080x1920) tanıtım videosu üretir."""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30

FONT_CANDIDATES = [
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
_font_cache = {}


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def font(size, path=None):
    key = (size, path)
    if key not in _font_cache:
        for p in ([path] if path else []) + FONT_CANDIDATES:
            if p and os.path.exists(p):
                _font_cache[key] = ImageFont.truetype(p, size)
                break
        else:
            _font_cache[key] = ImageFont.load_default(size)
    return _font_cache[key]


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------- yardımcılar ----------

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_out_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def gradient(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(top) * (1 - t) + np.array(bottom) * t).astype(np.uint8)
    arr = np.broadcast_to(arr, (H, W, 3))
    return Image.fromarray(np.ascontiguousarray(arr), "RGB").convert("RGBA")


def wrap(text, fnt, max_w):
    lines, cur = [], ""
    for word in text.split():
        test = (cur + " " + word).strip()
        if fnt.getlength(test) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_img(text, size, fill=(255, 255, 255), max_w=960, font_path=None, stroke=True):
    fnt = font(size, font_path)
    while True:
        lines = wrap(text, fnt, max_w)
        if all(fnt.getlength(l) <= max_w for l in lines) or size < 30:
            break
        size -= 6
        fnt = font(size, font_path)
    sw = max(2, size // 11) if stroke else 0
    lh = int(size * 1.15)
    w = int(max(fnt.getlength(l) for l in lines)) + sw * 2 + 8
    h = lh * len(lines) + sw * 2 + 8
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        lw = fnt.getlength(line)
        d.text(((w - lw) / 2, sw + 4 + i * lh), line, font=fnt, fill=fill,
               stroke_width=sw, stroke_fill=(0, 0, 0))
    return img


def pill(text, size, bg, fg, font_path=None):
    fnt = font(size, font_path)
    tw = fnt.getlength(text)
    pad_x, pad_y = int(size * 0.8), int(size * 0.45)
    w, h = int(tw + pad_x * 2), int(size * 1.2 + pad_y * 2)
    img = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((6, 12, w + 6, h + 12), radius=h // 2, fill=(0, 0, 0, 110))  # gölge
    d.rounded_rectangle((6, 4, w + 6, h + 4), radius=h // 2, fill=bg)
    d.text((6 + pad_x, 4 + pad_y), text, font=fnt, fill=fg)
    return img


def fit(img, box_w, box_h):
    bbox = img.getbbox()  # şeffaf kenarları kırp
    if bbox:
        img = img.crop(bbox)
    s = min(box_w / img.width, box_h / img.height)
    img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
    if s > 1.2:  # büyütülen düşük çözünürlüklü görseli biraz keskinleştir
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2))
    return img


def price_text(price):
    if price is None:
        return "Satışta değil"
    if price == 0:
        return "ÜCRETSİZ"
    return f"R$ {price}"


def card(item, w, h, accent, font_path=None):
    """item: {name, price, image(PIL), highlight(bool)}"""
    img = Image.new("RGBA", (w, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 10, w, h + 10), radius=28, fill=(0, 0, 0, 90))
    border = accent if item.get("highlight") else (255, 255, 255, 255)
    d.rounded_rectangle((0, 0, w, h), radius=28, fill=(255, 255, 255, 240),
                        outline=border, width=8 if item.get("highlight") else 0)
    thumb = fit(item["image"], h - 30, h - 30)
    img.alpha_composite(thumb, (15 + (h - 30 - thumb.width) // 2, 15 + (h - 30 - thumb.height) // 2))
    tx, tw = h, w - h - 18
    name_f = font(32, font_path)
    all_lines = wrap(item["name"], name_f, tw)
    lines = all_lines[:2]
    if len(all_lines) > 2:
        rest = " ".join([lines[1]] + all_lines[2:])
        while rest and name_f.getlength(rest + "…") > tw:
            rest = rest[:-1]
        lines[1] = rest.rstrip() + "…"
    y = 22
    for line in lines:
        d.text((tx, y), line, font=name_f, fill=(20, 20, 30))
        y += 40
    d.text((tx, h - 62), price_text(item.get("price")), font=font(40, font_path), fill=(0, 150, 80))
    if item.get("highlight"):
        tag = pill("YENİ", 26, accent, (20, 20, 30), font_path)
        img.alpha_composite(tag, (w - tag.width + 4, -2))
    return img


def glow(color, radius):
    size = radius * 3
    g = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((radius, radius, size - radius, size - radius), fill=color + (150,))
    return g.filter(ImageFilter.GaussianBlur(radius // 2))


def paste(base, img, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    if alpha < 0.999:
        a = img.getchannel("A").point(lambda v: int(v * alpha))
        img = img.copy()
        img.putalpha(a)
    base.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


# ---------- ana fonksiyon ----------

def render_video(out_path, hero, hook, cta, cards=None, subtitle=None, theme=None,
                 seconds=12, music=None, font_path=None):
    """
    hero     : büyük gösterilecek görsel (avatar veya item, PIL RGBA)
    hook     : üstteki dikkat çekici yazı
    cta      : son saniyelerde çıkan çağrı ("Link profilde!")
    cards    : altta tek tek gelen item kartları (en fazla 4)
    subtitle : hero'nun altındaki yazı (ör. item adı + fiyat / toplam fiyat)
    """
    theme = theme or {}
    top, bottom = rgb(theme.get("top", "#1b0f3b")), rgb(theme.get("bottom", "#ff3d7f"))
    accent = rgb(theme.get("accent", "#ffd400"))
    cards = (cards or [])[:4]

    bg = gradient(top, bottom)
    has_cards = bool(cards)
    hero_box = 760 if has_cards else 940
    hero_cy = 760 if has_cards else 860
    hero_img = fit(hero, hero_box, hero_box)
    glow_img = glow(accent, int(hero_box * 0.42))
    hook_img = text_img(hook.upper(), 92, font_path=font_path)
    cta_img = pill(cta, 64, accent, (20, 20, 30), font_path)
    sub_img = text_img(subtitle, 60, fill=accent, font_path=font_path) if subtitle else None
    sub_cy = 1175 if has_cards else 1430

    cw, ch, gap = 470, 170, 20
    card_imgs = [card(c, cw, ch, accent, font_path) for c in cards]
    card_y0 = 1235 if subtitle else 1200
    card_pos = [(540 + (-1 if i % 2 == 0 else 1) * (cw + gap) / 2,
                 card_y0 + ch / 2 + (i // 2) * (ch + gap + 10)) for i in range(len(cards))]

    n = int(seconds * FPS)
    cta_start = seconds - 2.5
    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if music:
        cmd += ["-i", music, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k",
                "-af", f"afade=t=in:d=0.5,afade=t=out:st={seconds - 1.2}:d=1.2"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-t", str(seconds), out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        for f in range(n):
            t = f / FPS
            frame = bg.copy()
            # arka plan parıltısı
            paste(frame, glow_img, 540, hero_cy, scale=1 + 0.05 * math.sin(t * 3), alpha=ease_out_cubic(t / 0.6))
            # hero: aşağıdan kayarak girer, yavaşça yakınlaşır ve hafifçe süzülür
            e = ease_out_cubic(t / 0.6)
            paste(frame, hero_img, 540, hero_cy + (1 - e) * 300 + math.sin(t * 2.2) * 10,
                  scale=1 + 0.06 * (t / seconds), alpha=e)
            # üst yazı -> son saniyelerde CTA'ya dönüşür
            if t < cta_start:
                paste(frame, hook_img, 540, 270, scale=0.3 + 0.7 * ease_out_back(t / 0.45))
            else:
                k = t - cta_start
                paste(frame, hook_img, 540, 270, alpha=1 - clamp(k / 0.25))
                s = ease_out_back(k / 0.4) * (1 + 0.05 * math.sin(k * 8))
                paste(frame, cta_img, 540, 270, scale=s)
            if sub_img:
                ks = (t - 0.8) / 0.4
                if ks > 0:
                    paste(frame, sub_img, 540, sub_cy, scale=0.5 + 0.5 * ease_out_back(ks))
            for i, (ci, (cx, cy)) in enumerate(zip(card_imgs, card_pos)):
                k = (t - 1.2 - i * 0.5) / 0.5
                if k > 0:
                    paste(frame, ci, cx + (1 - ease_out_back(k)) * 700, cy)
            proc.stdin.write(frame.convert("RGB").tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg hatası: " + proc.stderr.read().decode(errors="ignore"))
    return out_path
