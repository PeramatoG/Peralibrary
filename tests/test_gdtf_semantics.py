import unittest

from lxml import etree

from tools.validation.gdtf_semantics import validate_gdtf_semantics
from tools.validation.xml_schema import SCHEMAS, validate_document

def root(body):
    return etree.fromstring(("<GDTF><FixtureType>" + body + "</FixtureType></GDTF>").encode())

def mode(channels, name="Test"):
    return f'<DMXModes><DMXMode Name="{name}"><DMXChannels>{channels}</DMXChannels></DMXMode></DMXModes>'

def channel(geometry, attribute, extra="", functions=""):
    return (f'<DMXChannel Geometry="{geometry}" {extra}>'
            f'<LogicalChannel Attribute="{attribute}">{functions}</LogicalChannel></DMXChannel>')

class GdtfSemanticTests(unittest.TestCase):
    def codes(self, body):
        return {d.code for d in validate_gdtf_semantics(root(body), "test")}

    def test_properties(self):
        for tag in ("OperatingTemperature", "Weight", "LegHeight"):
            with self.subTest(tag=tag):
                body = f'<PhysicalDescriptions><Properties><{tag}/><{tag}/></Properties></PhysicalDescriptions>'
                self.assertIn("GDTF_PROPERTY_CARDINALITY", self.codes(body))

    def test_repeatable_power(self):
        body = '<PhysicalDescriptions><Properties><PowerConsumption/><PowerConsumption/></Properties></PhysicalDescriptions>'
        self.assertEqual(self.codes(body), set())

    def test_feature_references(self):
        prefix = '<AttributeDefinitions><FeatureGroups><FeatureGroup Name="Control"><Feature Name="Dimmer"/></FeatureGroup></FeatureGroups><Attributes>'
        suffix = '</Attributes></AttributeDefinitions>'
        self.assertEqual(self.codes(prefix + '<Attribute Feature="Control.Dimmer"/>' + suffix), set())
        self.assertIn("GDTF_FEATURE_REFERENCE", self.codes(prefix + '<Attribute Feature="Other.Dimmer"/>' + suffix))

    def test_duplicate_channel_and_pair(self):
        channels = channel("Head", "Dimmer", 'DMXBreak="1"') + channel("Head", "Dimmer", 'DMXBreak="2"')
        self.assertTrue({"GDTF_DMX_CHANNEL_NAME","GDTF_LOGICAL_CHANNEL_PAIR"} <= self.codes(mode(channels)))

    def test_secondary_logical_pair(self):
        channels = '<DMXChannel Geometry="Head"><LogicalChannel Attribute="Dimmer"/><LogicalChannel Attribute="Shutter"/></DMXChannel>'
        channels += channel("Head", "Shutter")
        self.assertIn("GDTF_LOGICAL_CHANNEL_PAIR", self.codes(mode(channels)))

    def test_distinct_geometry_and_virtual_channels(self):
        channels = channel("Pixel1", "Dimmer", 'DMXBreak="Overwrite" Offset="1"')
        channels += channel("Pixel2", "Dimmer", 'Offset="None"')
        self.assertEqual(self.codes(mode(channels)), set())

    def test_mode_scope(self):
        body = '<DMXModes><DMXMode Name="A"><DMXChannels>' + channel("Head","Dimmer") + '</DMXChannels></DMXMode>'
        body += '<DMXMode Name="B"><DMXChannels>' + channel("Head","Dimmer") + '</DMXChannels></DMXMode></DMXModes>'
        self.assertEqual(self.codes(body), set())

    def test_default_function_name_collision(self):
        functions = '<ChannelFunction Attribute="Dimmer"/><ChannelFunction Name="Dimmer 1" Attribute="Dimmer"/>'
        self.assertIn("GDTF_CHANNEL_FUNCTION_NAME", self.codes(mode(channel("Head","Dimmer",functions=functions))))
        functions = '<ChannelFunction Attribute="Dimmer"/><ChannelFunction Attribute="Dimmer"/>'
        self.assertEqual(self.codes(mode(channel("Head","Dimmer",functions=functions))), set())

    def test_default_attribute_no_feature(self):
        functions = '<ChannelFunction/><ChannelFunction Name="NoFeature 1"/>'
        self.assertIn("GDTF_CHANNEL_FUNCTION_NAME", self.codes(mode(channel("Head","Dimmer",functions=functions))))

    def test_schema_integration(self):
        data = b'<GDTF DataVersion="1.2"><FixtureType Name="Synthetic" Manufacturer="Test" Description="Test" FixtureTypeID="11111111-2222-4333-8444-555555555555"><AttributeDefinitions><FeatureGroups/><Attributes/></AttributeDefinitions><PhysicalDescriptions><Properties><Weight/><Weight/></Properties></PhysicalDescriptions><Geometries/><DMXModes/></FixtureType></GDTF>'
        issues = validate_document(data, SCHEMAS[".gdtf"], "test")
        self.assertIn("GDTF_PROPERTY_CARDINALITY", {d.code for d in issues})
        self.assertNotIn("XSD_VALIDATION", {d.code for d in issues})

if __name__ == "__main__":
    unittest.main()
