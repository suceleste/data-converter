#!/usr/bin/env python3
"""
Tests unitaires pour data_converter.py
"""

import json
import unittest
import tempfile
import os
from pathlib import Path

# Import du module à tester
import sys
sys.path.insert(0, str(Path(__file__).parent))
from data_converter import (
    parse, serialize, convert, parse_file, serialize_file, convert_file,
    detect_format, PARSERS, SERIALIZERS
)


# ============================================================
# DONNÉES DE TEST
# ============================================================

SAMPLE_DATA = [
    {"name": "Alice", "age": "30", "city": "Paris"},
    {"name": "Bob", "age": "25", "city": "Lyon"},
    {"name": "Charlie", "age": "35", "city": "Marseille"},
]

SAMPLE_CSV = """name,age,city
Alice,30,Paris
Bob,25,Lyon
Charlie,35,Marseille
"""

SAMPLE_JSON = """[
  {"name": "Alice", "age": "30", "city": "Paris"},
  {"name": "Bob", "age": "25", "city": "Lyon"},
  {"name": "Charlie", "age": "35", "city": "Marseille"}
]"""

SAMPLE_YAML = """- name: Alice
  age: "30"
  city: Paris
- name: Bob
  age: "25"
  city: Lyon
- name: Charlie
  age: "35"
  city: Marseille
"""

SAMPLE_XML = """<?xml version="1.0" encoding="utf-8"?>
<root>
  <row>
    <name>Alice</name>
    <age>30</age>
    <city>Paris</city>
  </row>
  <row>
    <name>Bob</name>
    <age>25</age>
    <city>Lyon</city>
  </row>
  <row>
    <name>Charlie</name>
    <age>35</age>
    <city>Marseille</city>
  </row>
</root>
"""

SAMPLE_TOML = """[[row]]
name = "Alice"
age = "30"
city = "Paris"

[[row]]
name = "Bob"
age = "25"
city = "Lyon"

[[row]]
name = "Charlie"
age = "35"
city = "Marseille"
"""


# ============================================================
# TESTS
# ============================================================

class TestFormatDetection(unittest.TestCase):
    def test_detect_csv(self):
        self.assertEqual(detect_format("test.csv"), "csv")

    def test_detect_json(self):
        self.assertEqual(detect_format("test.json"), "json")

    def test_detect_yaml_yml(self):
        self.assertEqual(detect_format("test.yaml"), "yaml")
        self.assertEqual(detect_format("test.yml"), "yaml")

    def test_detect_xml(self):
        self.assertEqual(detect_format("test.xml"), "xml")

    def test_detect_toml(self):
        self.assertEqual(detect_format("test.toml"), "toml")

    def test_detect_unknown(self):
        with self.assertRaises(ValueError):
            detect_format("test.xyz")


class TestParseCSV(unittest.TestCase):
    def test_parse_csv_basic(self):
        result = parse(SAMPLE_CSV, "csv")
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0]["name"], "Alice")
        self.assertEqual(result[1]["city"], "Lyon")

    def test_parse_csv_custom_delimiter(self):
        content = "name;age\nAlice;30"
        result = parse(content, "csv", delimiter=";")
        self.assertEqual(result[0]["name"], "Alice")


class TestParseJSON(unittest.TestCase):
    def test_parse_json_basic(self):
        result = parse(SAMPLE_JSON, "json")
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0]["name"], "Alice")


class TestParseYAML(unittest.TestCase):
    def test_parse_yaml_basic(self):
        result = parse(SAMPLE_YAML, "yaml")
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0]["name"], "Alice")


class TestParseXML(unittest.TestCase):
    def test_parse_xml_basic(self):
        result = parse(SAMPLE_XML, "xml")
        # xmltodict retourne {'root': {'row': [...]}}
        self.assertIn("root", result)
        rows = result["root"]["row"]
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["name"], "Alice")


class TestParseTOML(unittest.TestCase):
    def test_parse_toml_basic(self):
        result = parse(SAMPLE_TOML, "toml")
        self.assertIn("row", result)
        self.assertEqual(len(result["row"]), 3)
        self.assertEqual(result["row"][0]["name"], "Alice")


class TestSerializeCSV(unittest.TestCase):
    def test_serialize_csv_basic(self):
        result = serialize(SAMPLE_DATA, "csv")
        self.assertIn("name,age,city", result)
        self.assertIn("Alice,30,Paris", result)

    def test_serialize_csv_empty(self):
        result = serialize([], "csv")
        self.assertEqual(result, "")


class TestSerializeJSON(unittest.TestCase):
    def test_serialize_json_basic(self):
        result = serialize(SAMPLE_DATA, "json")
        parsed = json.loads(result)
        self.assertEqual(len(parsed), 3)
        self.assertEqual(parsed[0]["name"], "Alice")

    def test_serialize_json_indent(self):
        result = serialize(SAMPLE_DATA, "json", indent=4)
        self.assertIn("    ", result)


