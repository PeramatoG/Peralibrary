import unittest

from lxml import etree

from tools.validation.gdtf_dmx import parse_dmx_value, convert_dmx, validate_dmx

def channel(functions, geometry="Head", attribute="Dimmer", offsets="1,2", br="1"):
    return (f'<DMXChannel Geometry="{geometry}" Offset="{offsets}" DMXBreak="{br}">'
            f'<LogicalChannel Attribute="{attribute}">{functions}</LogicalChannel></DMXChannel>')

def fn(attrs="", children=""):
    return f'<ChannelFunction Attribute="Dimmer" {attrs}>{children}</ChannelFunction>'

def check(channels="", geometry=""):
    body = f'<FixtureType>{geometry}<DMXModes><DMXMode><DMXChannels>{channels}</DMXChannels></DMXMode></DMXModes></FixtureType>'
    return {d.code for d in validate_dmx(etree.fromstring(body.encode()), "synthetic")}

class GdtfDmxTests(unittest.TestCase):
    def test_conversion(self):
        for raw, width, expected in (
            ("255/1", 2, 65535), ("255/1s", 2, 65280),
            ("128/1", 2, 32896), ("128/1s", 2, 32768),
            ("4660/2", 3, 0x123412), ("4660/2s", 3, 0x123400),
            ("4660/2", 1, 0x12),
        ):
            with self.subTest(raw=raw, width=width):
                self.assertEqual(convert_dmx(*parse_dmx_value(raw), width), expected)

    def test_declared_width(self):
        for raw in ("256/1", "65536/2", "-1/1", "1/0", "None"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_dmx_value(raw)
        self.assertEqual(parse_dmx_value("4294967295/4"), (4294967295,4,False))

    def test_large_width_does_not_allocate(self):
        parsed = parse_dmx_value("1/1000000000")
        with self.assertRaises(OverflowError):
            convert_dmx(*parsed, 2)

    def test_mixed_value_widths(self):
        channels = channel(fn('DMXFrom="0/1" Default="255/1"') +
                           fn('DMXFrom="128/1s" Default="65535/2"'))
        self.assertEqual(check(channels), set())

    def test_invalid_values_even_virtual(self):
        self.assertIn("GDTF_DMX_VALUE", check(channel(fn('Default="256/1"'), offsets="None")))
        self.assertEqual(check(channel(fn('Default="255/1"'), offsets="None")), set())

    def test_offset_syntax_and_duplicates(self):
        for raw in ("", "0", "1,0", "2147483648"):
            self.assertIn("GDTF_DMX_OFFSET", check(channel(fn(), offsets=raw)))
        self.assertIn("GDTF_DMX_OFFSET_DUPLICATE", check(channel(fn(), offsets="1,1")))
        self.assertEqual(check(channel(fn(), offsets="2,1,7,9")), set())

    def test_breaks_and_relative_offsets(self):
        self.assertEqual(check(channel(fn(), offsets="513", br="Overwrite") +
                               channel(fn(), geometry="Other", offsets="513", br="2")), set())
        self.assertIn("GDTF_DMX_INTEGER", check(channel(fn(), br="0")))

    def test_geometry_break_scope(self):
        good = '<Geometries><GeometryReference Name="P1"><Break DMXBreak="2"/></GeometryReference><GeometryReference Name="P2"><Break DMXBreak="2"/></GeometryReference></Geometries>'
        self.assertEqual(check(geometry=good), set())
        bad = good.replace('<Break DMXBreak="2"/>','<Break DMXBreak="2"/><Break DMXBreak="2"/>',1)
        self.assertIn("GDTF_DMX_BREAK_DUPLICATE", check(geometry=bad))

    def test_function_ranges(self):
        self.assertIn("GDTF_FUNCTION_RANGE_ORDER", check(channel(fn('DMXFrom="128/1"') + fn('DMXFrom="0/1"'))))

    def test_mode_dependent_equal_start_allowed(self):
        channels = channel(fn('DMXFrom="0/1" ModeMaster="Base_Control"') +
                           fn('DMXFrom="0/1" ModeMaster="Base_Control"'))
        channels += channel(fn(), geometry="Base", attribute="Control")
        self.assertEqual(check(channels), set())

    def test_mode_range_uses_master_resolution(self):
        channels = channel(fn('ModeMaster="Base_Control" ModeFrom="128/1" ModeTo="128/1s"'), offsets="1")
        channels += channel(fn(), geometry="Base", attribute="Control", offsets="1,2", br="2")
        self.assertIn("GDTF_MODE_RANGE", check(channels))

    def test_channel_sets(self):
        good = fn('DMXFrom="0/1"', '<ChannelSet DMXFrom="0/1"/><ChannelSet DMXFrom="100/1"/>') + fn('DMXFrom="128/1"')
        self.assertEqual(check(channel(good)), set())
        bad = fn('DMXFrom="0/1"', '<ChannelSet DMXFrom="200/1"/><ChannelSet DMXFrom="100/1"/>') + fn('DMXFrom="128/1"')
        self.assertTrue({"GDTF_CHANNEL_SET_ORDER","GDTF_CHANNEL_SET_RANGE"} <= check(channel(bad)))

if __name__ == "__main__":
    unittest.main()
