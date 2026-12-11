#!/usr/bin/env python3
"""
Exemples pratiques d'utilisation de data-converter.
"""

from data_converter import (
    parse, serialize, convert, convert_file,
    parse_file, serialize_file, convert_stream,
    load_config, stream_csv, stream_jsonl
)
import json
import tempfile
from pathlib import Path


def exemple_basique():
    """Conversion simple entre formats."""
    print("=" * 50)
    print("EXEMPLE 1: Conversion basique")
    print("=" * 50)
    
    csv_data = "id,nom,age,ville\n1,Alice,30,Paris\n2,Bob,25,Lyon"
    
    # CSV -> JSON
    json_out = convert(csv_data, "csv", "json")
    print(f"CSV -> JSON:\n{json_out}")
    
    # CSV -> YAML
    yaml_out = convert(csv_data, "csv", "yaml")
    print(f"CSV -> YAML:\n{yaml_out}")
    
    # CSV -> MessagePack (binaire, ultra-rapide)
    msgpack_out = convert(csv_data, "csv", "msgpack")
    print(f"CSV -> MessagePack: {len(msgpack_out)} bytes (binaire)")
    
    # MessagePack -> JSON
    json_from_mp = convert(msgpack_out, "msgpack", "json")
    print(f"MessagePack -> JSON:\n{json_from_mp}")


def exemple_fichiers():
    """Conversion fichier vers fichier."""
    print("\n" + "=" * 50)
    print("EXEMPLE 2: Conversion fichiers")
    print("=" * 50)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        
        # Créer un CSV d'exemple
        csv_path = tmp / "donnees.csv"
        csv_path.write_text("produit,prix,stock\nPomme,1.50,100\nBanane,0.80,150\nOrange,2.00,80")
        
        # Convertir vers plusieurs formats
        for fmt in ["json", "yaml", "toml", "xml", "msgpack", "jsonl"]:
            out_path = tmp / f"donnees.{fmt}"
            convert_file(csv_path, out_path, "csv", fmt)
            size = out_path.stat().st_size
            print(f"  {fmt:8s}: {size:5d} bytes")


def exemple_streaming():
    """Streaming pour gros fichiers (mémoire constante)."""
    print("\n" + "=" * 50)
    print("EXEMPLE 3: Streaming gros fichiers")
    print("=" * 50)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        
        # Simuler un gros CSV (10000 lignes)
        gros_csv = tmp / "gros.csv"
        lines = ["id,valeur,categorie"]
        for i in range(10000):
            lines.append(f"{i},{i*1.5},cat_{i%5}")
        gros_csv.write_text("\n".join(lines))
        
        print(f"Fichier source: {gros_csv.stat().st_size:,} bytes")
        
        # Streaming CSV -> JSONL (mémoire constante)
        out_jsonl = tmp / "gros.jsonl"
        convert_stream(gros_csv, out_jsonl, "csv", "jsonl")
        print(f"JSONL sortie: {out_jsonl.stat().st_size:,} bytes")
        
        # Streaming CSV -> JSON (materialisé en mémoire)
        out_json = tmp / "gros.json"
        convert_stream(gros_csv, out_json, "csv", "json")
        print(f"JSON sortie:  {out_json.stat().st_size:,} bytes")
        
        # Vérifier: lire en streaming
        count = sum(1 for _ in stream_jsonl(out_jsonl))
        print(f"Lignes vérifiées en streaming: {count}")


def exemple_config():
    """Utilisation de fichier de configuration."""
    print("\n" + "=" * 50)
    print("EXEMPLE 4: Fichier de configuration")
    print("=" * 50)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        
        # Config YAML
        config_yaml = tmp / "conv.yaml"
        config_yaml.write_text("""
from_fmt: csv
to_fmt: json
delimiter: ","
indent: 2
""")
        
        # Données
        csv_path = tmp / "data.csv"
        csv_path.write_text("x,y\n1,2\n3,4")
        
        # Charger config et convertir
        cfg = load_config(config_yaml)
        print(f"Config chargée: {cfg}")
        
        out_path = tmp / "data.json"
        convert_file(csv_path, out_path, cfg["from_fmt"], cfg["to_fmt"], delimiter=cfg["delimiter"])
        print(f"Résultat: {out_path.read_text()}")


def exemple_batch():
    """Conversion en lot de plusieurs fichiers."""
    print("\n" + "=" * 50)
    print("EXEMPLE 5: Conversion batch")
    print("=" * 50)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        in_dir = tmp / "input"
        out_dir = tmp / "output"
        in_dir.mkdir()
        out_dir.mkdir()
        
        # Créer plusieurs CSV
        for i in range(3):
            (in_dir / f"fichier{i}.csv").write_text(f"id,val\n{i},10\n{i+1},20")
        
        # Batch conversion via CLI simulation
        import subprocess
        result = subprocess.run([
            "data-converter", "-f", "csv", "-t", "json",
            "--batch", "--out-dir", str(out_dir),
            str(in_dir / "*.csv")
        ], capture_output=True, text=True, cwd="/home/overlord/autonome/projets/data-converter")
        
        print(result.stdout)
        if result.stderr:
            print("Erreurs:", result.stderr)
        
        for f in out_dir.glob("*.json"):
            print(f"  {f.name}: {f.read_text().strip()}")


def exemple_performance():
    """Démonstration des performances."""
    print("\n" + "=" * 50)
    print("EXEMPLE 5: Comparatif performance")
    print("=" * 50)
    
    import time
    
    # Données test 1000 lignes
    data = [{"id": i, "name": f"item_{i}", "value": i * 1.5, "cat": f"cat_{i%10}"} for i in range(1000)]
    json_str = serialize(data, "json")
    
    formats = ["json", "msgpack", "yaml", "xml", "toml"]
    
    print("Sérialisation 1000 objets:")
    for fmt in formats:
        start = time.perf_counter()
        for _ in range(10):
            serialize(data, fmt)
        elapsed = (time.perf_counter() - start) / 10 * 1000
        print(f"  {fmt:8s}: {elapsed:7.2f} ms")
    
    print("\nParsing 1000 objets:")
    for fmt in formats:
        content = serialize(data, fmt)
        start = time.perf_counter()
        for _ in range(10):
            parse(content, fmt)
        elapsed = (time.perf_counter() - start) / 10 * 1000
        print(f"  {fmt:8s}: {elapsed:7.2f} ms")


if __name__ == "__main__":
    exemple_basique()
    exemple_fichiers()
    exemple_streaming()
    exemple_config()
    # exemple_batch()  # nécessite le CLI installé
    exemple_performance()
    print("\n✅ Tous les exemples exécutés avec succès!")