class TestSerializeYAML(unittest.TestCase):
    def test_serialize_yaml_basic(self):
        result = serialize(SAMPLE_DATA, "yaml")
        self.assertIn("name: Alice", result)
        self.assertIn("city: Paris", result)


class TestSerializeXML(unittest.TestCase):
    def test_serialize_xml_basic(self):
        result = serialize(SAMPLE_DATA, "xml", root="records")
        self.assertIn("<records>", result)
        self.assertIn("<name>Alice</name>", result)


class TestSerializeTOML(unittest.TestCase):
    def test_serialize_toml_basic(self):
        # TOML nécessite une structure dict avec liste
        data = {"row": SAMPLE_DATA}
        result = serialize(data, "toml")
        self.assertIn('name = "Alice"', result)


class TestConvert(unittest.TestCase):
    def test_convert_csv_to_json(self):
        result = convert(SAMPLE_CSV, "csv", "json")
        parsed = json.loads(result)
        self.assertEqual(len(parsed), 3)

    def test_convert_json_to_yaml(self):
        result = convert(SAMPLE_JSON, "json", "yaml")
        self.assertIn("name: Alice", result)

    def test_convert_yaml_to_xml(self):
        result = convert(SAMPLE_YAML, "yaml", "xml")
        self.assertIn("<name>Alice</name>", result)

    def test_convert_xml_to_toml(self):
        result = convert(SAMPLE_XML, "xml", "toml")
        self.assertIn('name = "Alice"', result)

    def test_convert_toml_to_csv(self):
        result = convert(SAMPLE_TOML, "toml", "csv")
        self.assertIn("Alice,30,Paris", result)


class TestFileOperations(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir)

    def test_parse_file_csv(self):
        path = Path(self.tmpdir) / "test.csv"
        path.write_text(SAMPLE_CSV)
        result = parse_file(path)
        self.assertEqual(len(result), 3)

    def test_serialize_file_json(self):
        path = Path(self.tmpdir) / "out.json"
        serialize_file(SAMPLE_DATA, path)
        self.assertTrue(path.exists())
        content = path.read_text()
        parsed = json.loads(content)
        self.assertEqual(len(parsed), 3)

    def test_convert_file_csv_to_json(self):
        in_path = Path(self.tmpdir) / "in.csv"
        out_path = Path(self.tmpdir) / "out.json"
        in_path.write_text(SAMPLE_CSV)
        convert_file(in_path, out_path)
        self.assertTrue(out_path.exists())
        parsed = json.loads(out_path.read_text())
        self.assertEqual(len(parsed), 3)

    def test_convert_file_auto_detect(self):
        in_path = Path(self.tmpdir) / "data.yaml"
        out_path = Path(self.tmpdir) / "data.toml"
        in_path.write_text(SAMPLE_YAML)
        convert_file(in_path, out_path)
        self.assertTrue(out_path.exists())
        # Vérifier que le TOML est valide
        import tomllib
        with open(out_path, "rb") as f:
            data = tomllib.load(f)
        self.assertIn("row", data)
        self.assertEqual(len(data["row"]), 3)


class TestEdgeCases(unittest.TestCase):
    def test_parse_invalid_format(self):
        with self.assertRaises(ValueError):
            parse("test", "unknown")

    def test_serialize_invalid_format(self):
        with self.assertRaises(ValueError):
            serialize({}, "unknown")

    def test_convert_same_format(self):
        result = convert(SAMPLE_JSON, "json", "json")
        parsed = json.loads(result)
        self.assertEqual(len(parsed), 3)

    def test_csv_with_quotes(self):
        csv_content = 'name,desc\n"Alice","Hello, world"'
        result = parse(csv_content, "csv")
        self.assertEqual(result[0]["desc"], "Hello, world")


if __name__ == "__main__":
    unittest.main(verbosity=2)

