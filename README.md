# Signal Tuner

Persönliche App zum Auswerten von Funkdaten und zum Ausrichten von Antennen.
Aktuell umgesetzt: **Mobilfunk (LTE / 5G NSA / 5G SA)**.

Alles steckt in `index.html` – kein Build, keine Abhängigkeiten, keine Server.
Alle Daten bleiben im Browser des jeweiligen Geräts (`localStorage`).

## Was die App macht

1. **Werte eintragen** – RSRP, RSRQ, SINR, RSSI, CQI, TX-Power, dazu optional Band,
   Bandbreite, Timing Advance, Ping und der Pegel des zweiten MIMO-Pfads.
2. **Auswerten** – jeder Wert wird auf eine Skala von 0–100 umgerechnet. Der schlechteste
   Wert wird als **Flaschenhals** angezeigt, mit Erklärung, was er bewirkt, einem realistischen
   Zielwert und konkreten Maßnahmen.
3. **Diagnose** – Regeln prüfen die Werte im Zusammenspiel, z.B. „starkes, aber gestörtes
   Signal“, „Zelle ausgelastet“, „Router am Uplink-Limit“, unbalancierte MIMO-Pfade oder ein
   auffälliger Abstand zwischen RSSI und RSRP.
4. **Standort & Ausrichtung** – am Handy per GPS und Kompass, am PC per manueller Eingabe.
5. **Karte & Masten** – amtliche Karte bzw. Luftbild von basemap.at mit deinem Standort, einem
   Richtstrahl in Antennenrichtung und **allen Senderstandorten Österreichs** aus dem
   Senderkataster. Sender antippen oder aus der Liste „Sender in deiner Nähe“ wählen, dann
   rechnet die App Entfernung, Sollrichtung und die konkrete Drehkorrektur („48° nach links“).
6. **Verlauf** – Messungen mit Name, Koordinaten, Himmelsrichtung, Neigung und Notiz
   speichern und vergleichen. Die beste Position wird markiert.

## Der Senderstandort-Datenbestand

