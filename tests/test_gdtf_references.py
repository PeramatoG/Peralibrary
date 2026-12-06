import unittest

from lxml import etree

from tools.validation.gdtf_semantics import validate_gdtf_semantics

def check(body):
    doc = etree.fromstring(("<GDTF><FixtureType>" + body + "</FixtureType></GDTF>").encode())
    return {d.code for d in validate_gdtf_semantics(doc, "synthetic")}

def channel(geometry, attr, function_extra="", channel_extra=""):
    return (f'<DMXChannel Geometry="{geometry}" {channel_extra}>'
            f'<LogicalChannel Attribute="{attr}">'
            f'<ChannelFunction Attribute="{attr}" {function_extra}/>'
            '</LogicalChannel></DMXChannel>')

def mode(channels, relations="", name="Default"):
    return f'<DMXMode Name="{name}"><DMXChannels>{channels}</DMXChannels>{relations}</DMXMode>'

def modes(*items):
    return '<DMXModes>' + ''.join(items) + '</DMXModes>'

class GdtfReferenceTests(unittest.TestCase):
    def test_forward_master_channel(self):
        channels = channel("Head","Dimmer",'ModeMaster="Base_Control"')
        channels += channel("Base","Control")
        self.assertEqual(check(modes(mode(channels))), set())

    def test_master_default_function_name(self):
        channels = channel("Head","Dimmer",'ModeMaster="Base_Control.Control.Control 1"')
        channels += channel("Base","Control")
        self.assertEqual(check(modes(mode(channels))), set())

    def test_master_explicit_function_name(self):
        channels = channel("Head","Dimmer",'ModeMaster="Base_Control.Control.Open"')
        channels += channel("Base","Control",'Name="Open"')
        self.assertEqual(check(modes(mode(channels))), set())

    def test_master_not_other_mode(self):
        a = mode(channel("Head","Dimmer",'ModeMaster="Base_Control"'), name="A")
        b = mode(channel("Base","Control"), name="B")
        self.assertIn("GDTF_MODE_MASTER_REFERENCE", check(modes(a,b)))

    def test_initial_function_owned(self):
        channels = channel("Head","Dimmer",channel_extra='InitialFunction="Head_Dimmer.Dimmer.Dimmer 1"')
        self.assertEqual(check(modes(mode(channels))), set())

    def test_initial_function_wrong_channel(self):
        channels = channel("Head","Dimmer",channel_extra='InitialFunction="Base_Control.Control.Control 1"')
        channels += channel("Base","Control")
        self.assertIn("GDTF_INITIAL_FUNCTION_REFERENCE", check(modes(mode(channels))))

    def test_missing_and_ambiguous_master(self):
        source = channel("Head","Dimmer",'ModeMaster="Base_Control"')
        self.assertIn("GDTF_MODE_MASTER_REFERENCE", check(modes(mode(source))))
        self.assertIn("GDTF_MODE_MASTER_REFERENCE", check(modes(mode(
            source + channel("Base","Control") * 2))))

    def test_relations(self):
        channels = channel("Pixel","Dimmer") + channel("Pixel","ColorAdd_R")
        good = '<Relations><Relation Master="Pixel_Dimmer" Follower="Pixel_ColorAdd_R.ColorAdd_R.ColorAdd_R 1"/></Relations>'
        self.assertEqual(check(modes(mode(channels,good))), set())
        bad = good.replace('Master="Pixel_Dimmer"','Master="Pixel_Dimmer.Dimmer.Dimmer 1"').replace('Follower="Pixel_ColorAdd_R.ColorAdd_R.ColorAdd_R 1"','Follower="Pixel_ColorAdd_R"')
        self.assertTrue({"GDTF_RELATION_MASTER_REFERENCE","GDTF_RELATION_FOLLOWER_REFERENCE"} <= check(modes(mode(channels,bad))))

    def test_repeated_geometry_instances(self):
        body = '<Geometries><Geometry Name="Body"><GeometryReference Name="P1" Geometry="Pixel"/><GeometryReference Name="P2" Geometry="Pixel"/></Geometry><Geometry Name="Pixel"/></Geometries>'
        self.assertEqual(check(body), set())

    def test_nested_or_missing_target(self):
        body = '<Geometries><Geometry Name="Body"><Geometry Name="Nested"/><GeometryReference Name="P1" Geometry="Nested"/><GeometryReference Name="P2" Geometry="Missing"/></Geometry></Geometries>'
        self.assertIn("GDTF_GEOMETRY_REFERENCE", check(body))

    def test_reference_cycles(self):
        for body in (
            '<Geometries><Geometry Name="Body"><GeometryReference Name="P" Geometry="Body"/></Geometry></Geometries>',
            '<Geometries><Geometry Name="A"><GeometryReference Name="P" Geometry="B"/></Geometry><Geometry Name="B"><GeometryReference Name="Q" Geometry="A"/></Geometry></Geometries>',
        ):
            self.assertIn("GDTF_GEOMETRY_REFERENCE_CYCLE", check(body))

if __name__ == "__main__":
    unittest.main()
