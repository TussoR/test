"""Roblox TikTok video botu.

Komutlar:
  python -m videobot uret          config.yaml'daki 'videolar' listesindeki videoları üretir
  python -m videobot oto           mağazandaki itemlerden henüz videosu olmayanlara video üretir
  python -m videobot demo          internet olmadan örnek video üretir (test için)
  python -m videobot tiktok-giris  TikTok hesabını bağlar (bir kere)
  python -m videobot yukle         üretilip henüz yüklenmemiş videoları TikTok'a gönderir
  python -m videobot dongu         sürekli çalışır: oto + yukle, her X saatte bir
"""
import argparse
import datetime as dt
import json
import os
import random
import re
import sys
import time
import traceback

import yaml
from PIL import Image, ImageDraw

from . import render

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUSIC_EXT = (".mp3", ".m4a", ".wav", ".aac", ".ogg")


# ---------- ayarlar / durum ----------

def load_cfg():
    p = os.path.join(BASE, "config.yaml")
    if not os.path.exists(p):
        sys.exit("config.yaml bulunamadı. Önce Kurulum.bat çalıştır (config.example.yaml'dan kopyalar).")
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def out_dir(cfg):
    d = os.path.join(BASE, cfg.get("output_dir", "output"))
    os.makedirs(d, exist_ok=True)
    return d


def state_path(cfg):
    return os.path.join(out_dir(cfg), "durum.json")


def load_state(cfg):
    try:
        with open(state_path(cfg), encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"videos": {}, "auto_done": []}


def save_state(cfg, st):
    with open(state_path(cfg), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)


def pick_music(cfg):
    d = os.path.join(BASE, cfg.get("music_dir", "music"))
    if not os.path.isdir(d):
        return None
    files = [os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(MUSIC_EXT)]
    return random.choice(files) if files else None


def slug(text):
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    s = re.sub(r"[^a-zA-Z0-9]+", "_", text.translate(tr)).strip("_").lower()
    return s[:40] or "video"


def caption(cfg, hook, names=()):
    tpl = cfg.get("caption", "{hook} {items}\n{hashtags}")
    return tpl.format(hook=hook, items=" | ".join(names), cta=cfg.get("cta", ""),
                      hashtags=cfg.get("hashtags", "")).strip()


def make(cfg, st, hero, hook, cards=None, subtitle=None, names=(), key=None):
    name = f"{dt.datetime.now():%Y%m%d_%H%M%S}_{slug(hook)}.mp4"
    path = os.path.join(out_dir(cfg), name)
    print(f"  -> {name} üretiliyor...")
    render.render_video(path, hero, hook, cfg.get("cta", "Link profilde!"), cards=cards,
                        subtitle=subtitle, theme=cfg.get("theme"),
                        seconds=float(cfg.get("video_seconds", 12)),
                        music=pick_music(cfg), font_path=cfg.get("font") or None)
    cap = caption(cfg, hook, names)
    with open(path[:-4] + ".txt", "w", encoding="utf-8") as f:
        f.write(cap)
    st["videos"][name] = {"caption": cap, "uploaded": False, "key": key}
    save_state(cfg, st)
    return path


# ---------- video türleri ----------

def item_cards(ids, highlight):
    from . import roblox_api as rb
    ids = list(dict.fromkeys(int(i) for i in ids))
    ids.sort(key=lambda i: i not in highlight)  # kendi itemlerin önce
    ids = ids[:4]
    thumbs = rb.asset_thumbnails(ids)
    cards = []
    for i in ids:
        d = rb.asset_details(i)
        img = rb.download_image(thumbs[i]) if thumbs.get(i) else rb.asset_image(i, big=False)
        cards.append({**d, "image": img, "highlight": i in highlight})
    return cards


def job_outfit(cfg, st, job):
    from . import roblox_api as rb
    highlight = {int(i) for i in job.get("highlight", [])}
    ids = job.get("items") or []
    if job.get("user_id"):
        hero = rb.avatar_image(job["user_id"])
    elif job.get("outfit_id"):
        hero = rb.outfit_image(job["outfit_id"])
        if not ids:
            ids = rb.outfit_asset_ids(job["outfit_id"])
    else:
        raise ValueError("outfit videosu için 'outfit_id' veya 'user_id' gerekli")
    cards = item_cards(ids, highlight) if ids else []
    priced = [c["price"] for c in cards if c.get("price")]
    sub = job.get("subtitle") or (f"Toplam R$ {sum(priced)}" if priced else None)
    return make(cfg, st, hero, job.get("hook", "BU KOMBİNE BAK"), cards, sub,
                [c["name"] for c in cards if c["highlight"]], key=job.get("key"))


def job_item(cfg, st, job):
    from . import roblox_api as rb
    aid = int(job["asset_id"])
    d = rb.asset_details(aid)
    hero = rb.avatar_image(job["user_id"]) if job.get("user_id") else rb.asset_image(aid)
    cards = None
    if job.get("user_id"):  # avatar büyük, item kartı altta
        cards = [{**d, "image": rb.asset_image(aid, big=False), "highlight": True}]
    sub = f"{d['name']} - {render.price_text(d['price'])}" if not cards else None
    return make(cfg, st, hero, job.get("hook", "YENİ ÇIKTI"), cards, sub, [d["name"]],
                key=job.get("key"))


def run_job(cfg, st, job):
    t = job.get("type", "outfit")
    return job_item(cfg, st, job) if t == "item" else job_outfit(cfg, st, job)


