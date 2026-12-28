# Kartenpakete für Slopscanner

Baut aus OpenStreetMap-Daten je Gebiet ein ZIP mit Ortsnamen und Wanderwegen. Damit findet die App eine Route auf einer fotografierten Wanderkarte ohne Netz. Jedes Paket reicht 15 km in seine Nachbarn hinein, damit auch Karten an der Grenze ganz darin liegen.

Einmal im Monat erscheinen alle Pakete als Release: Schweiz, Österreich, Belgien, Niederlande, Luxemburg und jedes deutsche Bundesland einzeln. Die Gebiete stehen in [areas.txt](areas.txt). Jedes heißt wie seine Kennung bei [Geofabrik](https://download.geofabrik.de/index-v1.json).

## Monatlicher Lauf

Die Pakete baut ein Mac, nicht GitHub. Geofabrik sperrt Adressen, über die sehr viel geladen wird, und die von GitHub teilen sich viele Projekte. Deshalb braucht der Lauf eine eigene Adresse.

```sh
brew install gh osmium-tool
gh auth login
./schedule.sh
```

[schedule.sh](schedule.sh) startet jeden Mittag [release.sh](release.sh). Gibt es für den Monat schon ein Release, endet es sofort. Nach einem Fehler oder einem Tag ohne Strom versucht es der nächste Tag wieder. Schlägt ein Lauf fehl, erscheint eine Mitteilung, Einzelheiten stehen in `~/Library/Logs/slopscanner-maps.log`.

Der erste Lauf lädt gut 13 GB nach `~/Library/Application Support/slopscanner-maps`. Danach holt [download.sh](download.sh) nur noch die Änderungen, etwa 0,5 GB im Monat. Der Ordner muss deshalb liegen bleiben. So [wünscht es sich Geofabrik](https://blog.geofabrik.de/index.php/2025/09/10/download-responsibly/).

## Ein einzelnes Paket bauen

Nötig sind [osmium-tool](https://osmcode.org/osmium-tool/), jq, Python und etwa 4 GB Speicher, für große Gebiete mehr.

```sh
pip install -r requirements.txt
python -m unittest
./download.sh extracts sources
./package.sh sources saarland saarland.zip
```

`download.sh` übernimmt aus jedem Auszug in [sources.txt](sources.txt) nur, was die Pakete brauchen. [areas.py](areas.py) wählt aus, welche davon ein Gebiet berühren, [package.sh](package.sh) schneidet es zu, [build.py](build.py) schreibt das Paket. Dort steht auch, wie es aufgebaut ist.

Kommt ein Gebiet dazu, müssen in `sources.txt` auch alle seine Nachbarn stehen. Sonst fehlt dort der Streifen.

## Lizenz der Daten

© [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright). Die Pakete stehen unter der [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
