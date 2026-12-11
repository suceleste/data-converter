#!/usr/bin/env python3
"""
Convertisseur universel de formats de données (CSV↔JSON↔YAML↔XML↔TOML)
Core engine: parse/serialize tous formats + tests unitaires
"""

import csv
import json
import sys
from io import StringIO
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Union

try:
    import yaml
    # Try to use libyaml C loader for speed
    try:
        from yaml import CLoader as YAMLLoader, CDumper as YAMLDumper
        HAS_LIBYAML = True
    except ImportError:
        from yaml import Loader as YAMLLoader, Dumper as YAMLDumper
        HAS_LIBYAML = False
except ImportError:
    yaml = None
    HAS_LIBYAML = False

try:
    import xmltodict
except ImportError:
    xmltodict = None

try:
    from lxml import etree
    HAS_LXML = True
except ImportError:
    HAS_LXML = False

try:
    import tomllib
except ImportError:
    tomllib = None

try:
    import tomli_w
except ImportError:
    tomli_w = None

try:
    import msgpack
    HAS_MSGPACK = True
except ImportError:
    msgpack = None
    HAS_MSGPACK = False


# ============================================================
# FORMAT DETECTION
# ============================================================

FORMAT_EXTENSIONS = {
    "csv": [".csv"],
    "json": [".json"],
    "yaml": [".yaml", ".yml"],
    "xml": [".xml"],
    "toml": [".toml"],
    "msgpack": [".msgpack", ".mpack"],
}

def detect_format(path: Union[str, Path]) -> str:
    """Détecte le format depuis l'extension du fichier."""
    ext = Path(path).suffix.lower()
    for fmt, exts in FORMAT_EXTENSIONS.items():
        if ext in exts:
            return fmt
    raise ValueError(f"Format non reconnu pour l'extension: {ext}")


# ============================================================
# PARSERS (format -> Python object)
# ============================================================

def parse_csv(content: str, **kwargs) -> List[Dict[str, Any]]:
    """Parse CSV -> liste de dicts."""
    delimiter = kwargs.get("delimiter", ",")
    reader = csv.DictReader(StringIO(content), delimiter=delimiter)
    return list(reader)


def parse_json(content: str, **kwargs) -> Any:
    """Parse JSON -> objet Python."""
    return json.loads(content)


def parse_yaml(content: str, **kwargs) -> Any:
    """Parse YAML -> objet Python (utilise libyaml C si dispo)."""
    if yaml is None:
        raise ImportError("PyYAML non installé")
    loader = YAMLLoader if HAS_LIBYAML else yaml.SafeLoader
    return yaml.load(content, Loader=loader)


def parse_xml(content: str, **kwargs) -> Any:
    """Parse XML -> dict (via xmltodict ou lxml)."""
    if HAS_LXML:
        # Parse avec lxml, retourner structure compatible xmltodict
        root = etree.fromstring(content.encode('utf-8'))
        return _lxml_to_dict(root)
    if xmltodict is None:
        raise ImportError("xmltodict non installé")
    return xmltodict.parse(content)


def _lxml_to_dict(element):
    """Convertit lxml element -> dict compatible xmltodict."""
    result = {}
    if element.attrib:
        result['@attributes'] = element.attrib
    if element.text and element.text.strip():
        if len(element) == 0:
            return element.text.strip()
        result['#text'] = element.text.strip()
    for child in element:
        child_data = _lxml_to_dict(child)
        tag = child.tag
        # Si child_data est un dict avec une seule clé = tag, on "déplie"
        if isinstance(child_data, dict) and len(child_data) == 1 and tag in child_data:
            child_data = child_data[tag]
        if tag in result:
            if not isinstance(result[tag], list):
                result[tag] = [result[tag]]
            result[tag].append(child_data)
        else:
            result[tag] = child_data
    return {element.tag: result}


def parse_toml(content: str, **kwargs) -> Any:
    """Parse TOML -> dict."""
    if tomllib is None:
        raise ImportError("tomllib non disponible (Python 3.11+)")
    return tomllib.loads(content)


def parse_msgpack(content: bytes, **kwargs) -> Any:
    """Parse MessagePack -> objet Python."""
    if not HAS_MSGPACK:
        raise ImportError("msgpack non installé")
    return msgpack.unpackb(content, raw=False)


PARSERS = {
    "csv": parse_csv,
    "json": parse_json,
    "yaml": parse_yaml,
    "xml": parse_xml,
    "toml": parse_toml,
    "msgpack": parse_msgpack,
}


