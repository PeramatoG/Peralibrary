import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools.validation.xml_schema import (
    SCHEMAS, SCHEMA_ROOT, load_schema, parse_xml, validate_document, validate_package
)
from test_xml_schema import GDTF

STRUCTURE = b'''<Structure Name="Root" StructureType="Detail"
    CrossSectionType="TrussFramework" TrussCrossSection="Synthetic40">
    <Magnet Name="EndA" Position="{1,0,0,0}{0,1,0,0}{0,0,1,0.2}{0,0,0,1}"/>
    <Magnet Name="EndB" Position="{1,0,0,1}{0,1,0,0}{0,0,1,0.2}{0,0,0,1}"/>
</Structure>'''
TRUSS = GDTF.replace(b"<Geometries/>", b"<Geometries>"+STRUCTURE+b"</Geometries>").replace(
    b"<DMXModes/>", b'<DMXModes><DMXMode Name="Default" Geometry="Root"><DMXChannels/></DMXMode></DMXModes>')

class SchemaReconciliationTests(unittest.TestCase):
    def validate(self, data):
        return validate_document(data, SCHEMAS[".gdtf"], "synthetic")

    def assert_rejected(self, data):
        self.assertIn("XSD_VALIDATION", {d.code for d in self.validate(data) if d.severity == "error"})

    def test_structure_and_magnets(self):
        descriptor = SCHEMAS[".gdtf"]
        before = (SCHEMA_ROOT / descriptor.path).read_bytes()
        self.assertFalse(load_schema(descriptor).validate(parse_xml(TRUSS)))
        reports = []
        issues = validate_document(TRUSS, descriptor, "synthetic", footprint_reports=reports)
        self.assertTrue(issues)
        self.assertEqual({d.code for d in issues}, {"GDTF12_STRUCTURE_BASE"})
        self.assertTrue(all(d.severity == "warning" for d in issues))
        self.assertEqual(reports[0]["breaks"], [])
        self.assertTrue(reports[0]["complete"])
        self.assertEqual((SCHEMA_ROOT / descriptor.path).read_bytes(), before)
        self.assertEqual(hashlib.sha256(before).hexdigest(), descriptor.sha256)

    def test_unrelated_required_attribute_not_waived(self):
        self.assert_rejected(TRUSS.replace(b' Description="Schema test"', b""))

    def test_invalid_structure_enum_not_waived(self):
        self.assert_rejected(TRUSS.replace(b'StructureType="Detail"', b'StructureType="Invalid"'))

    def test_invalid_magnet_matrix_not_waived(self):
        self.assert_rejected(TRUSS.replace(b'{1,0,0,1}{0,1,0,0}{0,0,1,0.2}{0,0,0,1}', b'bad'))

    def test_inherited_geometry_attribute_not_standard(self):
        self.assert_rejected(TRUSS.replace(b'<Structure Name="Root"', b'<Structure Geometry="Root" Name="Root"'))

    def test_inherited_break_not_standard(self):
        self.assert_rejected(TRUSS.replace(b"</Structure>", b'<Break DMXBreak="1"/></Structure>'))

    def test_real_geometry_reference_still_requires_target(self):
        self.assert_rejected(TRUSS.replace(b"</Structure>", b'<GeometryReference Name="Ref"/></Structure>'))

    def test_package_read_only(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"synthetic.gdtf"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("description.xml", TRUSS)
            before = path.read_bytes()
            self.assertEqual({d.code for d in validate_package(path)}, {"GDTF12_STRUCTURE_BASE"})
            self.assertEqual(path.read_bytes(), before)

if __name__ == "__main__":
    unittest.main()
