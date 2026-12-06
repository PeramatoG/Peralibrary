import unittest

from lxml import etree

from tools.validation.gdtf_footprint import calculate_footprint, Work
from tools.validation.gdtf_semantics import validate_gdtf_semantics

def channel(name, offsets="1", br="1"):
    return f'<DMXChannel Geometry="{name}" Offset="{offsets}" DMXBreak="{br}"/>'

def ref(name, target="Pixel", mappings='<Break/>'):
    return f'<GeometryReference Name="{name}" Geometry="{target}">{mappings}</GeometryReference>'

def tree(geometries, channels, mode="Body"):
    return etree.fromstring((f'<GDTF><FixtureType><Geometries>{geometries}</Geometries>'
        f'<DMXModes><DMXMode Name="Test" Geometry="{mode}"><DMXChannels>{channels}</DMXChannels>'
        '</DMXMode></DMXModes></FixtureType></GDTF>').encode())

def calculate(geometries, channels, mode="Body", work=None):
    fixture = tree(geometries, channels, mode).find("FixtureType")
    return calculate_footprint(fixture, fixture.find("DMXModes/DMXMode"), "synthetic", work)

def codes(result):
    return {d.code for d in result.diagnostics}

class FootprintTests(unittest.TestCase):
    def test_direct_sparse_virtual_and_independent_breaks(self):
        r = calculate('<Geometry Name="Body"><Beam Name="Head"/></Geometry>',
            channel("Body","1,5,300")+channel("Head","2","2")+channel("Head","None"))
        self.assertTrue(r.complete)
        self.assertEqual(r.by_break,{1:300,2:2})
        self.assertEqual(r.addresses,{1:{1,5,300},2:{2}})
        self.assertEqual(codes(r),set())

    def test_sixty_pixels(self):
        refs = "".join(ref(f"P{i}",mappings=f'<Break DMXOffset="{1+3*i}"/>') for i in range(60))
        geometry = f'<Geometry Name="Body">{refs}</Geometry><Geometry Name="Pixel"><Beam Name="Emitter"/></Geometry>'
        r = calculate(geometry,channel("Emitter","1,2,3","Overwrite")+channel("Pixel","None"))
        self.assertTrue(r.complete)
        self.assertEqual(r.by_break,{1:180})
        self.assertEqual(r.addresses[1],set(range(1,181)))

    def test_numeric_break_order_and_overwrite(self):
        mappings = '<Break DMXBreak="3" DMXOffset="5"/><Break DMXBreak="4" DMXOffset="10"/><Break DMXBreak="6" DMXOffset="20"/>'
        geo = '<Geometry Name="Body">'+ref("P",mappings=mappings)+'</Geometry><Beam Name="Pixel"/>'
        r = calculate(geo,channel("Pixel","1","4")+channel("Pixel","2","2")+channel("Pixel","3","Overwrite"))
        self.assertTrue(r.complete)
        self.assertEqual(r.addresses,{3:{6},4:{10},6:{22}})

    def test_overlap_warning_and_no_cross_break_overlap(self):
        geo = '<Geometry Name="Body"><Beam Name="Head"/></Geometry>'
        r = calculate(geo,channel("Body")+channel("Head"))
        self.assertTrue(r.complete)
        self.assertIn("GDTF_EFFECTIVE_DMX_OVERLAP",codes(r))
        self.assertTrue(all(d.severity=="warning" for d in r.diagnostics))
        self.assertEqual(codes(calculate(geo,channel("Body")+channel("Head",br="2"))),set())

    def test_incomplete_mapping_does_not_guess(self):
        geo = '<Geometry Name="Body">'+ref("P",mappings="")+'</Geometry><Beam Name="Pixel"/>'
        r = calculate(geo,channel("Body")+channel("Pixel",br="Overwrite"))
        self.assertFalse(r.complete)
        self.assertEqual(r.addresses,{})
        self.assertIn("GDTF_FOOTPRINT_UNRESOLVED",codes(r))

    def test_nested_and_reference_node_channels(self):
        geo = '<Geometry Name="Body">'+ref("P")+'</Geometry><Geometry Name="Pixel">'+ref("Q","Other")+'</Geometry><Beam Name="Other"/>'
        r = calculate(geo,channel("Other",br="Overwrite"))
        self.assertTrue(r.complete)
        self.assertEqual(r.by_break,{1:1})
        geo = '<Geometry Name="Body">'+ref("P")+'</Geometry><Beam Name="Pixel"/>'
        self.assertEqual(calculate(geo,channel("P")).by_break,{1:1})

    def test_missing_and_unreachable_geometry(self):
        geo = '<Geometry Name="Body"/><Beam Name="Unused"/>'
        self.assertIn("GDTF_MODE_GEOMETRY",codes(calculate(geo,channel("Body"),"Missing")))
        self.assertIn("GDTF_CHANNEL_GEOMETRY",codes(calculate(geo,channel("Unused"))))

    def test_direct_overwrite_and_ambiguous_names(self):
        self.assertFalse(calculate('<Geometry Name="Body"/>',channel("Body",br="Overwrite")).complete)
        geo = '<Geometry Name="Body"><Beam Name="Head"/><Beam Name="Head"/></Geometry>'
        self.assertFalse(calculate(geo,channel("Head")).complete)

    def test_budget_and_large_offsets(self):
        geo = '<Geometry Name="Body"/>'
        self.assertFalse(calculate(geo,channel("Body"),work=Work(1)).complete)
        self.assertEqual(calculate(geo,channel("Body","513")).by_break,{1:513})

    def test_integration(self):
        doc = tree('<Geometry Name="Body"><Beam Name="Head"/></Geometry>',channel("Body")+channel("Head"))
        before = etree.tostring(doc)
        self.assertIn("GDTF_EFFECTIVE_DMX_OVERLAP",{d.code for d in validate_gdtf_semantics(doc,"synthetic")})
        self.assertEqual(before,etree.tostring(doc))

if __name__ == "__main__":
    unittest.main()
