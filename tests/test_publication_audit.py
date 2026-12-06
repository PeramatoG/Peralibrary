import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools.validation.catalog import validate_catalog
from tools.validation.diagnostics import Diagnostic
from tools.validation.publication import fingerprint, warning_fingerprint
from tools.validation.legacy3ds import validate_3ds
from tools.validation.safety import inspect_archive
from tools.validation.xml_schema import validate_package
from gltf_fixtures import model, glb
from test_embedded import gdtf, zipped
from test_mvr_semantics import document, obj, uid, codes

REPO = Path(__file__).resolve().parents[1]

class PublicationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "catalog").mkdir()
        (self.root / "assets").mkdir()
        (self.root / "catalog/schema.json").write_bytes((REPO / "catalog/schema.json").read_bytes())
        payload = glb(*model())
        path = "assets/test.glb"
        (self.root / path).write_bytes(payload)
        # Synthetic evidence only; never included in the public catalog.
        self.asset = {
            "id":"synthetic.model","version":"1.0.0","name":"Synthetic",
            "kind":"glb","category":"test","standard":"glTF 2.0",
            "source":{"author":"test generator","reference":"test code","retrieved_on":"2026-01-01"},
            "rights":{"license":"CC0-1.0","evidence":["synthetic evidence"],"attribution":"test",
                      "embedded_components":"none","notices":[]},
            "files":[{"path":path,"role":"primary","size_bytes":len(payload),
                      "sha256":hashlib.sha256(payload).hexdigest()}],
            "review":{"date":"2026-01-01","evidence":["synthetic test review"],"warnings":[],
                      "application_tests":[{"application":"synthetic test harness","version":"1",
                                            "operation":"synthetic fixture","result":"pass"}]}
        }

    def index(self):
        (self.root / "catalog/index.json").write_text(json.dumps({
            "schema_version":1,"assets":[self.asset],"packs":[]
        }),encoding="utf-8")

    def issues(self, publication=True):
        self.index()
        return validate_catalog(self.root, publication)

    def errors(self, publication=True):
        return {d.code for d in self.issues(publication) if d.severity == "error"}

    def approve(self, warnings=()):
        self.asset["review"]["approval"] = {
            "policy_version":1,"reviewer":"synthetic reviewer",
            "asset_sha256":fingerprint(self.asset),"rights_confirmed":True,
            "technical_reviewed":True,"visual_reviewed":True,
            "acknowledged_warnings":[{"sha256":warning_fingerprint(d),"reason":"synthetic justification"}
                                     for d in warnings]
        }

    def test_gate_positive_and_missing_review(self):
        self.assertIn("PUBLICATION_NOT_READY",self.errors())
        warnings = [d for d in self.issues(False) if d.severity == "warning" and d.category != "coverage"]
        self.approve(warnings)
        self.assertEqual(self.errors(),set())

    def test_review_stale_and_hash_mismatch(self):
        self.approve()
        self.asset["name"] = "Changed"
        self.assertIn("PUBLICATION_REVIEW_STALE",self.errors())
        (self.root / self.asset["files"][0]["path"]).write_bytes(b"changed")
        self.assertIn("FILE_HASH",self.errors())

    def test_review_evidence_and_interoperability(self):
        self.asset["rights"]["license"] = "NOASSERTION"
        self.asset["review"]["application_tests"] = []
        self.approve()
        self.assertTrue({"PUBLICATION_RIGHTS","PUBLICATION_INTEROPERABILITY"} <= self.errors())

    def test_warning_acknowledgements_are_exact(self):
        warning = Diagnostic("SYNTHETIC_WARNING","quality","assets/test.glb","review this","warning")
        with patch("tools.validation.catalog.validate_gltf",return_value=[warning]):
            self.approve()
            self.assertIn("PUBLICATION_WARNING_REVIEW",self.errors())
            self.approve([warning])
            self.assertEqual(self.errors(),set())
        with patch("tools.validation.catalog.validate_gltf",return_value=[]):
            self.assertIn("PUBLICATION_WARNING_STALE",self.errors())

    def test_coverage_cannot_be_waived(self):
        warning = Diagnostic("SYNTHETIC_GAP","coverage","assets/test.glb","not validated","warning")
        self.approve([warning])
        with patch("tools.validation.catalog.validate_gltf",return_value=[warning]):
            self.assertIn("PUBLICATION_COVERAGE",self.errors())

    def test_unknown_dependency(self):
        name = "assets/unknown.xyz"
        data = b"unknown"
        (self.root / name).write_bytes(data)
        self.asset["files"].append({"path":name,"role":"dependency","size_bytes":len(data),
                                    "sha256":hashlib.sha256(data).hexdigest()})
        self.approve()
        self.assertIn("PUBLICATION_FILE_COVERAGE",self.errors())

class AuditRegressionTests(unittest.TestCase):
    def test_zip_implicit_directory_case_collision(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"bad.gdtf"
            path.write_bytes(zipped("description.xml",gdtf(),{"Models/a.txt":b"a","models/b.txt":b"b"}))
            self.assertIn("ZIP_PREFIX_COLLISION",{d.code for d in inspect_archive(path,"description.xml")})

    def test_unknown_embedded_resource(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"unknown.gdtf"
            path.write_bytes(zipped("description.xml",gdtf(),{"extra.bin":b"unknown"}))
            self.assertIn("RESOURCE_FORMAT_UNVERIFIED",{d.code for d in validate_package(path)})

    def test_3ds_chunk_checks(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"model.3ds"
            path.write_bytes(struct.pack("<HIHI",0x4d4d,12,0x3d3d,6))
            issues = validate_3ds(path,str(path))
            self.assertEqual({d.code for d in issues},{"MODEL_3DS_UNVERIFIED"})
            path.write_bytes(struct.pack("<HIHI",0x4d4d,12,0x3d3d,7))
            self.assertIn("MODEL_3DS_CHUNK",{d.code for d in validate_3ds(path,str(path))})

    def test_multipatch_references_and_cycles(self):
        parent = obj("Fixture",2)
        child = obj("Fixture",3,attrs=f'multipatch="{uid(2)}"')
        self.assertEqual(codes(document(parent+child)),set())
        self.assertIn("MVR_REFERENCE_TARGET",codes(document(child)))
        self.assertIn("MVR_MULTIPATCH_ID",codes(document(parent+obj("Fixture",3,
            "<FixtureIDNumeric>12</FixtureIDNumeric>",attrs=f'multipatch="{uid(2)}"'))))
        cyclic = obj("Fixture",2,attrs=f'multipatch="{uid(3)}"')+child
        self.assertIn("MVR_MULTIPATCH_CYCLE",codes(document(cyclic)))

if __name__ == "__main__":
    unittest.main()
