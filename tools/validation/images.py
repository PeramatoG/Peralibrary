"""Read-only raster and static SVG checks. Not a complete SVG renderer."""
from decimal import Decimal, InvalidOperation
import io
from pathlib import Path
import re
import warnings

from lxml import etree
from PIL import Image, UnidentifiedImageError
import tinycss2

from .diagnostics import Diagnostic

RASTER = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}
IMAGE_SUFFIXES = frozenset((*RASTER, ".svg"))
MAX_IMAGE_BYTES = 32 * 1024 * 1024
MAX_SVG_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 16 * 1024 * 1024
SVG_NS = "http://www.w3.org/2000/svg"
XML_NS = "http://www.w3.org/XML/1998/namespace"
SVG_TAGS = frozenset("""
svg g defs symbol use path rect circle ellipse line polyline polygon
text tspan textPath title desc metadata style clipPath mask marker
linearGradient radialGradient stop pattern filter feBlend feColorMatrix
feComponentTransfer feFuncR feFuncG feFuncB feFuncA feComposite
feConvolveMatrix feDiffuseLighting feDisplacementMap feDistantLight
feDropShadow feFlood feGaussianBlur feMerge feMergeNode feMorphology
feOffset fePointLight feSpecularLighting feSpotLight feTile feTurbulence
image
""".split())
CSS_FUNCTIONS = frozenset("""
rgb rgba hsl hsla hwb lab lch oklab oklch color color-mix calc min max clamp
matrix matrix3d translate translatex translatey translatez translate3d
scale scalex scaley scalez scale3d rotate rotatex rotatey rotatez rotate3d
skew skewx skewy perspective blur brightness contrast drop-shadow grayscale
hue-rotate invert opacity saturate sepia cubic-bezier steps
is where not has nth-child nth-last-child nth-of-type nth-last-of-type
""".split())
CSS_ATTRIBUTES = frozenset("""
fill stroke filter clip-path mask marker marker-start marker-mid marker-end
cursor color flood-color lighting-color stop-color style
""".split())
NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
LENGTH = re.compile(r"(" + NUMBER + r")(?:px|mm|cm|in|pt|pc|Q)?")
VIEWBOX = re.compile(r"\s*(" + NUMBER + r")(?:(?:\s*,\s*|\s+)(" + NUMBER + r")){3}\s*")

def positive_length(raw):
    match = LENGTH.fullmatch(raw.strip()) if raw else None
    if not match:
        return False
    try:
        return Decimal(match.group(1)).is_finite() and Decimal(match.group(1)) > 0
    except InvalidOperation:
        return False

def valid_viewbox(raw):
    if not raw or not VIEWBOX.fullmatch(raw):
        return False
    try:
        values = [Decimal(x) for x in re.findall(NUMBER, raw)]
        return len(values) == 4 and all(v.is_finite() for v in values) and values[2] > 0 and values[3] > 0
    except InvalidOperation:
        return False

