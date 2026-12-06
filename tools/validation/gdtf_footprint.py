"""GDTF 1.2 addressing with bounded, bottom-up reference expansion."""
from collections import defaultdict
from dataclasses import dataclass, field
import re

from .diagnostics import Diagnostic
from .gdtf_dmx import INT_MAX

GEOMETRY_TAGS = frozenset("""
Geometry Axis FilterBeam FilterColor FilterGobo FilterShaper Beam
MediaServerLayer MediaServerCamera MediaServerMaster Display Laser
GeometryReference WiringObject Inventory Structure Support Magnet
""".split())
MAX_WORK = 500_000
MAX_REFERENCE_DEPTH = 64

@dataclass
class Work:
    remaining: int = MAX_WORK

    def spend(self, count=1):
        self.remaining -= count
        if self.remaining < 0:
            raise OverflowError("Footprint evaluation budget exceeded")

@dataclass
class Footprint:
    addresses: dict = field(default_factory=dict)
    diagnostics: list = field(default_factory=list)
    complete: bool = True

    @property
    def by_break(self):
        return {br: max(offsets) for br, offsets in sorted(self.addresses.items()) if offsets}

    def as_dict(self, mode):
        return {"mode": mode.get("Name"), "geometry": mode.get("Geometry"),
                "complete": self.complete,
                "breaks": [{"break": br, "footprint": max(offsets),
                            "occupied_bytes": len(offsets),
                            "unoccupied_bytes": max(offsets) - len(offsets)}
                           for br, offsets in sorted(self.addresses.items()) if offsets]}

def geometry_nodes(root, work):
    stack = [root]
    nodes = []
    while stack:
        node = stack.pop()
        work.spend()
        nodes.append(node)
        stack.extend(reversed([child for child in node if child.tag in GEOMETRY_TAGS]))
    return nodes

def mapping_offset(raw):
    # The normative DMXAddress also admits Universe.Address; the pinned XSD
    # currently rejects dotted values. Keep the evaluator itself capable.
    if re.fullmatch(r"[0-9]+\.[0-9]+", raw):
        universe, address = map(int, raw.split("."))
        if universe < 1 or not 1 <= address <= 512:
            raise ValueError("Invalid universe/address")
        offset = (universe - 1) * 512 + address
    else:
        offset = int(raw)
    if not 1 <= offset <= INT_MAX:
        raise ValueError("Invalid mapping offset")
    return offset

