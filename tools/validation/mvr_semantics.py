"""Selected MVR 1.6 semantic checks against the published specification."""
from collections import Counter, defaultdict, deque
from decimal import Decimal, InvalidOperation
import re
import uuid

from .diagnostics import Diagnostic

SPEC = "MVR 1.6 / DIN SPEC 15801:2023-12"
OBJECT_TYPES = frozenset({
    "SceneObject", "GroupObject", "FocusPoint", "Fixture", "Support",
    "Truss", "VideoScreen", "Projector",
})
DEFINITION_TYPES = frozenset({"Class", "Position", "Symdef", "MappingDefinition"})
UUID_PATTERN = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
FLOAT_PATTERN = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
TRIPLE = r"\{\s*(" + FLOAT_PATTERN + r")\s*,\s*(" + FLOAT_PATTERN + r")\s*,\s*(" + FLOAT_PATTERN + r")\s*\}"
MATRIX_PATTERN = re.compile(r"\s*" + (TRIPLE + r"\s*") * 4)
IDENTITY_BASIS = (1,0,0,0,1,0,0,0,1)

def uuid_key(value):
    """Canonical textual identity; never rewrite source identifiers."""
    if value is None or not UUID_PATTERN.fullmatch(value):
        return None
    key = uuid.UUID(value)
    return key.hex if key.int else None

def matrix_values(raw):
    match = MATRIX_PATTERN.fullmatch(raw or "")
    if not match:
        raise ValueError("Expected four triples of finite decimal values")
    try:
        values = tuple(Decimal(item) for item in match.groups())
    except InvalidOperation as exc:
        raise ValueError("Invalid matrix number") from exc
    if not all(item.is_finite() for item in values):
        raise ValueError("Non-finite matrix component")
    return values

