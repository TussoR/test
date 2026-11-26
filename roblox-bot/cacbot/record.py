"""CAC adımlarını kaydeder. Roblox'u aç, CAC'ye gir, sonra bunu çalıştır.

Fareyi ilgili butonun üstüne getirip tuşa bas:
  F6  = buraya TIKLA
  F7  = şapka ID'sini YAZ (+Enter)       (önce arama kutusuna F6 ile tıklama ekle)
  F8  = outfit ismini YAZ (+Enter)       (önce isim kutusuna F6 ile tıklama ekle)
  F9  = AKIŞTAN OUTFIT SEÇ noktası       (birden fazla basarsan bot her turda sıradakini seçer)
  F5  = aşağı KAYDIR (fare nerdeyse orada)
  F10 = 2 saniye BEKLE
  F4  = son adımı SİL
  F11 = KAYDET ve çık
"""
import json
import os

import pyautogui
from pynput import keyboard

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "adimlar.json")
steps = []


def show(msg):
    print(f"  [{len(steps):02d}] {msg}")


def on_press(key):
    x, y = pyautogui.position()
    if key == keyboard.Key.f6:
        steps.append({"tip": "tikla", "x": x, "y": y})
        show(f"tıkla ({x}, {y})")
    elif key == keyboard.Key.f7:
        steps.append({"tip": "yaz_sapka_id", "enter": True})
        show("şapka ID'sini yaz + Enter")
    elif key == keyboard.Key.f8:
        steps.append({"tip": "yaz_isim", "enter": True})
        show("outfit ismini yaz + Enter")
    elif key == keyboard.Key.f9:
        if steps and steps[-1]["tip"] == "akis_sec":
            steps[-1]["noktalar"].append([x, y])
            show(f"akıştan outfit seç -> {len(steps[-1]['noktalar'])}. nokta ({x}, {y})")
        else:
            steps.append({"tip": "akis_sec", "noktalar": [[x, y]]})
            show(f"akıştan outfit seç ({x}, {y})")
    elif key == keyboard.Key.f5:
        steps.append({"tip": "kaydir", "x": x, "y": y, "miktar": -5})
        show(f"aşağı kaydır ({x}, {y})")
    elif key == keyboard.Key.f10:
        steps.append({"tip": "bekle", "sn": 2})
        show("2 sn bekle")
    elif key == keyboard.Key.f4 and steps:
        removed = steps.pop()
        print(f"  silindi: {removed}")
    elif key == keyboard.Key.f11:
        with open(PATH, "w", encoding="utf-8") as f:
            json.dump(steps, f, ensure_ascii=False, indent=2)
        print(f"\n{len(steps)} adım kaydedildi -> {PATH}")
        return False


def main():
    print(__doc__)
    print("Kayıt başladı. Roblox penceresine geç ve adımları sırayla ekle.\n")
    with keyboard.Listener(on_press=on_press) as listener:
        listener.join()


if __name__ == "__main__":
    main()
