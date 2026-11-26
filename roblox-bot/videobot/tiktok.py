"""TikTok resmi Content Posting API ile video yükleme.

mode: inbox  -> video TikTok uygulamana TASLAK olarak düşer, sen ses ekleyip paylaşırsın.
                (TikTok onayı gerektirmez, en garantili yol)
mode: direct -> direkt paylaşır. Uygulaman TikTok'un denetiminden (audit) geçene kadar
                videolar sadece 'SELF_ONLY' (yalnızca ben) olarak paylaşılabilir.
"""
import json
import os
import secrets
import time
import urllib.parse
import webbrowser

import requests

API = "https://open.tiktokapis.com/v2"
TOKEN_FILE = "tiktok_token.json"


def _token_path(base):
    return os.path.join(base, TOKEN_FILE)


def login(cfg, base):
    tk = cfg["tiktok"]
    state = secrets.token_urlsafe(12)
    url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
        "client_key": tk["client_key"],
        "scope": "user.info.basic,video.upload,video.publish",
        "response_type": "code",
        "redirect_uri": tk["redirect_uri"],
        "state": state,
    })
    print("\nTarayıcıda TikTok giriş sayfası açılıyor. İzin verdikten sonra yönlendirildiğin")
    print("sayfanın ADRES ÇUBUĞUNDAKİ linkin tamamını kopyalayıp buraya yapıştır.\n")
    print(url, "\n")
    webbrowser.open(url)
    back = input("Link: ").strip()
    q = urllib.parse.parse_qs(urllib.parse.urlparse(back).query)
    code = (q.get("code") or [back])[0]
    r = requests.post(f"{API}/oauth/token/", data={
        "client_key": tk["client_key"], "client_secret": tk["client_secret"],
        "code": code, "grant_type": "authorization_code", "redirect_uri": tk["redirect_uri"],
    }, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30)
    data = r.json()
    if "access_token" not in data:
        raise RuntimeError(f"TikTok giriş başarısız: {data}")
    _save(base, data)
    print("TikTok girişi tamam.")


def _save(base, data):
    data["obtained_at"] = int(time.time())
    with open(_token_path(base), "w", encoding="utf-8") as f:
        json.dump(data, f)


def access_token(cfg, base):
    p = _token_path(base)
    if not os.path.exists(p):
        raise RuntimeError("Önce TikTok girişi yap: TikTok-Giris.bat")
    with open(p, encoding="utf-8") as f:
        tok = json.load(f)
    if time.time() > tok["obtained_at"] + tok.get("expires_in", 86400) - 300:
        tk = cfg["tiktok"]
        r = requests.post(f"{API}/oauth/token/", data={
            "client_key": tk["client_key"], "client_secret": tk["client_secret"],
            "grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
        }, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30)
        new = r.json()
        if "access_token" not in new:
            raise RuntimeError(f"TikTok token yenilenemedi, tekrar giriş yap: {new}")
        _save(base, new)
        tok = new
    return tok["access_token"]


def _post(path, token, body):
    r = requests.post(f"{API}{path}", json=body, timeout=60, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"})
    data = r.json()
    err = data.get("error", {})
    if err.get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok API hatası ({path}): {err}")
    return data.get("data", {})


def upload(cfg, base, video_path, caption):
    token = access_token(cfg, base)
    tk = cfg["tiktok"]
    size = os.path.getsize(video_path)
    chunk = size if size <= 64 * 1024 * 1024 else 10 * 1024 * 1024
    count = max(1, size // chunk)
    source = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": count}

    if tk.get("mode", "inbox") == "direct":
        info = _post("/post/publish/creator_info/query/", token, {})
        options = info.get("privacy_level_options", ["SELF_ONLY"])
        privacy = tk.get("privacy", "SELF_ONLY")
        if privacy not in options:
            privacy = "SELF_ONLY" if "SELF_ONLY" in options else options[0]
        init = _post("/post/publish/video/init/", token, {
            "post_info": {"title": caption[:2200], "privacy_level": privacy,
                          "disable_comment": False, "disable_duet": False, "disable_stitch": False},
            "source_info": source})
    else:
        init = _post("/post/publish/inbox/video/init/", token, {"source_info": source})

    with open(video_path, "rb") as f:
        for i in range(count):
            start = i * chunk
            end = size - 1 if i == count - 1 else start + chunk - 1
            f.seek(start)
            part = f.read(end - start + 1)
            r = requests.put(init["upload_url"], data=part, timeout=300, headers={
                "Content-Type": "video/mp4", "Content-Length": str(len(part)),
                "Content-Range": f"bytes {start}-{end}/{size}"})
            if r.status_code not in (200, 201, 206):
                raise RuntimeError(f"Yükleme hatası {r.status_code}: {r.text[:300]}")

    pid = init["publish_id"]
    for _ in range(30):
        st = _post("/post/publish/status/fetch/", token, {"publish_id": pid})
        status = st.get("status", "")
        if status in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX"):
            return status
        if status == "FAILED":
            raise RuntimeError(f"TikTok işlemi başarısız: {st}")
        time.sleep(5)
    return "PROCESSING"
