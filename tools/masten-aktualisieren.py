"""Erzeugt masten.js neu aus dem Senderkataster.

Aufruf aus dem Projektordner:

    python tools/masten-aktualisieren.py

Holt die Standortliste in EINEM Abruf und schreibt sie kompakt nach masten.js.
Danach fragt die App nichts mehr nach - alles laeuft lokal. Ein- bis zweimal
im Jahr genuegt; laut Betreiber werden die Daten alle zwei Wochen gepflegt.

Nur fuer den privaten Gebrauch. Die Daten stammen vom Forum Mobilkommunikation
und stehen nicht unter einer freien Lizenz - nicht weitergeben.
"""

import json, math, os, datetime, urllib.request

URL = "https://www.senderkataster.at/backend/data/getconfig.php"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "masten.js")

LAT0, LON0 = 46.0, 9.0          # Nullpunkt, damit alle Werte positiv bleiben
R = 20037508.342789244          # Web-Mercator-Halbumfang

# Layer-Nummern aus den Daten. Zuordnung geografisch geprueft: Layer 2 liegt auf
# Bergstandorten (Dobratsch, Gaisberg), Layer 0 in Ortszentren.
NAMES = {1: "mobilfunk", 2: "rundfunk", 0: "messpunkt"}

to_lat = lambda y: math.degrees(math.atan(math.exp(float(y) / R * math.pi)) * 2 - math.pi / 2)
to_lon = lambda x: float(x) / R * 180.0


def b36(n, w=4):
    s = ""
    while n:
        n, r = divmod(n, 36)
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
    return s.rjust(w, "0")


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (persoenliche Auswertung)"})
    raw = urllib.request.urlopen(req, timeout=60).read()
    data = json.loads(raw)["data"]
    print("abgerufen: %d Standorte (%d KB)" % (len(data), len(raw) / 1024))

    groups = {}
    for d in data:
        lat, lon = to_lat(d["y"]), to_lon(d["x"])
        a, o = round((lat - LAT0) * 1e5), round((lon - LON0) * 1e5)
        if not (0 <= a < 36**4 and 0 <= o < 36**4):
            print("  uebersprungen (ausserhalb des Rasters): %.5f, %.5f" % (lat, lon))
            continue
        groups.setdefault(NAMES.get(d["layer"], "sonstige"), []).append((a, o))

    parts = []
    for name in ("mobilfunk", "rundfunk", "messpunkt"):
        pts = sorted(groups.get(name, []))
        enc = "".join(b36(a) + b36(o) for a, o in pts)
        parts.append('  {t:"%s",n:%d,d:"%s"}' % (name, len(pts), enc))
        print("  %-10s %5d Punkte -> %6.1f KB" % (name, len(pts), len(enc) / 1024))

    heute = datetime.date.today().isoformat()
    js = """/* Senderkataster-Standorte Oesterreich - lokaler Datenbestand fuer den Signal Tuner.
   Einmalig abgerufen von senderkataster.at am %s, danach keine Abfrage mehr.
   Nur fuer den privaten Gebrauch - nicht weitergeben oder veroeffentlichen.

   Kodierung: je Punkt 8 Zeichen Base36 - 4 fuer Breite, 4 fuer Laenge,
   als Vielfache von 1e-5 Grad ab dem Nullpunkt %s N / %s E.

   Hinweis der Quelle: Die Standortadressen werden aus rechtlichen Gruenden nicht
   offengelegt; die Punkte sind daher naeherungsweise und nicht metergenau. */
window.SK = {
 stand: "%s",
 lat0: %s, lon0: %s,
 gruppen: [
%s
 ]
};
""" % (heute, LAT0, LON0, heute, LAT0, LON0, ",\n".join(parts))

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(js)
    print("geschrieben: %s (%d KB)" % (OUT, os.path.getsize(OUT) / 1024))
    print("Nicht vergessen: CACHE-Version in sw.js hochzaehlen, damit die Datei neu geladen wird.")


if __name__ == "__main__":
    main()