Die Datei `masten.js` enthält **16.138 Standorte** aus dem
[Senderkataster](https://www.senderkataster.at/): Mobilfunk (14.824), Rundfunk (765) und
Messpunkte (549). Sie werden auf der Karte angezeigt und lassen sich antippen, um sie
anzupeilen.

**Wie sie dorthin kamen.** Der Senderkataster lädt beim Öffnen seiner Seite alle Standorte in
einem einzigen Aufruf. Genau dieser Aufruf wurde **ein Mal** ausgeführt und das Ergebnis lokal
abgelegt. Die App fragt danach nie wieder etwas ab – keine Last für den Betreiber, und alles
funktioniert offline. Die Koordinaten liegen dort in Web-Mercator vor und wurden nach
WGS84 umgerechnet; gespeichert sind sie base36-kodiert mit 8 Zeichen pro Punkt, wodurch die
Datei nur 127 KB groß ist.

**Kategorien.** Die Rohdaten kennen nur Layer-Nummern ohne Beschriftung. Die Zuordnung wurde
geografisch geprüft: Layer 2 liegt an bekannten Bergstandorten (Dobratsch, Gaisberg,
Sonnwendstein) → Rundfunk; Layer 0 in Ortszentren → Messpunkte; Layer 1 ist mit Abstand der
größte → Mobilfunk.

**Genauigkeit.** Der Betreiber weist ausdrücklich darauf hin, dass Standortadressen aus
rechtlichen Gründen nicht offengelegt werden und ein konkreter Standort anhand des Kartenpunkts
nicht exakt identifizierbar ist. Die Punkte sind also **bewusst näherungsweise**. Für die
Peilung heißt das: auf 3 km verursachen 50 m Lageabweichung rund 1° Richtungsfehler – als
Startwert ausreichend, die letzten Grad optimierst du über den SINR.

**Aktualisieren.** Ein- bis zweimal im Jahr genügt:

```bash
python tools/masten-aktualisieren.py
```

Danach die `CACHE`-Version in `sw.js` hochzählen, damit installierte Kopien die neue Datei laden.

**Nutzung.** Die Daten stammen vom Forum Mobilkommunikation und stehen nicht unter einer freien
Lizenz. Sie liegen hier für den **privaten Gebrauch** – nicht weitergeben, nicht veröffentlichen.
Frei nutzbar ist dagegen die Kartengrundlage: [basemap.at](https://basemap.at) ist amtlich und
steht unter CC BY 4.0 – dieselbe, die auch der Senderkataster verwendet.

**Warum keine Live-Einbindung.** Zwei technische Gründe: Die Schnittstelle setzt keinen
`Access-Control-Allow-Origin`-Header, ein Browser verweigert deshalb den direkten Zugriff aus
einer fremden Seite heraus. Und die Seite ist eine Single-Page-App, deren URL sich beim
Verschieben der Karte nicht ändert – es gibt also auch keinen Link der Form „zeige diese
Koordinate“. Der lokale Datenbestand umgeht beides.

## Auf dem PC benutzen

`index.html` doppelklicken. Fertig.

GPS und Kompass sind dabei nicht verfügbar (siehe unten) – die Richtung kannst du im
Abschnitt *Manuell eintragen* von Hand angeben.

## Auf dem Handy benutzen

### Variante A – ohne GPS/Kompass (schnell)

Die drei Dateien `index.html`, `manifest.json`, `sw.js` liegen in deinem OneDrive.
In der OneDrive-App auf dem Handy `index.html` öffnen. Reicht für Werte, Auswertung
und Verlauf.

### Variante B – mit GPS und Kompass (empfohlen)

Browser geben Standort und Magnetsensor **nur in einem sicheren Kontext** frei, also über
`https://` oder `localhost`. Beim Öffnen einer lokalen Datei (`file://`) blockieren sie beides –
die App zeigt in dem Fall einen Hinweis an und du kannst manuell eintragen.

Der einfachste Weg zu einer echten https-Adresse:

1. Ein kostenloses GitHub-Konto anlegen, ein Repository erstellen.
2. Die vier Dateien (`index.html`, `manifest.json`, `sw.js`, `icon-*.png`) hochladen.
3. Unter *Settings → Pages* die Quelle auf den Hauptbranch stellen.
4. Nach ein paar Minuten ist die App unter `https://<name>.github.io/<repo>/` erreichbar.

Dort im Handybrowser öffnen und über *Zum Startbildschirm hinzufügen* installieren – dann
läuft sie als eigenständige App im Vollbild und dank Service Worker auch **offline**,
was auf dem Dachboden ohne Empfang praktisch ist.

### Variante C – nur im Heimnetz testen

Im Projektordner:

```bash
python -m http.server 8123
```

Dann am Handy `http://<IP-des-PCs>:8123` aufrufen. Werte und Auswertung funktionieren,
GPS und Kompass jedoch nicht – reines `http://` gilt nicht als sicherer Kontext.

## Ablauf beim Ausrichten

1. Router an die geplante Position bringen, **2–3 Minuten warten**, bis sich die Zellwahl
   stabilisiert hat. Sofort abgelesene Werte sind wertlos.
2. Werte eintragen. Am Handy zusätzlich *Standort ermitteln* und *Kompass starten*:
   Handy flach und in Verlängerung der Antenne halten, dann *Richtung übernehmen*.
3. Auswerten und unter einem Namen speichern.
4. Antenne 10–15° weiterdrehen, wieder warten, wieder messen. Im Tab *Karte & Masten* sagt dir
   die App bei aktivem Mast direkt, um wie viel Grad und in welche Richtung du drehen musst;
   auf der Kompassrose erscheint zusätzlich ein roter Marker für die Sollrichtung – du drehst
   also einfach, bis Nadel und Marker übereinanderliegen.
5. Im Verlauf vergleichen. Die beste Position ist die mit dem **höchsten SINR** bei
   brauchbarem RSRP – nicht die mit dem stärksten RSRP.
6. An der Siegerposition einen echten Speedtest machen.

## Hinweise zum Kompass

- Manche Android-Geräte liefern nur eine *relative* Drehung ohne Nordbezug. Die App erkennt
  das und weist darauf hin – der Wert taugt dann zum Vergleich zweier Ausrichtungen,
  nicht als echte Himmelsrichtung.
- Magnete in Handyhüllen, Blechdächer und Dachrinnen verfälschen den Kompass um mehrere
  Grad. Im Zweifel ein paar Schritte weggehen und dort ablesen.
- Zum Kalibrieren das Handy flach halten und eine Acht in die Luft beschreiben.

## Dateien

| Datei | Zweck |
|---|---|
| `index.html` | die komplette App (UI, Bewertungslogik, Diagnose, Karte, Verlauf) |
| `masten.js` | 16.138 Senderstandorte, lokal – ohne die Datei bleibt die Karte leer |
| `tools/masten-aktualisieren.py` | erzeugt `masten.js` neu |
| `manifest.json` | macht die App auf dem Handy installierbar |
| `sw.js` | Service Worker für Offline-Betrieb |
| `icon-192.png`, `icon-512.png` | App-Icons |
| `.claude/launch.json` | lokaler Testserver |

## Karte offline

Der Service Worker legt betrachtete Kartenkacheln in einem eigenen Cache ab. Ein Gebiet, das du
einmal mit Internet angesehen hast, bleibt danach offline verfügbar – praktisch, wenn du am
Dachboden oder im Funkloch stehst. Sieh dir die Umgebung also vorher einmal zu Hause an.

## Grenzen

Die Schwellwerte orientieren sich an der 3GPP-Praxis und an gängigen Router-Bewertungen.
Sie sind Richtwerte für die Einrichtung, kein Ersatz für eine Messung mit kalibriertem
Equipment. Router mitteln ihre Anzeigen unterschiedlich stark – vergleiche daher nur
Messungen desselben Geräts miteinander.
