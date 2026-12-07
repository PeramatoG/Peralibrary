import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools.validation.maintenance import prepare_manifest, validate_folder, compare_versions
from tools.validation.publication import fingerprint
from test_xml_schema import GDTF

REPO = Path(__file__).resolve().parents[1]

class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root/"assets").mkdir()
        (self.root/"catalog").mkdir()
        (self.root/"catalog/schema.json").write_bytes((REPO/"catalog/schema.json").read_bytes())
        self.path = self.root/"assets/Test@Model.gdtf"
        with zipfile.ZipFile(self.path,"w") as archive:
            archive.writestr("description.xml",GDTF)
        self.draft = {
            "id":"synthetic.model","version":"1.0.0","name":"Synthetic","kind":"gdtf",
            "category":"test","standard":"GDTF 1.2",
            "source":{"author":"test","reference":"test code","retrieved_on":"2026-01-01"},
            "rights":{"license":"CC0-1.0","evidence":["test"],"attribution":"test",
                "embedded_components":"none","notices":[]},
            "files":[{"path":"assets/Test@Model.gdtf","role":"primary"}],
            "review":{"date":"2026-01-01","evidence":["test"],"warnings":[],"application_tests":[]}
        }

    def test_prepare_fills_hashes_and_drops_approval(self):
        self.draft["review"]["approval"] = {"untrusted":True}
        original = copy.deepcopy(self.draft)
        before = self.path.read_bytes()
        result, sha = prepare_manifest(self.root,self.draft)
        self.assertEqual(self.draft,original)
        self.assertNotIn("approval",result["review"])
        self.assertEqual(result["files"][0]["sha256"],hashlib.sha256(before).hexdigest())
        self.assertEqual(result["files"][0]["size_bytes"],len(before))
        self.assertEqual(sha,fingerprint(result))
        self.assertEqual(self.path.read_bytes(),before)
        self.assertFalse((self.root/"catalog/index.json").exists())

    def test_prepare_rejects_unsafe_path_and_missing_metadata(self):
        self.draft["files"][0]["path"]="assets/../bad.gdtf"
        with self.assertRaises(ValueError):
            prepare_manifest(self.root,self.draft)
        self.draft["files"][0]["path"]="assets/Test@Model.gdtf"
        del self.draft["source"]
        with self.assertRaises(ValueError):
            prepare_manifest(self.root,self.draft)

    def test_folder_reports_supported_and_skipped(self):
        bad=self.root/"assets/bad.gdtf"
        bad.write_bytes(b"bad")
        (self.root/"assets/note.txt").write_text("skip",encoding="utf-8")
        issues, reports, skipped=validate_folder(self.root/"assets")
        self.assertEqual({r["path"]:r["passed"] for r in reports},
            {"Test@Model.gdtf":True,"bad.gdtf":False})
        self.assertEqual(skipped,["note.txt"])
        self.assertTrue(any(d.severity=="error" for d in issues))

    def test_empty_folder_fails(self):
        empty=self.root/"empty"
        empty.mkdir()
        issues, reports, skipped=validate_folder(empty)
        self.assertIn("FOLDER_EMPTY",{d.code for d in issues})
        self.assertEqual(reports,[])

    def test_version_immutable_but_review_and_takedown_allowed(self):
        asset,_=prepare_manifest(self.root,self.draft)
        previous={"assets":[asset],"packs":[]}
        current=copy.deepcopy(previous)
        current["assets"][0]["review"]["evidence"].append("new review")
        self.assertEqual(compare_versions(previous,current),[])
        current["assets"][0]["files"][0]["sha256"]="0"*64
        self.assertIn("PUBLISHED_VERSION_CHANGED",{d.code for d in compare_versions(previous,current)})
        current["assets"][0]["version"]="1.0.1"
        self.assertEqual(compare_versions(previous,current),[])
        self.assertEqual(compare_versions(previous,{"assets":[],"packs":[]}),[])

    def test_pack_version_immutable(self):
        previous={"assets":[],"packs":[{"id":"pack","version":"1.0.0","assets":[{"id":"a","version":"1.0.0"}]}]}
        current=copy.deepcopy(previous)
        current["packs"][0]["assets"][0]["version"]="1.0.1"
        self.assertIn("PUBLISHED_VERSION_CHANGED",{d.code for d in compare_versions(previous,current)})

if __name__ == "__main__":
    unittest.main()
