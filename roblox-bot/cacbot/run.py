"""Kaydedilen CAC adımlarını döngüde oynatır.

Durdurmak için: F12  (veya fareyi ekranın sol üst köşesine götür)
"""
import json
import os
import random
import sys
import time

import pyautogui
import yaml
from pynput import keyboard

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
STEPS = os.path.join(HERE, "adimlar.json")

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05
stop = False


def on_press(key):
    global stop
    if key == keyboard.Key.f12:
        stop = True
        print("\nF12 -> durduruluyor...")
        return False


def wait(sec):
    end = time.time() + sec
    while time.time() < end and not stop:
        time.sleep(0.1)


def click(x, y):
    # Roblox butonları hover'ı görmeden tıklamayı bazen kaçırıyor: önce üstüne gel, kıpırdat, tıkla
    pyautogui.moveTo(x, y, duration=0.15)
    pyautogui.moveRel(2, 0)
    pyautogui.moveRel(-2, 0)
    time.sleep(0.08)
    pyautogui.mouseDown()
    time.sleep(0.06)
    pyautogui.mouseUp()


def type_text(text, enter):
    pyautogui.press("backspace", presses=40, interval=0.01)  # kutuda eski yazı varsa temizle
    pyautogui.write(str(text), interval=0.04)
    if enter:
        time.sleep(0.1)
        pyautogui.press("enter")


def do(step, n, cfg):
    t = step["tip"]
    if t == "tikla":
        click(step["x"], step["y"])
    elif t == "akis_sec":
        x, y = step["noktalar"][(n - 1) % len(step["noktalar"])]
        click(x, y)
    elif t == "yaz_sapka_id":
        type_text(cfg["sapka_id"], step.get("enter", True))
    elif t == "yaz_isim":
        name = random.choice(cfg.get("isimler") or ["recreate {n}"]).format(n=n)
        type_text(name, step.get("enter", True))
    elif t == "kaydir":
        pyautogui.moveTo(step["x"], step["y"], duration=0.1)
        pyautogui.scroll(int(step.get("miktar", -5)) * 120)
    elif t == "bekle":
        wait(float(step.get("sn", 1)))


def main():
    if not os.path.exists(STEPS):
        sys.exit("Önce adımları kaydet: CAC-Kaydet.bat")
    with open(STEPS, encoding="utf-8") as f:
        steps = json.load(f)
    with open(os.path.join(BASE, "config.yaml"), encoding="utf-8") as f:
        cfg = (yaml.safe_load(f) or {}).get("cac") or {}
    if not str(cfg.get("sapka_id", "0")).strip("0"):
        print("UYARI: config.yaml -> cac -> sapka_id boş görünüyor.")

    step_wait = float(cfg.get("adimlar_arasi_bekleme", 1.0))
    post_wait = float(cfg.get("paylasimlar_arasi_bekleme", 90))
    total = int(cfg.get("max_paylasim", 30))

    keyboard.Listener(on_press=on_press, daemon=True).start()
    print(f"{len(steps)} adım yüklendi, {total} paylaşım yapılacak.")
    print("5 saniye içinde Roblox penceresine geç! Durdurmak için F12.")
    wait(5)

    for n in range(1, total + 1):
        if stop:
            break
        print(f"[{n}/{total}] paylaşım...")
        for step in steps:
            if stop:
                break
            try:
                do(step, n, cfg)
            except pyautogui.FailSafeException:
                print("Fare köşeye götürüldü -> durduruldu.")
                return
            wait(step_wait)
        if n < total and not stop:
            print(f"   bitti, {post_wait:.0f} sn bekleniyor...")
            wait(post_wait)
    print("Makro bitti.")


if __name__ == "__main__":
    main()
