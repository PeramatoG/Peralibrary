"""Read-only validation of packaged resource references and nested assets."""
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
import tempfile
import time
import zipfile
import zlib

from .diagnostics import Diagnostic
from .gltf import validate_gltf
from .legacy3ds import validate_3ds
from .images import IMAGE_SUFFIXES, validate_image, MAX_IMAGE_BYTES, MAX_SVG_BYTES
from .safety import safe_parts, MAX_TOTAL

MODEL_DIRS = (
    ("gltf", "glb"), ("gltf_low", "glb"), ("gltf_high", "glb"),
    ("3ds", "3ds"), ("3ds_low", "3ds"), ("3ds_high", "3ds"),
    ("svg", "svg"), ("svg_side", "svg"), ("svg_front", "svg"),
)

@dataclass
class Budget:
    remaining: int = MAX_TOTAL
    models: int = 0
    packages: int = 0
    images: int = 0
    deadline: float = field(default_factory=lambda: time.monotonic() + 180)

    def check(self):
        if time.monotonic() > self.deadline:
            raise ValueError("Embedded validation time budget exceeded")

def stage(archive, directory, budget):
    """Stage only previously integrity-checked files in a private directory."""
    entries = [item for item in archive.infolist() if not item.is_dir()]
    # The archive's declared size was reserved before its integrity check.
    result = {}
    for item in entries:
        budget.check()
        target = directory.joinpath(*safe_parts(item.filename))
        target.parent.mkdir(parents=True, exist_ok=True)
        actual = 0
        with archive.open(item) as source, target.open("xb") as output:
            while chunk := source.read(1024 * 1024):
                budget.check()
                actual += len(chunk)
                if actual > item.file_size:
                    raise ValueError("Unexpected decompressed size")
                output.write(chunk)
        if actual != item.file_size:
            raise ValueError("Unexpected decompressed size")
        result[item.filename] = target
    return result

