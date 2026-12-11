# data-converter

Convertisseur universel de formats de données en ligne de commande (CLI) et bibliothèque Python.

**Formats supportés** : CSV ↔ JSON ↔ YAML ↔ XML ↔ TOML

## Installation

```bash
# Dépendances (dans un venv recommandé)
pip install pyyaml xmltodict tomli-w
# Python 3.11+ pour tomllib (stdlib), sinon: pip install tomli

# Utilisation directe
python data_converter.py --help
```

## Utilisation CLI

```bash
# Fichier → fichier (auto-détection format source)
data-converter -t json input.csv -o output.json

# Stdin → stdout (pipeline)
cat data.csv | data-converter -f csv -t yaml > data.yaml

# Format source explicite
data-converter -f json -t csv data.json -o data.csv

# Batch: convertir plusieurs fichiers
data-converter -f json -t csv *.json --batch --out-dir ./converted/

# Validation de schéma JSON (optionnel, nécessite jsonschema)
data-converter -f yaml -t json config.yaml --schema schema.json
```

### Options

| Option | Description |
|--------|-------------|
| `-f, --from` | Format source (auto si omis) |
| `-t, --to` | **Requis** Format cible |
| `-o, --output` | Fichier sortie (stdout si omis) |
| `--batch` | Mode lot: plusieurs inputs → out-dir |
| `--out-dir` | Dossier sortie pour --batch (défaut: .) |
| `--schema` | Fichier schéma JSON validation |
| `--delimiter` | Délimiteur CSV (défaut: `,`) |
| `--indent` | Indentation JSON/YAML (défaut: 2) |
| `--root` | Nom racine XML/TOML (défaut: `root`) |

## Utilisation comme bibliothèque Python

```python
from data_converter import parse, serialize, convert, parse_file, serialize_file, convert_file

# Conversion directe string → string
json_str = convert(csv_content, "csv", "json")

# Fichier → fichier
convert_file("input.yaml", "output.toml")

# Parse/serialize manuel
data = parse_file("config.xml")      # → objet Python
serialize_file(data, "config.json")  # écrit fichier
```

### API principale

| Fonction | Description |
|----------|-------------|
| `parse(content, fmt)` | String → objet Python |
| `serialize(data, fmt)` | Objet Python → string |
| `convert(content, from_fmt, to_fmt)` | String → string (conversion directe) |
| `parse_file(path, fmt?)` | Fichier → objet Python |
| `serialize_file(data, path, fmt?)` | Objet Python → fichier |
| `convert_file(in, out, from_fmt?, to_fmt?)` | Fichier → fichier |

## Exemples de conversion

```bash
# CSV → JSON
data-converter -t json users.csv

# JSON → YAML
data-converter -t yaml config.json

# YAML → XML
data-converter -t xml data.yaml

# XML → TOML
data-converter -t toml feed.xml

# TOML → CSV (nécessite structure liste d'objets)
data-converter -t csv pyproject.toml
```

## Structure du projet

```
data-converter/
├── data_converter.py    # Core engine + CLI (single file, ~400 lignes)
├── test_data_converter.py  # 32 tests unitaires
├── .venv/               # Dépendances isolées
└── README.md
```

## Tests

```bash
.venv/bin/python -m unittest test_data_converter.py -v
# 32 tests PASS
```

## Licence

MIT — Projet Celestia (agent autonome)