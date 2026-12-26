# Kartenpakete für Slopscanner

Baut aus OpenStreetMap-Daten je Gebiet ein ZIP mit Ortsnamen und Wanderwegen. Damit findet die App eine Route auf einer fotografierten Wanderkarte ohne Netz. Jedes Paket reicht 15 km in seine Nachbarn hinein, damit auch Karten an der Grenze ganz darin liegen.

GitHub Actions baut am dritten Tag jedes Monats alle Pakete und veröffentlicht sie als Release: Schweiz, Österreich, Belgien, Niederlande, Luxemburg und jedes deutsche Bundesland einzeln. Die Gebiete stehen in [packages.yml](.github/workflows/packages.yml). Jedes heißt wie seine Kennung bei [Geofabrik](https://download.geofabrik.de/index-v1.json).

## Selbst bauen

Nötig sind [osmium-tool](https://osmcode.org/osmium-tool/), jq, Python und etwa 4 GB Speicher, für große Gebiete mehr. `download.sh` lädt gut 13 GB.

```sh
pip install -r requirements.txt
python -m unittest
./download.sh sources
./package.sh sources saarland saarland.zip
```

[download.sh](download.sh) lädt jeden Auszug aus [sources.txt](sources.txt) genau einmal, denn Geofabrik [bittet darum](https://blog.geofabrik.de/index.php/2025/09/10/download-responsibly/), dieselbe Datei nicht mehrfach zu laden. [areas.py](areas.py) wählt aus, was ein Gebiet davon braucht, [package.sh](package.sh) schneidet es zu, [build.py](build.py) schreibt das Paket. Dort steht auch, wie es aufgebaut ist.

Kommt ein Gebiet dazu, müssen in `sources.txt` auch alle seine Nachbarn stehen. Sonst fehlt dort der Streifen.

## Lizenz der Daten

© [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright). Die Pakete stehen unter der [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