def parse(content: str, fmt: str, **kwargs) -> Any:
    """Parse contenu selon format -> objet Python."""
    if fmt not in PARSERS:
        raise ValueError(f"Format non supporté: {fmt}")
    return PARSERS[fmt](content, **kwargs)


def parse_file(path: Union[str, Path], fmt: Optional[str] = None, **kwargs) -> Any:
    """Parse fichier -> objet Python."""
    path = Path(path)
    if fmt is None:
        fmt = detect_format(path)
    if fmt == "msgpack":
        content = path.read_bytes()
    else:
        content = path.read_text(encoding="utf-8")
    return parse(content, fmt, **kwargs)


# ============================================================
# STREAMING PARSERS (pour gros fichiers)
# ============================================================

def stream_csv(file_path: Union[str, Path], **kwargs) -> Generator[Dict[str, Any], None, None]:
    """Stream CSV ligne par ligne -> générateur de dicts (mémoire constante)."""
    delimiter = kwargs.get("delimiter", ",")
    with open(file_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        for row in reader:
            yield row


def stream_jsonl(file_path: Union[str, Path], **kwargs) -> Generator[Any, None, None]:
    """Stream JSON Lines (un JSON par ligne) -> générateur."""
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


STREAM_PARSERS = {
    "csv": stream_csv,
    "jsonl": stream_jsonl,
}


# ============================================================
# SERIALIZERS (Python object -> format)
# ============================================================

def serialize_csv(data: Any, **kwargs) -> str:
    """Sérialise liste de dicts -> CSV. Accepte aussi dict avec clé unique contenant liste."""
    if isinstance(data, dict) and len(data) == 1:
        val = next(iter(data.values()))
        if isinstance(val, list):
            data = val
    if not data or not isinstance(data, list):
        return ""
    output = StringIO()
    fieldnames = list(data[0].keys()) if data else []
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(data)
    return output.getvalue()


def serialize_json(data: Any, **kwargs) -> str:
    """Sérialise objet Python -> JSON."""
    indent = kwargs.get("indent", 2)
    return json.dumps(data, indent=indent, ensure_ascii=False)


def serialize_yaml(data: Any, **kwargs) -> str:
    """Sérialise objet Python -> YAML (utilise libyaml C si dispo)."""
    if yaml is None:
        raise ImportError("PyYAML non installé")
    dumper = YAMLDumper if HAS_LIBYAML else yaml.SafeDumper
    return yaml.dump(data, allow_unicode=True, sort_keys=False, Dumper=dumper)


def serialize_xml(data: Any, **kwargs) -> str:
    """Sérialise objet Python -> XML (via lxml si dispo, sinon xmltodict)."""
    root_key = kwargs.get("root", "root")
    if isinstance(data, list):
        data = {"row": data}
    elif not isinstance(data, dict):
        data = {"value": data}
    
    if HAS_LXML:
        root = etree.Element(root_key)
        _dict_to_lxml(data, root)
        return etree.tostring(root, pretty_print=True, encoding='unicode')
    
    if xmltodict is None:
        raise ImportError("xmltodict non installé")
    return xmltodict.unparse({root_key: data}, pretty=True)


def _dict_to_lxml(data: dict, parent):
    """Convertit dict -> lxml elements."""
    for key, value in data.items():
        if key == '@attributes':
            for attr_key, attr_val in value.items():
                parent.set(attr_key, str(attr_val))
        elif key == '#text':
            parent.text = str(value)
        elif isinstance(value, list):
            for item in value:
                child = etree.SubElement(parent, key)
                _dict_to_lxml(item if isinstance(item, dict) else {key: item}, child)
        elif isinstance(value, dict):
            child = etree.SubElement(parent, key)
            _dict_to_lxml(value, child)
        else:
            child = etree.SubElement(parent, key)
            child.text = str(value)


def serialize_toml(data: Any, **kwargs) -> str:
    """Sérialise objet Python -> TOML."""
    if tomli_w is None:
        raise ImportError("tomli_w non installé")
    if isinstance(data, list):
        data = {"row": data}
    elif not isinstance(data, dict):
        data = {"value": data}
    return tomli_w.dumps(data)


def serialize_msgpack(data: Any, **kwargs) -> bytes:
    """Sérialise objet Python -> MessagePack (bytes)."""
    if not HAS_MSGPACK:
        raise ImportError("msgpack non installé")
    return msgpack.packb(data, use_bin_type=True)


def serialize_jsonl(data: Any, **kwargs) -> str:
    """Sérialise liste de dicts -> JSON Lines."""
    lines = []
    if isinstance(data, dict) and len(data) == 1:
        val = next(iter(data.values()))
        if isinstance(val, list):
            data = val
    if not isinstance(data, list):
        data = [data]
    for item in data:
        lines.append(json.dumps(item, ensure_ascii=False))
    return "\n".join(lines) + "\n"


SERIALIZERS = {
    "csv": serialize_csv,
    "json": serialize_json,
    "yaml": serialize_yaml,
    "xml": serialize_xml,
    "toml": serialize_toml,
    "jsonl": serialize_jsonl,
    "msgpack": serialize_msgpack,
}


def serialize(data: Any, fmt: str, **kwargs) -> str:
    """Sérialise objet Python -> format."""
    if fmt not in SERIALIZERS:
        raise ValueError(f"Format non supporté: {fmt}")
    return SERIALIZERS[fmt](data, **kwargs)


def serialize_file(data: Any, path: Union[str, Path], fmt: Optional[str] = None, **kwargs) -> None:
    """Sérialise objet Python -> fichier."""
    path = Path(path)
    if fmt is None:
        fmt = detect_format(path)
    content = serialize(data, fmt, **kwargs)
    if fmt == "msgpack":
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")


def serialize_stream(rows: Generator, fmt: str, output_path: Union[str, Path], **kwargs) -> None:
    """Sérialise un générateur de lignes vers fichier (streaming)."""
    output_path = Path(output_path)
    if fmt == "csv":
        first = True
        with open(output_path, "w", encoding="utf-8", newline="") as f:
            writer = None
            for row in rows:
                if first:
                    fieldnames = list(row.keys())
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    first = False
                writer.writerow(row)
    elif fmt == "jsonl":
        with open(output_path, "w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    else:
        # Pour les autres formats, on materialise (non streaming natif)
        data = list(rows)
        serialize_file(data, output_path, fmt, **kwargs)


# ============================================================
# CONFIG FILE SUPPORT
# ============================================================

def load_config(config_path: Union[str, Path]) -> Dict[str, Any]:
    """Charge un fichier de config YAML/JSON/TOML."""
    path = Path(config_path)
    fmt = detect_format(path)
    return parse_file(path, fmt)


# ============================================================
# HIGH-LEVEL CONVERT
# ============================================================

def convert(content: str, from_fmt: str, to_fmt: str, **kwargs) -> str:
    """Convertit contenu d'un format vers un autre."""
    data = parse(content, from_fmt, **kwargs)
    return serialize(data, to_fmt, **kwargs)


def convert_file(
    input_path: Union[str, Path],
    output_path: Union[str, Path],
    from_fmt: Optional[str] = None,
    to_fmt: Optional[str] = None,
    **kwargs
) -> None:
    """Convertit fichier d'un format vers un autre."""
    data = parse_file(input_path, from_fmt, **kwargs)
    serialize_file(data, output_path, to_fmt, **kwargs)


def convert_stream(
    input_path: Union[str, Path],
    output_path: Union[str, Path],
    from_fmt: str,
    to_fmt: str,
    **kwargs
) -> None:
    """Convertit en streaming (mémoire constante) pour gros fichiers CSV/JSONL."""
    if from_fmt not in STREAM_PARSERS:
        raise ValueError(f"Streaming non supporté pour format source: {from_fmt}")
    stream = STREAM_PARSERS[from_fmt](input_path, **kwargs)
    serialize_stream(stream, to_fmt, output_path, **kwargs)


# ============================================================
# SCHEMA VALIDATION (optionnel)
# ============================================================

def validate_schema(data: Any, schema_path: Union[str, Path]) -> bool:
    """Valide les données contre un schéma JSON (basique)."""
    try:
        import jsonschema
    except ImportError:
        raise ImportError("jsonschema non installé (optionnel: pip install jsonschema)")
    schema = parse_file(schema_path, "json")
    jsonschema.validate(instance=data, schema=schema)
    return True


# ============================================================
# CLI
# ============================================================

def build_cli_parser():
    """Construit le parser d'arguments CLI."""
    import argparse
    parser = argparse.ArgumentParser(
        prog="data-converter",
        description="Convertisseur universel CSV↔JSON↔YAML↔XML↔TOML (+ streaming CSV/JSONL)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  data-converter -f csv -t json input.csv -o output.json
  cat data.csv | data-converter -f csv -t yaml > data.yaml
  data-converter -f json -t csv *.json --batch --out-dir ./converted/
  data-converter -f yaml -t json config.yaml --schema schema.json
  data-converter -f csv -t json huge.csv --stream -o out.json
  data-converter --config conversion.yaml
        """
    )
    parser.add_argument("-f", "--from", dest="from_fmt", choices=list(PARSERS.keys()) + ["jsonl"],
                        help="Format source (auto-détecté si omis)")
    parser.add_argument("-t", "--to", dest="to_fmt", choices=list(SERIALIZERS.keys()),
                        help="Format cible (requis sauf avec --config)")
    parser.add_argument("inputs", nargs="*", help="Fichiers d'entrée (stdin si omis)")
    parser.add_argument("-o", "--output", help="Fichier de sortie (stdout si omis)")
    parser.add_argument("--batch", action="store_true",
                        help="Mode batch: convertir tous les inputs vers out-dir")
    parser.add_argument("--out-dir", default=".", help="Dossier de sortie pour --batch")
    parser.add_argument("--schema", help="Fichier schéma JSON pour validation (optionnel)")
    parser.add_argument("--config", help="Fichier de config YAML/JSON/TOML (remplace options CLI)")
    parser.add_argument("--stream", action="store_true",
                        help="Mode streaming pour gros fichiers (CSV/JSONL seulement)")
    parser.add_argument("--delimiter", default=",", help="Délimiteur CSV (défaut: ',')")
    parser.add_argument("--indent", type=int, default=2, help="Indentation JSON/YAML (défaut: 2)")
    parser.add_argument("--root", default="root", help="Nom racine XML/TOML (défaut: 'root')")
    parser.add_argument("-v", "--version", action="version", version="data-converter 1.0.0")
    return parser


def cli_main(args=None):
    """Point d'entrée CLI."""
    import sys
    parser = build_cli_parser()
    ns = parser.parse_args(args)

    # Config file override
    if ns.config:
        cfg = load_config(ns.config)
        for k, v in cfg.items():
            if hasattr(ns, k) and getattr(ns, k) is None:
                setattr(ns, k, v)

    # Streaming mode
    if ns.stream:
        if not ns.inputs or len(ns.inputs) != 1:
            print("Mode streaming: un seul fichier d'entrée requis", file=sys.stderr)
            return 1
        if not ns.output:
            print("Mode streaming: --output requis", file=sys.stderr)
            return 1
        in_path = Path(ns.inputs[0])
        from_fmt = ns.from_fmt or detect_format(in_path)
        try:
            convert_stream(in_path, ns.output, from_fmt, ns.to_fmt,
                           delimiter=ns.delimiter, indent=ns.indent, root=ns.root)
            print(f"✓ Streaming {in_path} → {ns.output}")
            return 0
        except Exception as e:
            print(f"Erreur streaming: {e}", file=sys.stderr)
            return 1

    # Lecture entrée(s)
    if ns.inputs:
        if ns.batch:
            out_dir = Path(ns.out_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            for inp in ns.inputs:
                in_path = Path(inp)
                if not in_path.exists():
                    print(f"Fichier introuvable: {inp}", file=sys.stderr)
                    continue
                from_fmt = ns.from_fmt or detect_format(in_path)
                out_name = in_path.stem + "." + ns.to_fmt
                out_path = out_dir / out_name
                try:
                    convert_file(in_path, out_path, from_fmt, ns.to_fmt,
                                 delimiter=ns.delimiter, indent=ns.indent, root=ns.root)
                    print(f"✓ {inp} → {out_path}")
                except Exception as e:
                    print(f"✗ {inp}: {e}", file=sys.stderr)
            return 0
        else:
            in_path = Path(ns.inputs[0])
            from_fmt = ns.from_fmt or detect_format(in_path)
            try:
                data = parse_file(in_path, from_fmt, delimiter=ns.delimiter)
                if ns.schema:
                    validate_schema(data, ns.schema)
                out_content = serialize(data, ns.to_fmt, indent=ns.indent, root=ns.root)
            except Exception as e:
                print(f"Erreur: {e}", file=sys.stderr)
                return 1
    else:
        content = sys.stdin.read()
        if not content.strip():
            parser.print_help()
            return 1
        from_fmt = ns.from_fmt or "json"
        try:
            data = parse(content, from_fmt, delimiter=ns.delimiter)
            if ns.schema:
                validate_schema(data, ns.schema)
            out_content = serialize(data, ns.to_fmt, indent=ns.indent, root=ns.root)
        except Exception as e:
            print(f"Erreur: {e}", file=sys.stderr)
            return 1

    if ns.output:
        out_path = Path(ns.output)
        if ns.to_fmt == "msgpack":
            out_path.write_bytes(out_content)
        else:
            out_path.write_text(out_content, encoding="utf-8")
    else:
        if ns.to_fmt == "msgpack":
            sys.stdout.buffer.write(out_content)
        else:
            print(out_content)
    return 0


if __name__ == "__main__":
    sys.exit(cli_main())