# ---------- komutlar ----------

def cmd_uret(cfg, args):
    st = load_state(cfg)
    jobs = cfg.get("videolar") or []
    if not jobs:
        print("config.yaml içinde 'videolar' listesi boş.")
    for i, job in enumerate(jobs, 1):
        print(f"[{i}/{len(jobs)}] {job.get('hook', '')}")
        try:
            run_job(cfg, st, job)
        except Exception as e:
            print(f"  HATA: {e}")


def cmd_oto(cfg, args):
    from . import roblox_api as rb
    a = cfg.get("oto") or {}
    if not a.get("creator_id"):
        sys.exit("config.yaml -> oto -> creator_id boş (Roblox kullanıcı ID'n veya grup ID'n).")
    st = load_state(cfg)
    ids = rb.creator_items(a["creator_id"], a.get("creator_type", "User"), int(a.get("max_items", 30)))
    new = [i for i in ids if i not in st["auto_done"]][: int(a.get("per_run", 3))]
    print(f"Mağazada {len(ids)} item bulundu, {len(new)} tanesi için video üretilecek.")
    hooks = a.get("hooks") or ["YENİ ÇIKTI"]
    for aid in new:
        job = {"type": "item", "asset_id": aid, "hook": random.choice(hooks), "key": f"auto:{aid}"}
        if a.get("avatar_user_id"):
            job["user_id"] = a["avatar_user_id"]
        try:
            run_job(cfg, st, job)
            st["auto_done"].append(aid)
            save_state(cfg, st)
        except Exception as e:
            print(f"  HATA ({aid}): {e}")


def cmd_demo(cfg, args):
    def fake(color, w=420, h=420, label=""):
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((w * .3, h * .05, w * .7, h * .35), 30, fill=color)       # kafa
        d.rounded_rectangle((w * .2, h * .37, w * .8, h * .7), 30, fill=(60, 60, 200))  # gövde
        d.rectangle((w * .25, h * .7, w * .48, h * .98), fill=(40, 40, 40))
        d.rectangle((w * .52, h * .7, w * .75, h * .98), fill=(40, 40, 40))
        d.polygon([(w * .25, h * .08), (w * .5, 0), (w * .75, h * .08)], fill=(255, 60, 60))  # şapka
        return img
    st = load_state(cfg)
    cards = [
        {"name": "Benim Şapkam (Kırmızı)", "price": 75, "image": fake((255, 210, 170)), "highlight": True},
        {"name": "Mavi Hoodie", "price": 5, "image": fake((255, 210, 170)), "highlight": False},
        {"name": "Siyah Pantolon", "price": 5, "image": fake((255, 210, 170)), "highlight": False},
        {"name": "Saç", "price": 0, "image": fake((255, 210, 170)), "highlight": False},
    ]
    p = make(cfg, st, fake((255, 210, 170), 720, 720), "BU KOMBİN 100 ROBUX ALTINDA", cards,
             "Toplam R$ 85", ["Benim Şapkam"], key="demo")
    print("Demo video:", p)


def cmd_giris(cfg, args):
    from . import tiktok
    tiktok.login(cfg, BASE)


def cmd_yukle(cfg, args):
    from . import tiktok
    st = load_state(cfg)
    pending = [n for n, v in st["videos"].items() if not v.get("uploaded")]
    limit = int((cfg.get("tiktok") or {}).get("max_per_run", 3))
    print(f"{len(pending)} yüklenmemiş video var, en fazla {limit} tanesi gönderilecek.")
    for name in pending[:limit]:
        path = os.path.join(out_dir(cfg), name)
        if not os.path.exists(path):
            continue
        print(f"  -> {name} TikTok'a gönderiliyor...")
        try:
            status = tiktok.upload(cfg, BASE, path, st["videos"][name]["caption"])
            st["videos"][name]["uploaded"] = True
            st["videos"][name]["tiktok_status"] = status
            save_state(cfg, st)
            print(f"     tamam ({status})")
        except Exception as e:
            print(f"     HATA: {e}")
            break


def cmd_dongu(cfg, args):
    hours = float(args.saat or (cfg.get("dongu_saat") or 6))
    print(f"Döngü başladı: her {hours} saatte bir video üret + yükle. Durdurmak için pencereyi kapat.")
    while True:
        cfg = load_cfg()  # ayar değişikliklerini yakala
        print(f"\n=== {dt.datetime.now():%d.%m.%Y %H:%M} ===")
        for fn in (cmd_oto, cmd_uret if args.liste else None, cmd_yukle):
            if fn:
                try:
                    fn(cfg, args)
                except SystemExit as e:
                    print(e)
                except Exception:
                    traceback.print_exc()
        time.sleep(hours * 3600)


def main():
    ap = argparse.ArgumentParser(prog="videobot")
    ap.add_argument("komut", choices=["uret", "oto", "demo", "tiktok-giris", "yukle", "dongu"])
    ap.add_argument("--saat", type=float, help="dongu: kaç saatte bir çalışsın")
    ap.add_argument("--liste", action="store_true", help="dongu: 'videolar' listesini de her turda üret")
    args = ap.parse_args()
    cfg = load_cfg()
    {"uret": cmd_uret, "oto": cmd_oto, "demo": cmd_demo, "tiktok-giris": cmd_giris,
     "yukle": cmd_yukle, "dongu": cmd_dongu}[args.komut](cfg, args)


if __name__ == "__main__":
    main()
