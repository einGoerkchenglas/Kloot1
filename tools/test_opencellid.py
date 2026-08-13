"""
Qualitaetstest fuer OpenCellID – wie brauchbar sind die Zellpositionen
fuer das Ausrichten einer Antenne?

Der Token wird NICHT im Skript gespeichert, sondern aus der Umgebung gelesen:

    PowerShell:  $env:OPENCELLID_TOKEN = "dein-token"
    Git Bash:    export OPENCELLID_TOKEN="dein-token"

Aufrufe:
    python tools/test_opencellid.py                 # voller Qualitaetstest Oesterreich
    python tools/test_opencellid.py 232,1,1234,5678 # eine konkrete Zelle nachschlagen
                                                    # (MCC,MNC,LAC/TAC,CellID aus dem Router)
"""

import csv, gzip, io, json, math, os, re, statistics, sys, urllib.request

TOKEN = os.environ.get("OPENCELLID_TOKEN", "").strip()
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
CACHE = os.path.join(HERE, "_ocid_232.csv.gz")      # einmal geladen, dann wiederverwendet

BETREIBER = {1: "A1", 9: "A1", 11: "A1",
             3: "Magenta", 7: "Magenta",
             5: "Drei", 10: "Drei", 12: "Drei", 14: "Drei"}
netz = lambda mnc: BETREIBER.get(mnc, "MNC %d" % mnc)


def http(url, timeout=180):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (signal-tuner Qualitaetstest)",
        "Accept-Encoding": "identity"})
    return urllib.request.urlopen(req, timeout=timeout)


def dist(a, b):
    """Entfernung in Metern zwischen (lat,lon)-Paaren."""
    R, t = 6371000.0, math.pi / 180
    dla, dlo = (b[0] - a[0]) * t, (b[1] - a[1]) * t
    s = math.sin(dla / 2) ** 2 + math.cos(a[0] * t) * math.cos(b[0] * t) * math.sin(dlo / 2) ** 2
    return 2 * R * math.asin(math.sqrt(s))


# ---------------------------------------------------------------- Kataster
def lade_kataster():
    """masten.js einlesen – dient als Referenz fuer den Positionsvergleich."""
    p = os.path.join(PROJ, "masten.js")
    if not os.path.exists(p):
        return []
    txt = open(p, encoding="utf-8").read()
    lat0 = float(re.search(r"lat0:\s*([\d.]+)", txt).group(1))
    lon0 = float(re.search(r"lon0:\s*([\d.]+)", txt).group(1))
    pts = []
    for t, d in re.findall(r'\{t:"(\w+)",n:\d+,d:"([0-9a-z]*)"\}', txt):
        if t != "mobilfunk":
            continue
        for i in range(0, len(d), 8):
            pts.append((lat0 + int(d[i:i+4], 36) / 1e5,
                        lon0 + int(d[i+4:i+8], 36) / 1e5))
    return pts


def naechster(p, refs, fenster=0.02):
    """Kleinste Entfernung von p zu refs, grob ueber die Breite vorgefiltert."""
    best = None
    for q in refs:
        if abs(q[0] - p[0]) > fenster:
            continue
        d = dist(p, q)
        if best is None or d < best:
            best = d
    return best


# ---------------------------------------------------------------- Einzelabfrage
def einzelzelle(arg):
    teile = [int(x) for x in re.split(r"[,;\s]+", arg.strip()) if x]
    if len(teile) != 4:
        sys.exit("Bitte im Format MCC,MNC,LAC,CellID angeben – z.B. 232,1,1234,5678")
    mcc, mnc, lac, cid = teile
    url = ("https://opencellid.org/cell/get?key=%s&mcc=%d&mnc=%d&lac=%d&cellid=%d&format=json"
           % (TOKEN, mcc, mnc, lac, cid))
    try:
        d = json.loads(http(url, 60).read().decode("utf-8"))
    except Exception as ex:
        sys.exit("Abfrage fehlgeschlagen: %s" % ex)

    if d.get("error") or "lat" not in d:
        print("Zelle nicht gefunden. Antwort:", d)
        print("\nDas ist normal: OpenCellID kennt laengst nicht jede Zelle.")
        return

    print("Zelle %d-%d  LAC/TAC %d  Cell %d  (%s)" % (mcc, mnc, lac, cid, netz(mnc)))
    print("  Position   : %.5f, %.5f" % (float(d["lat"]), float(d["lon"])))
    print("  Funktechnik: %s" % d.get("radio", "?"))
    print("  Streuung   : %s m (Schaetzung von OpenCellID)" % d.get("range", "?"))
    print("  Messungen  : %s" % d.get("samples", "?"))
    if int(d.get("cellid", cid)) > 65535:
        enb = int(d["cellid"]) >> 8
        print("  eNodeB     : %d, Sektor %d" % (enb, int(d["cellid"]) & 0xFF))

    kat = lade_kataster()
    if kat:
        n = naechster((float(d["lat"]), float(d["lon"])), kat)
        if n is not None:
            print("  Naechster Mast im Kataster: %.0f m entfernt" % n)