def raster_checks(data, suffix, max_dimension, emit):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=list(set(RASTER.values()))) as image:
                if image.format != RASTER[suffix]:
                    emit("IMAGE_FORMAT", f"Detected {image.format}, expected {RASTER[suffix]}")
                    return
                width, height = image.size
                if width <= 0 or height <= 0 or width * height > MAX_PIXELS:
                    emit("IMAGE_PIXEL_LIMIT", "Image exceeds library pixel budget", "integrity")
                    return
                if max_dimension and max(width, height) > max_dimension:
                    emit("GDTF_IMAGE_DIMENSIONS",
                         f"{width} x {height} exceeds GDTF 1.2 maximum {max_dimension} x {max_dimension}",
                         "semantic")
                if getattr(image, "n_frames", 1) != 1:
                    emit("IMAGE_ANIMATED_UNSUPPORTED", "Only static raster images are covered",
                         "coverage")
                    return
                image.verify()
            # verify() alone does not decode all formats.
            with Image.open(io.BytesIO(data), formats=[RASTER[suffix]]) as image:
                image.load()
    except (OSError, ValueError, SyntaxError, UnidentifiedImageError,
            Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        emit("IMAGE_DECODE", str(exc), "integrity")

def svg_checks(data, emit):
    # Use the same XML safety policy as packaged documents.
    from .xml_schema import parse_xml
    try:
        root = parse_xml(data)
    except (ValueError, OSError, etree.LxmlError) as exc:
        emit("SVG_XML", str(exc), "integrity")
        return
    if root.tag != f"{{{SVG_NS}}}svg":
        emit("SVG_ROOT", "Expected an SVG namespace root")
        return
    if root.getroottree().xpath("//processing-instruction()"):
        emit("SVG_PROCESSING_INSTRUCTION", "Processing instructions are not allowed", "integrity")

    vb = root.get("viewBox")
    if vb is not None and not valid_viewbox(vb):
        emit("SVG_VIEWBOX", "viewBox must contain four finite values with positive width and height")
    elif vb is None and not (positive_length(root.get("width")) and positive_length(root.get("height"))):
        emit("SVG_SIZE", "Supply a valid viewBox or positive absolute width and height", "publication")

    ids = set()
    references = set()
    def fragment(raw):
        if not raw.startswith("#") or len(raw) == 1 or any(c.isspace() for c in raw):
            emit("SVG_EXTERNAL_REFERENCE", f"Only local fragment references are allowed: {raw[:160]!r}",
                 "integrity")
        else:
            references.add(raw[1:])

    def inspect_tokens(tokens):
        # Iterative token traversal avoids recursive CSS evaluation.
        stack = list(tokens)
        while stack:
            token = stack.pop()
            if token.type == "error":
                emit("SVG_CSS_PARSE", "Malformed CSS token", "integrity")
            elif token.type == "at-keyword":
                emit("SVG_CSS_AT_RULE", "CSS at-rules are outside the static symbol policy", "publication")
            elif token.type == "url":
                fragment(token.value)
            elif token.type == "function":
                if token.lower_name == "url":
                    args = [t for t in token.arguments if t.type not in ("whitespace", "comment")]
                    if len(args) == 1 and args[0].type == "string":
                        fragment(args[0].value)
                    else:
                        emit("SVG_EXTERNAL_REFERENCE", "Unsupported CSS URL expression", "integrity")
                elif token.lower_name not in CSS_FUNCTIONS:
                    emit("SVG_CSS_FUNCTION", f"Unsupported CSS function {token.lower_name!r}", "publication")
                else:
                    stack.extend(token.arguments)
            elif hasattr(token, "content") and token.content is not None:
                stack.extend(token.content)

    def declarations(text):
        for item in tinycss2.parse_declaration_list(text, skip_comments=True, skip_whitespace=True):
            if item.type != "declaration":
                emit("SVG_CSS_PARSE", "Only ordinary CSS declarations are supported", "publication")
            else:
                if item.lower_name in ("behavior", "-moz-binding"):
                    emit("SVG_ACTIVE_CONTENT", "Active CSS property", "integrity")
                inspect_tokens(item.value)

    for node in root.iter():
        if not isinstance(node.tag, str):
            continue
        tag = etree.QName(node)
        if tag.namespace != SVG_NS or tag.localname not in SVG_TAGS:
            emit("SVG_UNSUPPORTED_ELEMENT", f"Unsupported static SVG element {node.tag!r}", "publication")
        if node.get("id") is not None:
            identifier = node.get("id")
            if identifier in ids:
                emit("SVG_DUPLICATE_ID", f"Duplicate SVG ID {identifier!r}")
            ids.add(identifier)
        for key, value in node.attrib.items():
            attr = etree.QName(key)
            name = attr.localname
            if name.lower().startswith("on") or (attr.namespace == XML_NS and name == "base"):
                emit("SVG_ACTIVE_CONTENT", f"Forbidden attribute {key!r}", "integrity")
            elif name.lower() in ("href", "src"):
                fragment(value)
            elif name == "style":
                declarations(value)
            elif name in CSS_ATTRIBUTES:
                inspect_tokens(tinycss2.parse_component_value_list(value))
        if tag.namespace == SVG_NS and tag.localname == "style":
            for rule in tinycss2.parse_stylesheet("".join(node.itertext()), skip_comments=True, skip_whitespace=True):
                if rule.type != "qualified-rule":
                    emit("SVG_CSS_AT_RULE", "Only ordinary CSS rules are supported", "publication")
                    continue
                inspect_tokens(rule.prelude)
                declarations(rule.content)
    for identifier in sorted(references - ids):
        emit("SVG_REFERENCE_MISSING", f"Missing local fragment #{identifier}")

def validate_image(data, suffix, label, max_dimension=None):
    diagnostics = []
    def emit(code, message, category="structure"):
        diagnostics.append(Diagnostic(code, category, label, message))
    suffix = suffix.lower()
    if suffix not in IMAGE_SUFFIXES:
        emit("IMAGE_UNSUPPORTED", f"Unsupported image extension {suffix!r}", "coverage")
        return diagnostics
    limit = MAX_SVG_BYTES if suffix == ".svg" else MAX_IMAGE_BYTES
    if len(data) > limit:
        emit("IMAGE_BYTE_LIMIT", f"Image exceeds {limit} byte safety limit", "integrity")
        return diagnostics
    if suffix == ".svg":
        try:
            svg_checks(data, emit)
        except (ValueError, RecursionError, OverflowError) as exc:
            emit("SVG_PARSE_LIMIT", str(exc), "integrity")
    else:
        raster_checks(data, suffix, max_dimension, emit)
    return diagnostics

def validate_image_file(path, label=None, max_dimension=None):
    label = label or str(path)
    suffix = path.suffix.lower()
    limit = MAX_SVG_BYTES if suffix == ".svg" else MAX_IMAGE_BYTES
    try:
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected a regular file, not a symlink")
        with path.open("rb") as stream:
            data = stream.read(limit + 1)
        return validate_image(data, suffix, label, max_dimension)
    except (OSError, ValueError) as exc:
        return [Diagnostic("IMAGE_READ", "integrity", label, str(exc))]