def validate_mvr_semantics(root, label):
    diagnostics = []
    def report(code, element, message, section, category="semantic"):
        location = element.getroottree().getpath(element)
        diagnostics.append(Diagnostic(code, category, label,
            f"line {element.sourceline}, {location}: {message} ({SPEC}, {section})"))

    for name in ("provider", "providerVersion"):
        if name not in root.attrib:
            report("MVR_PROVIDER_REQUIRED", root, f"Missing required {name}", "Table 2")

    scene = root.find("Scene")
    if scene is None:
        return diagnostics

    # Only inspect standard scene definitions and nodes. UserData is opaque.
    nodes = []
    definitions = [n for n in scene.findall("AUXData/*") if n.tag in DEFINITION_TYPES]
    layers = scene.findall("Layers/Layer")
    objects = []
    pending = deque(n for layer in layers for n in layer.findall("ChildList/*")
                    if n.tag in OBJECT_TYPES)
    while pending:
        obj = pending.popleft()
        objects.append(obj)
        pending.extend(n for n in obj.findall("ChildList/*") if n.tag in OBJECT_TYPES)
    nodes.extend(definitions)
    nodes.extend(layers)
    nodes.extend(objects)
    symbols = [s for obj in objects for s in obj.findall("Geometries/Symbol")]
    symbols.extend(s for d in definitions if d.tag == "Symdef" for s in d.findall("ChildList/Symbol"))
    nodes.extend(symbols)

    identities = defaultdict(list)
    for node in nodes:
        key = uuid_key(node.get("uuid"))
        if key is None:
            report("MVR_UUID_INVALID", node, "Required UUID is missing, malformed or nil", "UUID value type")
            continue
        if key in identities:
            report("MVR_UUID_DUPLICATE", node, f"Duplicate identity {node.get('uuid')!r}", "File Format Definition, persistent unique IDs")
        identities[key].append(node)

    def resolve(node, raw, expected, field, section):
        key = uuid_key(raw)
        if key is None:
            report("MVR_REFERENCE_UUID", node, f"{field} is not a non-nil UUID: {raw!r}", section)
            return None
        targets = identities.get(key, [])
        if len(targets) != 1:
            report("MVR_REFERENCE_TARGET", node, f"{field} must resolve uniquely: {raw!r}", section)
            return None
        target = targets[0]
        if target.tag not in expected:
            report("MVR_REFERENCE_TYPE", node,
                   f"{field} points to {target.tag}, expected {' or '.join(sorted(expected))}", section)
            return None
        return target

    multipatch = {}
    for obj in objects:
        # Optional means absent, not a nil UUID when the element is present.
        for child_name, target_type, section in (
            ("Classing", "Class", "Class"),
            ("Position", "Position", "Position"),
            ("Focus", "FocusPoint", "Fixture"),
        ):
            child = obj.find(child_name)
            if child is not None:
                resolve(child, child.text, {target_type}, child_name, section)
        for mapping in obj.findall("Mappings/Mapping"):
            resolve(mapping, mapping.get("linkedDef"), {"MappingDefinition"}, "linkedDef", "Table 63")
        for connection in obj.findall("Connections/Connection"):
            target = resolve(connection, connection.get("toObject"), OBJECT_TYPES, "toObject", "Connection")
            if target is obj:
                report("MVR_CONNECTION_SELF", connection, "Connection must point to another object", "Connection")

        if obj.find("FixtureTypeId") is not None:
            report("MVR_LEGACY_FIXTURE_TYPE_ID", obj.find("FixtureTypeId"),
                   "FixtureTypeId is not part of MVR 1.6", "Parametric object definitions")
        if obj.find("GDTFSpec") is not None and obj.find("GDTFMode") is None:
            report("MVR_GDTF_MODE_REQUIRED", obj, "GDTFMode is mandatory when GDTFSpec is defined", "Parametric object definitions")
        parent = obj.get("multipatch")
        if parent:
            target = resolve(obj, parent, OBJECT_TYPES - {"GroupObject", "FocusPoint"},
                             "multipatch", "Parametric object definitions and Annex A")
            if target is not None:
                multipatch[obj] = target
            for field in ("FixtureID", "FixtureIDNumeric", "CustomId"):
                child = obj.find(field)
                if child is not None and (child.text or "").strip():
                    report("MVR_MULTIPATCH_ID", child,
                           f"{field} is inherited from the multipatch parent",
                           "Parametric object definitions and Annex A")
        # ChildList is optional in the published 1.6 tables, including Fixture.
        seen_breaks = set()
        for address in obj.findall("Addresses/Address"):
            try:
                # The XSD uses nonnegative integers; omitted break defaults to zero.
                br = int(address.get("break", "0"))
            except ValueError:
                report("MVR_ADDRESS_BREAK", address, "Invalid integer break", "Table 50")
                continue
            if br in seen_breaks:
                report("MVR_ADDRESS_BREAK_DUPLICATE", address,
                       f"Repeated DMX break {br} on the same object", "Table 50")
            seen_breaks.add(br)

    # Linear walk with a shared settled set; no recursion on untrusted graphs.
    settled = set()
    for obj in multipatch:
        chain = set()
        current = obj
        while current in multipatch and current not in settled:
            if current in chain:
                report("MVR_MULTIPATCH_CYCLE", current,
                       "Multipatch parent graph contains a cycle", "Annex A", "integrity")
                break
            chain.add(current)
            current = multipatch[current]
        settled.update(chain)

    for symbol in symbols:
        resolve(symbol, symbol.get("symdef"), {"Symdef"}, "symdef", "Table 42")

    # Symbol definition expansion must terminate; classify cycles as integrity.
    symdefs = [d for d in definitions if d.tag == "Symdef"]
    edges = {d: set() for d in symdefs}
    for definition in symdefs:
        for symbol in definition.findall("ChildList/Symbol"):
            targets = identities.get(uuid_key(symbol.get("symdef")), [])
            if len(targets) == 1 and targets[0] in edges:
                edges[definition].add(targets[0])
    incoming = Counter({node: 0 for node in symdefs})
    for targets in edges.values():
        incoming.update(targets)
    queue = deque(node for node in symdefs if incoming[node] == 0)
    count = 0
    while queue:
        node = queue.popleft()
        count += 1
        for target in edges[node]:
            incoming[target] -= 1
            if incoming[target] == 0:
                queue.append(target)
    if count != len(symdefs):
        report("MVR_SYMDEF_CYCLE", scene, "Symbol definitions cannot be expanded finitely",
               "Symdef graph", "integrity")

    for matrix in scene.iter("Matrix"):
        try:
            values = matrix_values(matrix.text)
        except ValueError as exc:
            report("MVR_MATRIX_VALUE", matrix, str(exc), "Float value type and Table 35")
            continue
        if matrix.getparent().tag == "Layer":
            if values[:9] != IDENTITY_BASIS or values[9] != 0 or values[10] != 0:
                report("MVR_LAYER_MATRIX", matrix, "Layer may only translate along Z; rotation and scale must be identity", "Table 17")
    return diagnostics
