from pathlib import Path
import tempfile
import unittest
import zipfile

from tools.validation.xml_schema import (
    SCHEMAS, validate_document, validate_package, verify_schemas,
)

GDTF = b"""<GDTF DataVersion="1.2">
<FixtureType Name="Synthetic" Manufacturer="Test" Description="Schema test" FixtureTypeID="11111111-2222-4333-8444-555555555555">
<AttributeDefinitions><FeatureGroups/><Attributes/></AttributeDefinitions>
<Geometries/><DMXModes/>
</FixtureType></GDTF>"""
MVR = b"""<GeneralSceneDescription verMajor="1" verMinor="6" provider="Test" providerVersion="1">
<Scene><Layers/></Scene></GeneralSceneDescription>"""

class XmlSchemaTests(unittest.TestCase):
    def codes(self, data, kind):
        return {d.code for d in validate_document(data, SCHEMAS[kind], "synthetic")}

    def test_pinned_schemas(self):
        self.assertEqual(verify_schemas(), [])

    def test_minimal_xsd_documents(self):
        # Structural examples only, not full fixture or interoperability cases.
        self.assertEqual(self.codes(GDTF, ".gdtf"), set())
        self.assertEqual(self.codes(MVR, ".mvr"), set())

    def test_missing_gdtf_required_section(self):
        self.assertIn("XSD_VALIDATION", self.codes(GDTF.replace(b"<DMXModes/>", b""), ".gdtf"))

    def test_missing_mvr_scene(self):
        self.assertIn("XSD_VALIDATION", self.codes(MVR.replace(b"<Scene><Layers/></Scene>", b""), ".mvr"))

    def test_malformed_xml(self):
        self.assertIn("XML_PARSE", self.codes(b"<GDTF", ".gdtf"))

    def test_version_not_supported(self):
        self.assertIn("VERSION_UNSUPPORTED", self.codes(GDTF.replace(b'1.2', b'1.1'), ".gdtf"))
        self.assertIn("VERSION_UNSUPPORTED", self.codes(MVR.replace(b'verMinor="6"', b'verMinor="5"'), ".mvr"))

    def test_dtd_and_entity_blocked_even_utf16(self):
        data = '<!DOCTYPE GDTF [<!ENTITY x SYSTEM "file:///etc/passwd">]><GDTF DataVersion="1.2">&x;</GDTF>'
        for encoding in ("utf-8", "utf-16"):
            self.assertIn("XML_UNSAFE", self.codes(data.encode(encoding), ".gdtf"))

    def test_schema_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "gdtf").mkdir()
            (root / "gdtf/gdtf.xsd").write_bytes(b"tampered")
            self.assertIn("SCHEMA_LOAD", {d.code for d in validate_document(
                GDTF, SCHEMAS[".gdtf"], "test", root)})

    def test_package_integration(self):
        with tempfile.TemporaryDirectory() as temp:
            for suffix, data in ((".gdtf", GDTF), (".mvr", MVR)):
                path = Path(temp) / ("sample" + suffix)
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr(SCHEMAS[suffix].member, data)
                self.assertEqual(validate_package(path), [])
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr(SCHEMAS[suffix].member, b"<broken")
                issues = validate_package(path)
                self.assertIn("XML_PARSE", {d.code for d in issues})
                self.assertTrue(all("!/" in d.path for d in issues))

if __name__ == "__main__":
    unittest.main()
