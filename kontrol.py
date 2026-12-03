"""Valent CRM durum yoklaması (GitHub Actions, 5 dakikada bir).

Yalnız herkese açık adresleri yoklar; hiçbir kimlik bilgisi kullanmaz.
Sonuçları data/ altına yazar: status.json (son durum), days.json (son 90 gün,
bileşen başına gün gün çalışma oranı), incidents.json (kesinti kayıtları).
"""

import json
import os
import socket
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

HOST = "crm.valentcrm.com"
BILESENLER = [
    {"id": "panel", "ad": "Panel girişi", "yol": "/valent/auth-login.php", "icerik": 'id="login-password"'},
    {"id": "randevu", "ad": "Online randevu", "yol": "/randevu/", "icerik": 'id="phone"'},
    {"id": "portal", "ad": "Hasta portalı", "yol": "/portal/", "icerik": "<form"},
]
YAVAS_MS = 5000
GUN_SAKLA = 90
VERI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def yukle(ad, bos):
    try:
        with open(os.path.join(VERI, ad), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return bos


def yaz(ad, veri):
    os.makedirs(VERI, exist_ok=True)
    with open(os.path.join(VERI, ad), "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def yokla(b):
    """İki deneme: tek seferlik ağ hıçkırığı kesinti sayılmasın."""
    sonuc = {"id": b["id"], "status": "down", "code": 0, "ms": 0}
    for deneme in range(2):
        bas = time.monotonic()
        try:
            istek = urllib.request.Request(
                "https://" + HOST + b["yol"],
                headers={"User-Agent": "valentcrm-status/1.0 (+https://github.com)"},
            )
            with urllib.request.urlopen(istek, timeout=20) as y:
                govde = y.read(400_000).decode("utf-8", "replace")
                sonuc["code"] = y.status
                sonuc["ms"] = int((time.monotonic() - bas) * 1000)
                if y.status == 200 and b["icerik"] in govde:
                    sonuc["status"] = "degraded" if sonuc["ms"] > YAVAS_MS else "up"
                    return sonuc
        except urllib.error.HTTPError as e:
            sonuc["code"] = e.code
            sonuc["ms"] = int((time.monotonic() - bas) * 1000)
        except (urllib.error.URLError, socket.timeout, ConnectionError, ssl.SSLError):
            sonuc["code"] = 0
            sonuc["ms"] = int((time.monotonic() - bas) * 1000)
        if deneme == 0:
            time.sleep(10)
    return sonuc


def sertifika_gun():
    try:
        baglam = ssl.create_default_context()
        with socket.create_connection((HOST, 443), timeout=15) as s:
            with baglam.wrap_socket(s, server_hostname=HOST) as t:
                bitis = ssl.cert_time_to_seconds(t.getpeercert()["notAfter"])
        return int((bitis - time.time()) // 86400)
    except (OSError, ssl.SSLError, KeyError, ValueError):
        return None


def main():
    simdi = datetime.now(timezone.utc).replace(microsecond=0)
    zaman = simdi.isoformat().replace("+00:00", "Z")
    gun = simdi.date().isoformat()

    sonuclar = [yokla(b) for b in BILESENLER]
    for s, b in zip(sonuclar, BILESENLER):
        s["name"] = b["ad"]

    # Gün gün çalışma oranı: "up" ve "degraded" ayakta sayılır.
    gunler = yukle("days.json", {})
    kayit = gunler.setdefault(gun, {})
    for s in sonuclar:
        ok, toplam = kayit.get(s["id"], [0, 0])
        kayit[s["id"]] = [ok + (1 if s["status"] != "down" else 0), toplam + 1]
    sinir = (simdi.date() - timedelta(days=GUN_SAKLA - 1)).isoformat()
    gunler = {g: v for g, v in gunler.items() if g >= sinir}

    # Kesinti kaydı: düşüşte açılır, düzelince kapanır.
    olaylar = yukle("incidents.json", [])
    for s in sonuclar:
        acik = next((o for o in olaylar if o["id"] == s["id"] and not o.get("end")), None)
        if s["status"] == "down" and acik is None:
            olaylar.append({"id": s["id"], "name": s["name"], "start": zaman, "end": None, "code": s["code"]})
        elif s["status"] != "down" and acik is not None:
            acik["end"] = zaman
    olaylar = olaylar[-200:]

    yaz("status.json", {"checked_at": zaman, "host": HOST, "cert_days": sertifika_gun(), "components": sonuclar})
    yaz("days.json", gunler)
    yaz("incidents.json", olaylar)
    print(zaman, " ".join(s["id"] + "=" + s["status"] for s in sonuclar))


if __name__ == "__main__":
    main()
