import unittest

from lxml import etree

from tools.validation.mvr_semantics import validate_mvr_semantics, matrix_values
from tools.validation.xml_schema import SCHEMAS, validate_document

def uid(n):
    return f"12345678-1234-4234-8234-{n:012x}"

def document(objects="", aux="", layer_matrix="", attrs='provider="Test" providerVersion="1"'):
    return (f'<GeneralSceneDescription verMajor="1" verMinor="6" {attrs}>'
            f'<Scene><AUXData>{aux}</AUXData><Layers><Layer uuid="{uid(1)}">'
            f'{layer_matrix}<ChildList>{objects}</ChildList>'
            '</Layer></Layers></Scene></GeneralSceneDescription>')

def obj(kind, n, children="", attrs=""):
    return f'<{kind} uuid="{uid(n)}" {attrs}>{children}</{kind}>'

def codes(data):
    return {d.code for d in validate_mvr_semantics(etree.fromstring(data.encode()), "synthetic")}

def integrated(data):
    return {d.code for d in validate_document(data.encode(), SCHEMAS[".mvr"], "synthetic")}

class MvrSemanticTests(unittest.TestCase):
    def test_provider(self):
        self.assertIn("MVR_PROVIDER_REQUIRED", integrated(document(attrs='provider="Test"')))
        self.assertEqual(integrated(document()), set())

    def test_fixture_without_childlist(self):
        fixture = obj("Fixture", 2, "<FixtureID>1</FixtureID><FixtureIDNumeric>1</FixtureIDNumeric><UnitNumber>1</UnitNumber>")
        self.assertEqual(integrated(document(fixture)), set())

    def test_legacy_fixture_type_id(self):
        fixture = obj("Fixture", 2, "<FixtureID>1</FixtureID><UnitNumber>1</UnitNumber><FixtureTypeId>1</FixtureTypeId>")
        issues = integrated(document(fixture))
        self.assertIn("MVR_LEGACY_FIXTURE_TYPE_ID", issues)
        self.assertNotIn("XSD_VALIDATION", issues)

    def test_nil_uuid_and_case_insensitive_duplicate(self):
        self.assertIn("MVR_UUID_INVALID", codes(document().replace(uid(1), "00000000-0000-0000-0000-000000000000")))
        objects = obj("GroupObject", 10) + obj("FocusPoint", 10).replace(uid(10), uid(10).upper())
        self.assertIn("MVR_UUID_DUPLICATE", codes(document(objects)))

    def test_typed_references_and_forward_targets(self):
        aux = obj("Class",3) + obj("Position",4)
        fixture = obj("Fixture",2, f"<Classing>{uid(3)}</Classing><Position>{uid(4)}</Position><Focus>{uid(5)}</Focus>")
        self.assertEqual(codes(document(fixture + obj("FocusPoint",5), aux)), set())
        self.assertIn("MVR_REFERENCE_TYPE", codes(document(fixture, obj("Position",3) + obj("Class",4))))
        self.assertIn("MVR_REFERENCE_TARGET", codes(document(fixture, aux)))

    def test_ambiguous_and_empty_reference(self):
        aux = obj("Class",3) * 2
        self.assertIn("MVR_REFERENCE_TARGET", codes(document(obj("Fixture",2,f"<Classing>{uid(3)}</Classing>"), aux)))
        self.assertIn("MVR_REFERENCE_UUID", codes(document(obj("Fixture",2,"<Classing/>"))))

    def test_group_scope_and_repeated_names(self):
        child = obj("FocusPoint",3,attrs='name="Same"')
        group = obj("GroupObject",2,"<ChildList>"+child+"</ChildList>",attrs='name="Same"')
        self.assertEqual(codes(document(group)), set())
        self.assertIn("MVR_UUID_DUPLICATE", codes(document(group+obj("FocusPoint",3))))

    def test_mapping_and_connections(self):
        aux = obj("MappingDefinition",3)
        fixture = obj("Fixture",2,f'<Mappings><Mapping linkedDef="{uid(3)}"/></Mappings><Connections><Connection toObject="{uid(4)}"/></Connections>')
        self.assertEqual(codes(document(fixture+obj("SceneObject",4),aux)), set())
        self.assertIn("MVR_REFERENCE_TARGET", codes(document(fixture,aux)))
        self.assertIn("MVR_CONNECTION_SELF", codes(document(fixture.replace(uid(4),uid(2)),aux)))

    def test_repeated_symbol_instances_and_cycle(self):
        def symbol(n,target):
            return f'<Symbol uuid="{uid(n)}" symdef="{uid(target)}"/>'
        aux = obj("Symdef",3,"<ChildList/>")
        scene = obj("SceneObject",2,"<Geometries>"+symbol(4,3)+symbol(5,3)+"</Geometries>")
        self.assertEqual(codes(document(scene,aux)), set())
        cycle = obj("Symdef",3,"<ChildList>"+symbol(4,6)+"</ChildList>")+obj("Symdef",6,"<ChildList>"+symbol(5,3)+"</ChildList>")
        self.assertIn("MVR_SYMDEF_CYCLE", codes(document(aux=cycle)))

    def test_mode_required_only_with_spec(self):
        fixture = obj("Fixture",2,"<GDTFSpec>Fixture.gdtf</GDTFSpec>")
        self.assertIn("MVR_GDTF_MODE_REQUIRED", codes(document(fixture)))
        self.assertEqual(codes(document(obj("Fixture",2))), set())

    def test_break_scope_default_zero(self):
        a = obj("Fixture",2,'<Addresses><Address>1</Address><Address break="0">513</Address></Addresses>')
        self.assertIn("MVR_ADDRESS_BREAK_DUPLICATE", codes(document(a)))
        b = obj("Fixture",2,'<Addresses><Address>1</Address><Address break="1">513</Address></Addresses>')
        c = obj("Fixture",3,'<Addresses><Address>1</Address></Addresses>')
        self.assertEqual(codes(document(b+c)), set())

    def test_layer_matrix(self):
        z = "<Matrix>{1,0,0}{0,1,0}{0,0,1}{0,0,1500}</Matrix>"
        self.assertEqual(integrated(document(layer_matrix=z)), set())
        x = z.replace("{0,0,1500}","{1,0,1500}")
        self.assertIn("MVR_LAYER_MATRIX", integrated(document(layer_matrix=x)))
        scale = z.replace("{1,0,0}","{2,0,0}")
        self.assertIn("MVR_LAYER_MATRIX", codes(document(layer_matrix=scale)))
        self.assertEqual(codes(document(obj("SceneObject",2,x))), set())

    def test_matrix_numeric_and_user_data_scope(self):
        for raw in ("{1,0,0}{0,1,0}{0,0,1}{NaN,0,0}", "{1,0,0}{0,1,0}{0,0,1}{1e,0,0}"):
            with self.assertRaises(ValueError):
                matrix_values(raw)
        raw = document().replace("<Scene>",'<UserData><Data provider="Example"><Fixture uuid="bad"><Matrix>opaque</Matrix></Fixture></Data></UserData><Scene>')
        self.assertEqual(codes(raw), set())

if __name__ == "__main__":
    unittest.main()
