import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools.validation.catalog import validate_catalog
from tools.validation.safety import inspect_archive, safe_parts
from gltf_fixtures import model, glb

REPO = Path(__file__).resolve().parents[1]

class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "catalog").mkdir()
        (self.root / "catalog/schema.json").write_bytes((REPO / "catalog/schema.json").read_bytes())
        (self.root / "assets").mkdir()

    def index(self, assets=None, packs=None):
        (self.root / "catalog/index.json").write_text(json.dumps({
            "schema_version": 1, "assets": assets or [], "packs": packs or []
        }), encoding="utf-8")

    def codes(self, publication=False):
        return {d.code for d in validate_catalog(self.root, publication) if d.severity == "error"}

    def example(self):
        data = glb(*model())
        name = "assets/test.glb"
        (self.root / name).write_bytes(data)
        return {"id":"test.asset","version":"1.0.0","name":"Synthetic",
                "kind":"glb","category":"test","standard":"glTF 2.0",
                "source":{"author":"test","reference":"synthetic","retrieved_on":"2026-01-01"},
                "rights":{"license":"test","evidence":["synthetic"],"attribution":"test",
                          "embedded_components":"none","notices":[]},
                "files":[{"path":name,"role":"primary","size_bytes":len(data),
                          "sha256":hashlib.sha256(data).hexdigest()}],
                "review":{"date":"2026-01-01","evidence":["test"],"warnings":[],"application_tests":[]}}

    def test_empty(self):
        self.index()
        self.assertEqual(self.codes(True), set())

    def test_integrity_not_conformance(self):
        self.index([self.example()])
        self.assertEqual(self.codes(), set())
        self.assertIn("PUBLICATION_NOT_READY", self.codes(True))

    def test_hash_and_duplicates(self):
        entry = self.example()
        entry["files"][0]["sha256"] = "0" * 64
        self.index([entry, entry])
        self.assertTrue({"ASSET_DUPLICATE","FILE_HASH"} <= self.codes())

    def test_date(self):
        entry = self.example()
        entry["review"]["date"] = "2026-02-31"
        self.index([entry])
        self.assertIn("CATALOG_SCHEMA", self.codes())

    def test_pack_reference(self):
        self.index(packs=[{"id":"test","version":"1.0.0","name":"test","description":"test",
                          "assets":[{"id":"missing","version":"1.0.0"}]}])
        self.assertIn("PACK_REFERENCE", self.codes())

    def test_unlisted(self):
        self.index()
        (self.root / "assets/unknown.glb").write_bytes(b"x")
        self.assertIn("FILE_UNLISTED", self.codes())

    def test_unsafe_paths(self):
        for name in ("../escape", "/absolute", "a//b", "a/./b", "a\\b", "C:/file", "CON.txt", "a."):
            with self.subTest(name=name), self.assertRaises(ValueError):
                safe_parts(name)

    def test_zip_integrity(self):
        path = self.root / "example.gdtf"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("description.xml", "<synthetic/>")
        self.assertEqual(inspect_archive(path, "description.xml"), [])
        self.assertIn("ZIP_REQUIRED", {d.code for d in inspect_archive(path, "other.xml")})

    def test_zip_traversal_and_case_collision(self):
        path = self.root / "example.mvr"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("GeneralSceneDescription.xml", "<synthetic/>")
            archive.writestr("../escape", "x")
            archive.writestr("A.txt", "x")
            archive.writestr("a.txt", "x")
        self.assertTrue({"ZIP_PATH","ZIP_DUPLICATE"} <=
                        {d.code for d in inspect_archive(path, "GeneralSceneDescription.xml")})

    def test_bad_zip(self):
        path = self.root / "bad.gdtf"
        path.write_bytes(b"not zip")
        self.assertIn("ZIP_READ", {d.code for d in inspect_archive(path, "description.xml")})

if __name__ == "__main__":
    unittest.main()
