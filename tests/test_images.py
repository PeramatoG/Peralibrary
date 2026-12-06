import io
from pathlib import Path
import tempfile
import unittest

from PIL import Image
from tools.validation.images import validate_image, validate_image_file, MAX_SVG_BYTES
from tools.validation.xml_schema import validate_package
from test_embedded import gdtf, zipped, MVR, fixture

def png(size=(8, 8), format="PNG"):
    stream = io.BytesIO()
    Image.new("RGB", size, "white").save(stream, format=format)
    return stream.getvalue()

def svg(body="", attrs='viewBox="0 0 10 10"'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" {attrs}>{body}</svg>'.encode()

def codes(data, suffix=".svg", **kwargs):
    return {d.code for d in validate_image(data, suffix, "synthetic", **kwargs)}

class ImageTests(unittest.TestCase):
    def test_raster_formats(self):
        for suffix, fmt in ((".png","PNG"),(".jpg","JPEG"),(".webp","WEBP")):
            with self.subTest(suffix=suffix):
                self.assertEqual(codes(png(format=fmt), suffix), set())
        self.assertIn("IMAGE_FORMAT", codes(png(), ".jpg"))

    def test_raster_corrupt_and_dimension(self):
        self.assertIn("IMAGE_DECODE", codes(b"broken", ".png"))
        self.assertIn("IMAGE_DECODE", codes(png()[:35], ".png"))
        self.assertIn("GDTF_IMAGE_DIMENSIONS", codes(png((1025,1)), ".png", max_dimension=1024))
        self.assertEqual(codes(png((1024,1)), ".png", max_dimension=1024), set())
        self.assertEqual(codes(png((1025,1)), ".png"), set())

    def test_svg_viewbox_and_units(self):
        self.assertEqual(codes(svg(attrs='viewBox="-1,-2,10,20"')), set())
        self.assertEqual(codes(svg(attrs='width="10mm" height="2cm"')), set())
        self.assertIn("SVG_VIEWBOX", codes(svg(attrs='viewBox="0 0 0 10"')))
        self.assertIn("SVG_SIZE", codes(svg(attrs="")))

    def test_local_svg_references(self):
        body = '<defs><linearGradient id="p"><stop offset="0" stop-color="#fff"/></linearGradient><path id="shape" d="M0 0L1 1"/></defs><style>.x { fill: url("#p"); stroke: rgb(0,0,0); }</style><use href="#shape" class="x"/>'
        self.assertEqual(codes(svg(body)), set())
        self.assertIn("SVG_REFERENCE_MISSING", codes(svg('<use href="#missing"/>')))
        self.assertIn("SVG_DUPLICATE_ID", codes(svg('<g id="a"/><g id="a"/>')))

    def test_svg_active_and_external(self):
        for body in ('<script/>','<foreignObject/>','<animate attributeName="href"/>'):
            self.assertIn("SVG_UNSUPPORTED_ELEMENT", codes(svg(body)))
        self.assertIn("SVG_ACTIVE_CONTENT", codes(svg('<g onload="x"/>')))
        self.assertIn("SVG_EXTERNAL_REFERENCE", codes(svg('<image href="https://example.com/a.png"/>')))
        self.assertIn("SVG_EXTERNAL_REFERENCE", codes(svg('<path fill="url(https://example.com/a)"/>')))
        self.assertIn("SVG_CSS_AT_RULE", codes(svg('<style>@import "remote.css";</style>')))
        self.assertIn("SVG_CSS_FUNCTION", codes(svg('<style>path { fill: image-set("remote.png" 1x); }</style>')))

    def test_css_escaped_url(self):
        body = r'<path style="fill: u\72l(https://example.com/a)"/>'
        self.assertIn("SVG_EXTERNAL_REFERENCE", codes(svg(body)))

    def test_xml_and_limits(self):
        self.assertIn("SVG_XML", codes(b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>'+svg()))
        self.assertIn("SVG_PROCESSING_INSTRUCTION", codes(b'<?xml-stylesheet href="remote.css"?>'+svg()))
        self.assertIn("IMAGE_BYTE_LIMIT", codes(b"x"*(MAX_SVG_BYTES+1)))

    def test_read_only_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"preview.png"
            data = png()
            path.write_bytes(data)
            self.assertEqual(validate_image_file(path), [])
            self.assertEqual(path.read_bytes(), data)

    def test_embedded_png_svg_and_nested_mvr(self):
        xml = gdtf(attrs='Thumbnail="preview"',wheels='<Wheels><Wheel Name="Gobos"><Slot Name="Gobo" MediaFileName="gobo"/></Wheel></Wheels>',models='<Models><Model Name="Shape" File="shape"/></Models>')
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"test.mvr"
            inner = zipped("description.xml",xml,{"preview.png":png((1025,1)),"wheels/gobo.png":png(),"models/svg/shape.svg":svg('<script/>')})
            p.write_bytes(zipped("GeneralSceneDescription.xml",MVR.format(objects=fixture()),{"Light.gdtf":inner}))
            issues = validate_package(p)
            self.assertTrue({"GDTF_IMAGE_DIMENSIONS","SVG_UNSUPPORTED_ELEMENT"} <= {d.code for d in issues})
            self.assertTrue(all("!/Light.gdtf!/" in d.path for d in issues if d.code in ("GDTF_IMAGE_DIMENSIONS","SVG_UNSUPPORTED_ELEMENT")))

if __name__ == "__main__":
    unittest.main()