class TestNewFeatures(unittest.TestCase):
    """Tests pour les nouvelles fonctionnalités (Battement 5)."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir)

    def test_jsonl_serialization(self):
        """Test sérialisation JSON Lines."""
        result = serialize(SAMPLE_DATA, "jsonl")
        lines = result.strip().split("\n")
        self.assertEqual(len(lines), 3)
        parsed = [json.loads(l) for l in lines]
        self.assertEqual(parsed[0]["name"], "Alice")

    def test_jsonl_streaming_parse(self):
        """Test parsing JSONL en streaming."""
        # Créer fichier JSONL
        path = Path(self.tmpdir) / "test.jsonl"
        path.write_text('{"name": "A"}\n{"name": "B"}\n')
        from data_converter import stream_jsonl
        rows = list(stream_jsonl(path))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["name"], "A")

    def test_csv_streaming_parse(self):
        """Test parsing CSV en streaming (mémoire constante)."""
        path = Path(self.tmpdir) / "big.csv"
        path.write_text(SAMPLE_CSV)
        from data_converter import stream_csv
        rows = list(stream_csv(path))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["name"], "Alice")

    def test_streaming_convert_csv_to_json(self):
        """Test conversion streaming CSV -> JSON."""
        from data_converter import convert_stream
        in_path = Path(self.tmpdir) / "in.csv"
        out_path = Path(self.tmpdir) / "out.json"
        in_path.write_text(SAMPLE_CSV)
        convert_stream(in_path, out_path, "csv", "json")
        self.assertTrue(out_path.exists())
        parsed = json.loads(out_path.read_text())
        self.assertEqual(len(parsed), 3)

    def test_streaming_convert_csv_to_jsonl(self):
        """Test conversion streaming CSV -> JSONL."""
        from data_converter import convert_stream
        in_path = Path(self.tmpdir) / "in.csv"
        out_path = Path(self.tmpdir) / "out.jsonl"
        in_path.write_text(SAMPLE_CSV)
        convert_stream(in_path, out_path, "csv", "jsonl")
        self.assertTrue(out_path.exists())
        lines = out_path.read_text().strip().split("\n")
        self.assertEqual(len(lines), 3)

    def test_config_file_yaml(self):
        """Test chargement config YAML."""
        from data_converter import load_config
        config_path = Path(self.tmpdir) / "config.yaml"
        config_path.write_text("from_fmt: csv\nto_fmt: json\ndelimiter: ';'\n")
        cfg = load_config(config_path)
        self.assertEqual(cfg["from_fmt"], "csv")
        self.assertEqual(cfg["to_fmt"], "json")
        self.assertEqual(cfg["delimiter"], ";")

    def test_config_file_json(self):
        """Test chargement config JSON."""
        from data_converter import load_config
        config_path = Path(self.tmpdir) / "config.json"
        config_path.write_text('{"from_fmt": "yaml", "to_fmt": "toml", "indent": 4}')
        cfg = load_config(config_path)
        self.assertEqual(cfg["from_fmt"], "yaml")
        self.assertEqual(cfg["indent"], 4)

    def test_config_file_toml(self):
        """Test chargement config TOML."""
        from data_converter import load_config
        config_path = Path(self.tmpdir) / "config.toml"
        config_path.write_text('from_fmt = "json"\nto_fmt = "csv"\nroot = "data"\n')
        cfg = load_config(config_path)
        self.assertEqual(cfg["from_fmt"], "json")
        self.assertEqual(cfg["root"], "data")


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestMsgPack(unittest.TestCase):
    """Tests pour le support MessagePack."""

    def test_detect_msgpack(self):
        """Test détection format .msgpack et .mpack."""
        self.assertEqual(detect_format("test.msgpack"), "msgpack")
        self.assertEqual(detect_format("test.mpack"), "msgpack")

    def test_serialize_msgpack(self):
        """Test sérialisation MessagePack."""
        result = serialize(SAMPLE_DATA, "msgpack")
        self.assertIsInstance(result, bytes)
        self.assertGreater(len(result), 0)

    def test_parse_msgpack(self):
        """Test parsing MessagePack."""
        data = serialize(SAMPLE_DATA, "msgpack")
        result = parse(data, "msgpack")
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0]["name"], "Alice")

    def test_convert_csv_to_msgpack(self):
        """Test conversion CSV -> MessagePack."""
        result = convert(SAMPLE_CSV, "csv", "msgpack")
        self.assertIsInstance(result, bytes)
        parsed = parse(result, "msgpack")
        self.assertEqual(len(parsed), 3)

    def test_convert_msgpack_to_json(self):
        """Test conversion MessagePack -> JSON."""
        data = serialize(SAMPLE_DATA, "msgpack")
        result = convert(data, "msgpack", "json")
        parsed = json.loads(result)
        self.assertEqual(len(parsed), 3)

    def test_file_operations_msgpack(self):
        """Test lecture/écriture fichiers MessagePack."""
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".msgpack", delete=False) as f:
            tmp_path = f.name
        try:
            serialize_file(SAMPLE_DATA, tmp_path, "msgpack")
            result = parse_file(tmp_path, "msgpack")
            self.assertEqual(len(result), 3)
            self.assertEqual(result[0]["name"], "Alice")
        finally:
            import os
            os.unlink(tmp_path)

    def test_msgpack_smaller_than_json(self):
        """Test que MessagePack est plus compact que JSON."""
        data = [{'id': i, 'name': f'item_{i}', 'value': i*1.5} for i in range(100)]
        msgpack_bytes = serialize(data, "msgpack")
        json_str = serialize(data, "json")
        # MessagePack devrait être plus petit (ratio typique 0.5-0.7)
        self.assertLess(len(msgpack_bytes), len(json_str))
        ratio = len(json_str) / len(msgpack_bytes)
        self.assertGreater(ratio, 1.2)  # au moins 20% plus petit


if __name__ == "__main__":
    unittest.main(verbosity=2)