def validate_embedded(path, root, kind, label, schema_root, budget=None):
    # Local import avoids a module initialization cycle.
    from .xml_schema import validate_package, parse_xml, MAX_XML
    budget = budget or Budget()
    diagnostics = []
    def add(code, message, member=None, category="integrity", severity="error"):
        location = f"{label}!/{member}" if member else label
        diagnostics.append(Diagnostic(code, category, location, message, severity))

    try:
        budget.check()
        with zipfile.ZipFile(path) as archive:
            names = {item.filename for item in archive.infolist() if not item.is_dir()}

            def require(name, description, root_only=False):
                try:
                    parts = safe_parts(name)
                    if root_only and len(parts) != 1:
                        raise ValueError("Direct MVR resource references must be at archive root")
                except ValueError as exc:
                    add("RESOURCE_PATH", f"{description}: {name!r}: {exc}")
                    return False
                if name not in names:
                    add("RESOURCE_MISSING", f"{description}: missing exact archive entry {name!r}")
                    return False
                return True

            models = set()
            nested = {}
            gdtf_limited_images = set()
            if kind == "gdtf":
                fixture = root.find("FixtureType")
                def resource_stem(raw, description):
                    try:
                        if len(safe_parts(raw)) != 1:
                            raise ValueError("Expected resource name without folder")
                        return True
                    except ValueError as exc:
                        add("RESOURCE_PATH", f"{description}: {raw!r}: {exc}")
                        return False
                thumb = fixture.get("Thumbnail")
                if thumb and resource_stem(thumb, "Thumbnail"):
                    if not any(f"{thumb}.{ext}" in names for ext in ("png", "svg")):
                        add("RESOURCE_MISSING", f"Thumbnail {thumb!r} has no PNG or SVG")
                    if f"{thumb}.png" in names:
                        gdtf_limited_images.add(f"{thumb}.png")
                for slot in fixture.findall("Wheels/Wheel/Slot"):
                    media = slot.get("MediaFileName")
                    if media and resource_stem(media, "Wheel media"):
                        if require(f"wheels/{media}.png", "Wheel media"):
                            gdtf_limited_images.add(f"wheels/{media}.png")
                for model in fixture.findall("Models/Model"):
                    raw = model.get("File")
                    if not raw or not resource_stem(raw, "Model"):
                        continue
                    candidates = [f"models/{folder}/{raw}.{ext}" for folder, ext in MODEL_DIRS]
                    matches = [name for name in candidates if name in names]
                    if not matches:
                        add("RESOURCE_MISSING", f"Model {raw!r} has no recognized model or symbol file")
                # Validate all declared-format embedded 3D models, even unused LODs.
                folders = {f"models/{folder}": ext for folder, ext in MODEL_DIRS}
                for name in names:
                    p = PurePosixPath(name)
                    ext = folders.get(str(p.parent))
                    if ext in ("glb", "3ds") and p.suffix.lower() == "." + ext:
                        models.add(name)
            else:
                scene = root.find("Scene")
                for geo in scene.iter("Geometry3D"):
                    name = geo.get("fileName", "")
                    if name and not PurePosixPath(name).suffix:
                        name += ".3ds"
                    if require(name, "Geometry3D", True):
                        if PurePosixPath(name).suffix.lower() not in (".3ds", ".glb", ".gltf"):
                            add("MVR_GEOMETRY_FORMAT", f"Unsupported MVR 1.6 geometry format {name!r}", name, "semantic")
                        else:
                            models.add(name)
                for spec in scene.iter("GDTFSpec"):
                    name = spec.text or ""
                    # The prose requires extensions but its examples omit .gdtf.
                    # Accept exact legacy stem resolution with a review warning.
                    if name and not name.lower().endswith(".gdtf") and name + ".gdtf" in names:
                        add("MVR_GDTF_STEM", f"Extensionless GDTFSpec {name!r}; resolved .gdtf",
                            category="compatibility", severity="warning")
                        name += ".gdtf"
                    if require(name, "GDTFSpec", True):
                        if not name.lower().endswith(".gdtf"):
                            add("MVR_GDTF_FORMAT", f"Expected a GDTF file: {name!r}", name, "semantic")
                            continue
                        mode = spec.getparent().find("GDTFMode")
                        nested.setdefault(name, []).append(mode.text or "" if mode is not None else None)
                for source in scene.iter("Source"):
                    if source.get("type") == "File":
                        require(source.text or "", "File source", True)
                for gobo in scene.iter("Gobo"):
                    require(gobo.text or "", "Gobo", True)
                if any(True for _ in scene.iter("Overwrite")):
                    require("Universal.gdtt", "Overwrite template", True)
                if "Universal.gdtt" in names:
                    add("MVR_TEMPLATE_UNVERIFIED", "Universal.gdtt template validation is not implemented",
                        "Universal.gdtt", "coverage", "warning")
                for name in names:
                    p = PurePosixPath(name)
                    if len(p.parts) == 1 and p.suffix.lower() == ".gdtf":
                        nested.setdefault(name, [])
                    if len(p.parts) == 1 and p.suffix.lower() in (".glb", ".gltf", ".3ds"):
                        models.add(name)

            for name in sorted(names):
                suffix = PurePosixPath(name).suffix.lower()
                recognized = (name == ("description.xml" if kind == "gdtf" else "GeneralSceneDescription.xml")
                              or name in models or name in nested or suffix in IMAGE_SUFFIXES
                              or (kind == "mvr" and (suffix == ".bin" or name == "Universal.gdtt")))
                if not recognized:
                    add("RESOURCE_FORMAT_UNVERIFIED", f"Embedded resource type or location not covered: {name!r}",
                        name, "coverage", "warning")
                if suffix not in IMAGE_SUFFIXES:
                    continue
                budget.check()
                budget.images += 1
                if budget.images > 256:
                    raise ValueError("Embedded image count budget exceeded")
                limit = MAX_SVG_BYTES if suffix == ".svg" else MAX_IMAGE_BYTES
                with archive.open(name) as stream:
                    data = stream.read(limit + 1)
                dimensions = 1024 if name in gdtf_limited_images else None
                diagnostics.extend(validate_image(data, suffix, f"{label}!/{name}", dimensions))

            raw_buffers = {name for name in names if PurePosixPath(name).suffix.lower() == '.bin'} if kind == 'mvr' else set()
            if not models and not nested:
                for name in sorted(raw_buffers):
                    add('RESOURCE_BUFFER_UNVERIFIED', 'No model references this buffer', name, 'coverage', 'warning')
                return diagnostics
            with tempfile.TemporaryDirectory(prefix="peralibrary-") as temp:
                staged = stage(archive, Path(temp), budget)
                used_resources = set()
                for name in sorted(models):
                    budget.check()
                    budget.models += 1
                    if budget.models > 128:
                        raise ValueError("Embedded model count budget exceeded")
                    model_path = staged[name]
                    if model_path.suffix.lower() == ".3ds":
                        diagnostics.extend(validate_3ds(model_path, f"{label}!/{name}"))
                        continue
                    # GDTF GLB is self-contained; MVR glTF may reference archive files.
                    allowed = [] if kind == "gdtf" else list(staged.values())
                    diagnostics.extend(validate_gltf(model_path, f"{label}!/{name}",
                                                     allowed=allowed, mvr_geometry=kind == "mvr",
                                                     resource_paths=used_resources))
                for name in sorted(raw_buffers):
                    if staged[name].resolve() not in used_resources:
                        add('RESOURCE_BUFFER_UNVERIFIED', 'No validated model resolved this buffer', name, 'coverage', 'warning')
                for name, modes in sorted(nested.items()):
                    budget.check()
                    budget.packages += 1
                    if budget.packages > 128:
                        raise ValueError("Nested GDTF count budget exceeded")
                    inner_label = f"{label}!/{name}"
                    issues = validate_package(staged[name], inner_label, schema_root, budget)
                    diagnostics.extend(issues)
                    if any(d.severity == "error" for d in issues):
                        continue
                    with zipfile.ZipFile(staged[name]) as inner:
                        with inner.open("description.xml") as source:
                            data = source.read(MAX_XML + 1)
                    if len(data) > MAX_XML:
                        raise ValueError("Nested XML limit exceeded")
                    fixture = parse_xml(data).find("FixtureType")
                    available = {m.get("Name") for m in fixture.findall("DMXModes/DMXMode")}
                    for mode in sorted({m for m in modes if m is not None}):
                        if mode not in available:
                            add("MVR_GDTF_MODE_MISSING", f"Mode {mode!r} does not exist in embedded GDTF", name, "semantic")
    except (OSError, ValueError, EOFError, RuntimeError, KeyError, zipfile.BadZipFile, zlib.error) as exc:
        add("RESOURCE_VALIDATION_LIMIT_OR_READ", str(exc))
    return diagnostics
