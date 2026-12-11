#!/usr/bin/env python3
"""
Benchmark de performance pour data-converter.
Mesure temps de conversion entre formats sur différentes tailles de données.
"""

import time
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from data_converter import parse, serialize, convert


def generate_csv_rows(n: int) -> str:
    rows = ["id,name,value,category,timestamp"]
    for i in range(n):
        rows.append(f"{i},item_{i},{i*1.5},cat_{i%10},2026-12-11T{i:02d}:00:00")
    return "\n".join(rows)


def bench(fn, iterations: int = 3):
    """Benchmark avec peu d'itérations pour formats lents."""
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        fn()
        times.append(time.perf_counter() - start)
    return sum(times) / len(times)


def format_time(t: float) -> str:
    if t < 0.001:
        return f"{t*1_000_000:.0f}µs"
    elif t < 1:
        return f"{t*1000:.1f}ms"
    else:
        return f"{t:.3f}s"


def run():
    print("=" * 60)
    print("DATACONVERTER BENCHMARKS (3 itérations)")
    print("=" * 60)
    
    sizes = [100, 1000]
    formats = ["csv", "json", "yaml", "xml", "toml", "jsonl", "msgpack"]
    
    results = {}
    
    for size in sizes:
        print(f"\n📊 {size:,} lignes")
        print("-" * 60)
        content = generate_csv_rows(size)
        data = parse(content, "csv")
        
        # Parse
        for fmt in formats:
            if fmt == "jsonl":
                continue
            src = content if fmt == "csv" else serialize(data, fmt)
            avg = bench(lambda: parse(src, fmt))
            results.setdefault(f"parse_{fmt}", {})[size] = avg
            print(f"  parse {fmt:6s}: {format_time(avg):>10s}")
        
        # Serialize
        for fmt in formats:
            avg = bench(lambda: serialize(data, fmt))
            results.setdefault(f"serialize_{fmt}", {})[size] = avg
            print(f"  ser.  {fmt:6s}: {format_time(avg):>10s}")
        
        # Convert CSV -> X
        for fmt in formats:
            if fmt == "csv":
                continue
            avg = bench(lambda: convert(content, "csv", fmt))
            results.setdefault(f"convert_csv_{fmt}", {})[size] = avg
            print(f"  csv->{fmt:6s}: {format_time(avg):>10s}")
    
    # Summary
    print("\n" + "=" * 60)
    print("RÉSUMÉ")
    print("=" * 60)
    print(f"{'Opération':<22s} {'100':>10s} {'1000':>10s}")
    print("-" * 60)
    
    for key, label in [
        ("parse_csv", "Parse CSV"),
        ("parse_json", "Parse JSON"),
        ("parse_yaml", "Parse YAML"),
        ("parse_xml", "Parse XML"),
        ("parse_toml", "Parse TOML"),
        ("serialize_json", "Serialize JSON"),
        ("serialize_yaml", "Serialize YAML"),
        ("serialize_xml", "Serialize XML"),
        ("serialize_toml", "Serialize TOML"),
        ("serialize_jsonl", "Serialize JSONL"),
        ("convert_csv_json", "CSV -> JSON"),
        ("convert_csv_yaml", "CSV -> YAML"),
        ("convert_csv_xml", "CSV -> XML"),
        ("convert_csv_toml", "CSV -> TOML"),
        ("convert_csv_jsonl", "CSV -> JSONL"),
    ]:
        if key in results:
            row = f"{label:<22s}"
            for size in sizes:
                if size in results[key]:
                    row += f" {format_time(results[key][size]):>10s}"
                else:
                    row += f" {'N/A':>10s}"
            print(row)
    
    Path(__file__).parent.joinpath("benchmark_results.json").write_text(json.dumps(results, indent=2))
    print("\n✅ Results saved to benchmark_results.json")


if __name__ == "__main__":
    run()
