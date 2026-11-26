"""Roblox'un herkese açık API'leri (giriş / cookie gerektirmez)."""
import io
import time

import requests
from PIL import Image

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) RobloxVideoBot/1.0"


def _get(url, params=None, tries=5):
    r = None
    for i in range(tries):
        r = S.get(url, params=params, timeout=20)
        if r.status_code == 429:  # çok hızlı istek
            time.sleep(2 * (i + 1))
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()


def _thumbs(endpoint, params, tries=10):
    """Thumbnail hazır değilse ('Pending') biraz bekleyip tekrar sorar."""
    data = []
    for _ in range(tries):
        data = _get(f"https://thumbnails.roblox.com/v1/{endpoint}", params)["data"]
        if data and all(d.get("state") == "Completed" for d in data):
            break
        time.sleep(1.5)
    return {d["targetId"]: d.get("imageUrl") for d in data if d.get("imageUrl")}


def download_image(url):
    r = S.get(url, timeout=30)
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert("RGBA")


def asset_thumbnails(asset_ids, size="420x420"):
    ids = ",".join(str(i) for i in asset_ids)
    return _thumbs("assets", {"assetIds": ids, "size": size, "format": "Png",
                              "isCircular": "false", "returnPolicy": "PlaceHolder"})


def asset_image(asset_id, big=True):
    for size in (["700x700", "420x420"] if big else ["420x420"]):
        try:
            url = asset_thumbnails([asset_id], size).get(int(asset_id))
            if url:
                return download_image(url)
        except requests.HTTPError:
            continue
    raise RuntimeError(f"Item görseli alınamadı: {asset_id}")


def avatar_image(user_id):
    url = _thumbs("users/avatar", {"userIds": user_id, "size": "720x720",
                                   "format": "Png", "isCircular": "false"}).get(int(user_id))
    if not url:
        raise RuntimeError(f"Avatar görseli alınamadı: {user_id}")
    return download_image(url)


def outfit_image(outfit_id):
    url = _thumbs("users/outfits", {"userOutfitIds": outfit_id, "size": "420x420",
                                    "format": "Png", "isCircular": "false"}).get(int(outfit_id))
    if not url:
        raise RuntimeError(f"Outfit görseli alınamadı: {outfit_id}")
    return download_image(url)


def outfit_asset_ids(outfit_id):
    data = _get(f"https://avatar.roblox.com/v1/outfits/{outfit_id}/details")
    return [a["id"] for a in data.get("assets", [])]


def asset_details(asset_id):
    d = _get(f"https://economy.roblox.com/v2/assets/{asset_id}/details")
    return {
        "id": int(asset_id),
        "name": d.get("Name") or str(asset_id),
        "price": d.get("PriceInRobux") if d.get("IsForSale") else None,
        "creator": (d.get("Creator") or {}).get("Name", ""),
    }


def creator_items(creator_id, creator_type="User", limit=30):
    """Bir kullanıcının / grubun katalogdaki item ID'leri (en yeniler önce)."""
    lim = min([x for x in (10, 28, 30, 60, 120) if x >= limit] or [120])
    data = _get("https://catalog.roblox.com/v1/search/items", {
        "category": "All", "creatorTargetId": creator_id, "creatorType": creator_type,
        "limit": lim, "sortType": 3,
    })
    return [d["id"] for d in data.get("data", []) if d.get("itemType") == "Asset"][:limit]
