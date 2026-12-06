import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from gltf_fixtures import model, glb
from PIL import Image
from tools.validation.embedded import Budget
from tools.validation.xml_schema import validate_package

GDTF = """<GDTF DataVersion="1.2"><FixtureType Name="Synthetic" Manufacturer="Test" Description="Test" FixtureTypeID="11111111-2222-4333-8444-555555555555" {attrs}><AttributeDefinitions><FeatureGroups/><Attributes/></AttributeDefinitions>{wheels}{models}<Geometries><Geometry Name="Base"/></Geometries><DMXModes><DMXMode Name="Basic" Geometry="Base"><DMXChannels/></DMXMode></DMXModes></FixtureType></GDTF>"""
MVR = """<GeneralSceneDescription verMajor="1" verMinor="6" provider="Test" providerVersion="1"><Scene><Layers><Layer uuid="11111111-2222-4333-8444-555555555555"><ChildList>{objects}</ChildList></Layer></Layers></Scene></GeneralSceneDescription>"""
def fixture(name="Light.gdtf", mode="Basic"):
    return f'<Fixture uuid="11111111-2222-4333-8444-555555555556"><GDTFSpec>{name}</GDTFSpec><GDTFMode>{mode}</GDTFMode><FixtureID>1</FixtureID><FixtureIDNumeric>1</FixtureIDNumeric><UnitNumber>1</UnitNumber></Fixture>'
def geometry(name):
    return f'<SceneObject uuid="11111111-2222-4333-8444-555555555557"><Geometries><Geometry3D fileName="{name}"/></Geometries></SceneObject>'
def gdtf(**kwargs):
    return GDTF.format(**({"attrs":"","wheels":"","models":""} | kwargs))
def zipped(xml_name, xml, extras=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf,"w") as archive:
        archive.writestr(xml_name,xml)
        for name, data in (extras or {}).items():
            archive.writestr(name,data)
    return buf.getvalue()

class EmbeddedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def run_package(self, suffix, xml, extras=None, budget=None):
        path = self.root / ("test" + suffix)
        member = "description.xml" if suffix == ".gdtf" else "GeneralSceneDescription.xml"
        path.write_bytes(zipped(member,xml,extras))
        before = path.read_bytes()
        issues = validate_package(path, budget=budget)
        self.assertEqual(before,path.read_bytes())
        return issues

    def errors(self, *args, **kwargs):
        return {d.code for d in self.run_package(*args, **kwargs) if d.severity == "error"}

    def test_nested_gdtf_mode(self):
        inner = zipped("description.xml",gdtf())
        self.assertEqual(self.errors(".mvr",MVR.format(objects=fixture()),{"Light.gdtf":inner}),set())
        self.assertIn("MVR_GDTF_MODE_MISSING",self.errors(".mvr",MVR.format(objects=fixture(mode="Missing")),{"Light.gdtf":inner}))

    def test_nested_invalid(self):
        issues = self.run_package(".mvr",MVR.format(objects=fixture()),{"Light.gdtf":b"invalid"})
        self.assertTrue(any(d.code == "ZIP_READ" and "!/Light.gdtf" in d.path for d in issues))

    def test_missing_and_case_sensitive(self):
        self.assertIn("RESOURCE_MISSING",self.errors(".mvr",MVR.format(objects=fixture()),{"light.gdtf":zipped("description.xml",gdtf())}))
        self.assertIn("RESOURCE_PATH",self.errors(".mvr",MVR.format(objects=geometry("sub/mesh.glb")),{"sub/mesh.glb":glb(*model())}))

    def test_animated_mvr_geometry(self):
        self.assertEqual(self.errors(".mvr",MVR.format(objects=geometry("mesh.glb")),{"mesh.glb":glb(*model(True))}),set())

    def test_mvr_required_extensions(self):
        doc, data = model()
        doc["extensionsUsed"] = ["KHR_materials_unlit"]
        doc["extensionsRequired"] = ["KHR_materials_unlit"]
        doc["materials"] = [{"extensions":{"KHR_materials_unlit":{}}}]
        doc["meshes"][0]["primitives"][0]["material"] = 0
        self.assertIn("MVR_GLTF_REQUIRED_EXTENSIONS",self.errors(".mvr",MVR.format(objects=geometry("mesh.glb")),{"mesh.glb":glb(doc,data)}))
        del doc["extensionsRequired"]
        self.assertEqual(self.errors(".mvr",MVR.format(objects=geometry("mesh.glb")),{"mesh.glb":glb(doc,data)}),set())

    def test_mvr_external_buffer(self):
        doc,data = model()
        doc["buffers"][0]["uri"] = "mesh.bin"
        xml = MVR.format(objects=geometry("mesh.gltf"))
        extras = {"mesh.gltf":json.dumps(doc),"mesh.bin":data}
        self.assertEqual(self.errors(".mvr",xml,extras),set())
        del extras["mesh.bin"]
        self.assertTrue(self.errors(".mvr",xml,extras))

    def test_gdtf_resources(self):
        xml = gdtf(attrs='Thumbnail="preview"',wheels='<Wheels><Wheel Name="Gobos"><Slot Name="Gobo" MediaFileName="gobo"/></Wheel></Wheels>',models='<Models><Model Name="Mesh" File="mesh"/></Models>')
        self.assertIn("RESOURCE_MISSING",self.errors(".gdtf",xml))
        buf = io.BytesIO()
        Image.new("RGB", (8,8), "white").save(buf, format="PNG")
        extras = {"preview.png":buf.getvalue(),"wheels/gobo.png":buf.getvalue(),"models/gltf_low/mesh.glb":glb(*model())}
        self.assertEqual(self.errors(".gdtf",xml,extras),set())
        extras["models/gltf_low/mesh.glb"] = b"bad"
        self.assertTrue(self.errors(".gdtf",xml,extras))

    def test_nested_budget(self):
        inner = zipped("description.xml",gdtf())
        self.assertIn("RESOURCE_VALIDATION_LIMIT_OR_READ",self.errors(".mvr",MVR.format(objects=fixture()),{"Light.gdtf":inner},Budget(remaining=1)))

if __name__ == "__main__":
    unittest.main()