def calculate_footprint(fixture, mode, label, work=None):
    """Expand child definitions before applying each containing reference's mapping.

    Addresses on a reference node itself are local to its containing definition,
    except Overwrite, which joins the referenced definition's Overwrite group.
    The latter is a documented interpretation, not an explicit normative example.
    """
    result = Footprint()
    work = work if work is not None else Work()
    def report(code, message, category="coverage", severity="warning"):
        result.diagnostics.append(Diagnostic(code, category, label,
            f"DMXMode {mode.get('Name')!r}: {message}", severity))

    def unresolved(message):
        result.complete = False
        report("GDTF_FOOTPRINT_UNRESOLVED", message)

    def geometry_error(code, message):
        result.complete = False
        report(code, message, "semantic", "error")

    try:
        root_name = mode.get("Geometry")
        if root_name is None:
            result.complete = False
            return result
        roots = defaultdict(list)
        for node in fixture.findall("Geometries/*"):
            if node.tag in GEOMETRY_TAGS:
                work.spend()
                roots[node.get("Name")].append(node)
        if len(roots[root_name]) != 1:
            geometry_error("GDTF_MODE_GEOMETRY", f"Mode geometry {root_name!r} must resolve uniquely to a top-level geometry")
            return result

        # Visit definitions once for identity resolution and cycle detection.
        definitions = {}
        visiting = set()
        names = defaultdict(set)
        def discover(name, depth):
            work.spend()
            if depth > MAX_REFERENCE_DEPTH:
                raise OverflowError("Reference depth budget exceeded")
            if name in visiting:
                unresolved(f"GeometryReference cycle at {name!r}")
                return False
            if name in definitions:
                return True
            if len(roots[name]) != 1:
                unresolved(f"Reference target {name!r} is missing or ambiguous")
                return False
            visiting.add(name)
            nodes = geometry_nodes(roots[name][0], work)
            for node in nodes:
                names[node.get("Name")].add(node)
                if node.tag == "GeometryReference" and not discover(node.get("Geometry"), depth + 1):
                    return False
            visiting.remove(name)
            definitions[name] = nodes
            return True

        if not discover(root_name, 0):
            return result
        channels = defaultdict(list)
        for channel in mode.findall("DMXChannels/DMXChannel"):
            work.spend()
            name = channel.get("Geometry")
            if name not in names:
                geometry_error("GDTF_CHANNEL_GEOMETRY", f"Channel geometry {name!r} is not reachable in this mode")
                continue
            if len(names[name]) != 1:
                unresolved(f"Channel geometry {name!r} refers to distinct geometry definitions")
                continue
            raw = channel.get("Offset", "None")
            if raw == "None":
                continue
            try:
                offsets = tuple(int(part) for part in raw.split(","))
                br = channel.get("DMXBreak", "1")
                br = br if br == "Overwrite" else int(br)
            except ValueError:
                unresolved("Invalid local offset or break; see local DMX diagnostics")
                continue
            if (not offsets or min(offsets) < 1 or max(offsets) > INT_MAX
                    or len(set(offsets)) != len(offsets)
                    or (br != "Overwrite" and not 1 <= br <= INT_MAX)):
                unresolved("Invalid local offset or break; see local DMX diagnostics")
                continue
            work.spend(len(offsets))
            channels[next(iter(names[name]))].extend((br, offset) for offset in offsets)

        # A definition's result consists of local addresses, including child
        # references already mapped into its local break space. Cache only the
        # local definition, not the transformed instances.
        cache = {}
        def expand(name, depth):
            work.spend()
            if depth > MAX_REFERENCE_DEPTH:
                raise OverflowError("Reference depth budget exceeded")
            if name in cache:
                return cache[name]
            physical = []
            for node in definitions[name]:
                own = channels.get(node, ())
                work.spend(len(own))
                if node.tag != "GeometryReference":
                    physical.extend(own)
                    continue
                target = expand(node.get("Geometry"), depth + 1)
                work.spend(len(target))
                # Numeric channels defined on the reference node belong to
                # the containing scope, not the referenced definition.
                physical.extend(item for item in own if item[0] != "Overwrite")
                source = list(target)
                source.extend(item for item in own if item[0] == "Overwrite")
                if not source:
                    continue
                source_breaks = sorted({br for br, _ in source if br != "Overwrite"})
                if any(br == "Overwrite" for br, _ in source):
                    source_breaks.append("Overwrite")
                mappings = node.findall("Break")
                if len(mappings) != len(source_breaks):
                    unresolved(f"Reference {node.get('Name')!r}: {len(mappings)} Break entries for {len(source_breaks)} source breaks")
                    continue
                mapped = {}
                try:
                    for br, mapping in zip(source_breaks, mappings):
                        target_break = int(mapping.get("DMXBreak", "1"))
                        if not 1 <= target_break <= 255:
                            raise ValueError("Invalid target break")
                        mapped[br] = (target_break, mapping_offset(mapping.get("DMXOffset", "1")) - 1)
                except ValueError:
                    unresolved(f"Reference {node.get('Name')!r}: unsupported or invalid Break mapping")
                    continue
                work.spend(len(source))
                for br, offset in source:
                    target_break, delta = mapped[br]
                    effective = offset + delta
                    if effective > INT_MAX:
                        unresolved("Effective address exceeds supported integer range")
                        break
                    physical.append((target_break, effective))
            cache[name] = physical
            return physical

        occupied = defaultdict(set)
        collisions = set()
        physical = expand(root_name, 0)
        work.spend(len(physical))
        for br, offset in physical:
            if br == "Overwrite":
                unresolved("Overwrite channel has no enclosing reference mapping")
                continue
            if offset in occupied[br]:
                collisions.add(br)
            occupied[br].add(offset)
        if result.complete:
            result.addresses = dict(occupied)
            for br in sorted(collisions):
                report("GDTF_EFFECTIVE_DMX_OVERLAP",
                       f"Multiple physical channel instances occupy a common byte in break {br}; review intended behavior",
                       "quality")
    except OverflowError as exc:
        unresolved(str(exc))
    return result

def validate_footprints(fixture, label, reports=None):
    diagnostics = []
    work = Work()
    for mode in fixture.findall("DMXModes/DMXMode"):
        result = calculate_footprint(fixture, mode, label, work)
        diagnostics.extend(result.diagnostics)
        if reports is not None:
            reports.append(result.as_dict(mode))
        # Subsequent modes must be marked incomplete rather than omitted.
    return diagnostics
