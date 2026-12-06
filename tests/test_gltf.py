import json
from pathlib import Path
import tempfile
import unittest

from tools.validation.gltf import validate_gltf
from gltf_fixtures import model, glb

class GltfTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def errors(self, path, **kwargs):
        return [d for d in validate_gltf(path, **kwargs) if d.severity == "error"]

    def test_static_glb(self):
        p = self.root / "static.glb"
        p.write_bytes(glb(*model()))
        self.assertEqual(self.errors(p), [])

    def test_skinned_multiple_clips(self):
        p = self.root / "animated.glb"
        p.write_bytes(glb(*model(True)))
        before = p.read_bytes()
        self.assertEqual(self.errors(p, declared_animations=["Move", "Turn"]), [])
        self.assertEqual(before, p.read_bytes())
        self.assertIn("GLTF_ANIMATION_METADATA", {d.code for d in self.errors(
            p, declared_animations=["Move"])})

    def test_invalid_reference(self):
        p = self.root / "bad.glb"
        doc, data = model()
        doc["nodes"][0]["mesh"] = 999
        p.write_bytes(glb(doc, data))
        self.assertTrue(self.errors(p))

    def test_external_buffer_and_catalog_scope(self):
        p = self.root / "model.gltf"
        b = self.root / "mesh.bin"
        doc, data = model()
        doc["buffers"][0]["uri"] = "mesh.bin"
        p.write_text(json.dumps(doc), encoding="utf-8")
        b.write_bytes(data)
        self.assertEqual(self.errors(p, allowed=[b]), [])
        self.assertIn("GLTF_RESOURCE", {d.code for d in self.errors(p, allowed=[])})
        b.unlink()
        self.assertTrue(self.errors(p))

    def test_unsafe_uris(self):
        p = self.root / "model.gltf"
        for uri in ("../escape.bin", "%2e%2e/escape.bin", "https://example.com/a.bin", "file:///etc/passwd"):
            with self.subTest(uri=uri):
                doc, _ = model()
                doc["buffers"][0]["uri"] = uri
                p.write_text(json.dumps(doc), encoding="utf-8")
                self.assertTrue(self.errors(p))

    def test_malformed_glb(self):
        p = self.root / "bad.glb"
        p.write_bytes(b"glTF invalid")
        self.assertTrue(self.errors(p))

if __name__ == "__main__":
    unittest.main()