# ---------------------------------------------------------------- Massentest
def hole_oesterreich(pfad=None):
    if pfad:
        print("Lese lokale Datei: %s (%s KB)" % (pfad, round(os.path.getsize(pfad) / 1024)))
        return open(pfad, "rb").read()
    if os.path.exists(CACHE):
        print("Verwende zwischengespeicherte Datei (%s KB)" % round(os.path.getsize(CACHE) / 1024))
        return open(CACHE, "rb").read()
    url = "https://opencellid.org/ocid/downloads?token=%s&type=mcc&file=232.csv.gz" % TOKEN
    print("Lade Datensatz fuer Oesterreich (MCC 232) ...")
    roh = http(url).read()
    if roh[:2] != b"\x1f\x8b":
        sys.exit("Kein gueltiges Archiv erhalten. Antwort:\n" + roh[:400].decode("utf-8", "replace")
                 + "\n\nHaeufigste Ursache: Der Token hat kein Download-Kontingent mehr "
                   "(freie Konten: begrenzte Downloads pro Tag).")
    open(CACHE, "wb").write(roh)
    print("Gespeichert unter %s (%s KB)" % (CACHE, round(len(roh) / 1024)))
    return roh


def massentest(pfad=None):
    roh = hole_oesterreich(pfad)
    zellen = []
    strom = (gzip.open(io.BytesIO(roh), "rt", encoding="utf-8", errors="replace")
             if roh[:2] == b"\x1f\x8b"
             else io.StringIO(roh.decode("utf-8", "replace")))
    # Die Downloads von OpenCellID kommen ohne Kopfzeile; Reihenfolge ist fest.
    SPALTEN = ["radio", "mcc", "net", "area", "cell", "unit", "lon", "lat",
               "range", "samples", "changeable", "created", "updated", "averageSignal"]
    with strom as f:
        erste = f.readline()
        if not erste.lower().startswith("radio,mcc"):
            f.seek(0)                       # keine Kopfzeile -> von vorne lesen
        r = csv.DictReader(f, fieldnames=SPALTEN)
        for z in r:
            try:
                zellen.append({
                    "radio": z["radio"], "mnc": int(z["net"]),
                    "lat": float(z["lat"]), "lon": float(z["lon"]),
                    "range": int(float(z["range"] or 0)),
                    "samples": int(float(z["samples"] or 0)),
                    "cell": int(float(z["cell"] or 0)), "area": int(float(z["area"] or 0)),
                })
            except (ValueError, KeyError):
                continue

    print("\n=== Datenbestand Oesterreich ===")
    print("Zellen gesamt: %d" % len(zellen))

    def verteilung(titel, schluessel):
        z = {}
        for c in zellen:
            k = schluessel(c)
            z[k] = z.get(k, 0) + 1
        print("\n%s:" % titel)
        for k, v in sorted(z.items(), key=lambda x: -x[1])[:8]:
            print("  %-12s %7d  (%2d%%)" % (k, v, round(100 * v / len(zellen))))

    verteilung("Nach Funktechnik", lambda c: c["radio"])
    verteilung("Nach Betreiber", lambda c: netz(c["mnc"]))

    rng = sorted(c["range"] for c in zellen if c["range"] > 0)
    smp = sorted(c["samples"] for c in zellen if c["samples"] > 0)
    if rng:
        print("\nSelbsteinschaetzung der Genauigkeit (Feld 'range'):")
        for q, name in ((0.25, "unteres Viertel"), (0.5, "Median"), (0.75, "oberes Viertel")):
            print("  %-16s %6d m" % (name, rng[int(q * (len(rng) - 1))]))
        print("  unter  500 m    %3d%% der Zellen" % round(100 * sum(1 for x in rng if x < 500) / len(rng)))
        print("  unter 1000 m    %3d%% der Zellen" % round(100 * sum(1 for x in rng if x < 1000) / len(rng)))
    if smp:
        print("\nMessungen je Zelle: Median %d, nur eine Messung bei %d%%"
              % (smp[len(smp) // 2], round(100 * sum(1 for x in smp if x == 1) / len(smp))))

    # --- Abgleich gegen den Senderkataster -------------------------------
    kat = lade_kataster()
    if not kat:
        print("\n(masten.js nicht gefunden – Positionsvergleich uebersprungen)")
        return
    print("\n=== Positionsvergleich gegen den Senderkataster ===")
    print("Referenz: %d Mobilfunkstandorte" % len(kat))

    lte = [c for c in zellen if c["radio"] in ("LTE", "NR")]
    stich = lte[:: max(1, len(lte) // 400)][:400]          # Stichprobe, sonst dauert es zu lang
    abst = [d for d in (naechster((c["lat"], c["lon"]), kat) for c in stich) if d is not None]
    if abst:
        abst.sort()
        print("Stichprobe: %d LTE/5G-Zellen" % len(abst))
        print("  Median-Abstand zum naechsten Mast : %5.0f m" % abst[len(abst) // 2])
        print("  Mittelwert                        : %5.0f m" % statistics.mean(abst))
        for s in (100, 250, 500, 1000):
            print("  innerhalb %4d m                  : %3d%%"
                  % (s, round(100 * sum(1 for x in abst if x <= s) / len(abst))))

    # --- Sektoren desselben Standorts ------------------------------------
    orte = {}
    for c in lte:
        if c["cell"] > 65535:
            orte.setdefault((c["mnc"], c["cell"] >> 8), []).append(c)
    mehr = [v for v in orte.values() if len(v) > 1]
    if mehr:
        streu = []
        for grp in mehr[:600]:
            mlat = statistics.mean(c["lat"] for c in grp)
            mlon = statistics.mean(c["lon"] for c in grp)
            streu.append(max(dist((mlat, mlon), (c["lat"], c["lon"])) for c in grp))
        streu.sort()
        print("\n=== Sektoren desselben Mastes (eNodeB) ===")
        print("Standorte mit mehreren Sektoren: %d" % len(mehr))
        print("  Median-Streuung der Sektoren um ihren Mittelpunkt: %.0f m"
              % streu[len(streu) // 2])
        print("  (kleine Streuung = die Sektorpositionen sind konsistent)")

    # --- Laesst sich der Zelle eindeutig ein Mast zuordnen? --------------
    # Idee: OpenCellID grob -> naechster Kataster-Mast genau. Das klappt nur,
    # wenn der zweitnaechste Mast deutlich weiter weg ist.
    print("\n=== Zuordnung Zelle -> Mast (Hybrid-Ansatz) ===")
    dicht, duenn = [], []
    for c in stich[:250]:
        p = (c["lat"], c["lon"])
        nah = sorted(d for d in (dist(p, q) for q in kat if abs(q[0] - p[0]) < 0.05) )[:2]
        if len(nah) < 2:
            continue
        d1, d2 = nah
        # Mastdichte am Ort: wie viele Masten im Umkreis von 2 km?
        n2 = sum(1 for q in kat if abs(q[0] - p[0]) < 0.02 and dist(p, q) < 2000)
        eindeutig = d1 < 600 and d2 > 2 * d1
        (dicht if n2 > 6 else duenn).append(eindeutig)

    for name, menge in (("dicht bebaut (>6 Masten in 2 km)", dicht),
                        ("laendlich (<=6 Masten in 2 km)", duenn)):
        if menge:
            print("  %-34s %3d%% eindeutig zuordenbar  (%d Zellen)"
                  % (name, round(100 * sum(menge) / len(menge)), len(menge)))

    print("\n=== Bewertung fuer die Antennenausrichtung ===")
    if abst:
        med = abst[len(abst) // 2]
        gut = round(100 * sum(1 for x in abst if x <= 250) / len(abst))
        print("Auf 3 km Entfernung entspricht der Median-Fehler von %.0f m rund %.1f Grad"
              % (med, math.degrees(math.atan(med / 3000.0))))
        print("%d%% der Zellen liegen naeher als 250 m an einem bekannten Mast." % gut)
        print("Fazit: %s" % (
            "brauchbar als Startpunkt, Feinausrichtung weiterhin ueber den SINR."
            if med < 400 else
            "als exakte Peilung zu ungenau – eher zur Identifikation der Zelle geeignet."))


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None

    # Lokale Datei auswerten – dafuer wird kein Token gebraucht
    if arg and (arg.endswith(".gz") or arg.endswith(".csv")):
        massentest(arg)
        sys.exit()

    if not TOKEN:
        sys.exit("Kein Token gefunden.\n"
                 "  PowerShell:  $env:OPENCELLID_TOKEN = \"dein-token\"\n"
                 "  Git Bash:    export OPENCELLID_TOKEN=\"dein-token\"\n"
                 "Oder eine bereits geladene Datei auswerten:\n"
                 "  python tools/test_opencellid.py \"%s\\Downloads\\232.csv.gz\""
                 % os.environ.get("USERPROFILE", "~"))
    if arg:
        einzelzelle(arg)
    else:
        massentest()
