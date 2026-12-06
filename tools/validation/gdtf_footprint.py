"""Conservative GDTF 1.2 addressing for direct and single-level instances."""
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .diagnostics import Diagnostic
from .gdtf_dmx import INT_MAX

GEOMETRY_TAGS = frozenset("""
Geometry Axis FilterBeam FilterColor FilterGobo FilterShaper Beam
MediaServerLayer MediaServerCamera MediaServerMaster Display Laser
GeometryReference WiringObject Inventory Structure Support Magnet
""".split())
MAX_WORK = 500_000  # shared byte/instance processing budget per fixture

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

def geometry_nodes(root, work):
    stack = [root]
    nodes = []
    while stack:
        node = stack.pop()
        work.spend()
        nodes.append(node)
        stack.extend(reversed([child for child in node if child.tag in GEOMETRY_TAGS]))
    return nodes

def calculate_footprint(fixture, mode, label, work=None):
    """Return only established byte addresses; no guesses for unresolved modes."""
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
        # XSD requires Geometry. Synthetic partial documents used for other
        # semantic tests may omit it; the footprint is not evaluated then.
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
        direct = geometry_nodes(roots[root_name][0], work)
        direct_names = Counter(n.get("Name") for n in direct if n.tag != "GeometryReference")
        references = [n for n in direct if n.tag == "GeometryReference"]
        reference_names = {n.get("Name") for n in references}

        # Cache definition subtrees, not their instances.
        definitions = {}
        instances = []
        for ref in references:
            target = ref.get("Geometry")
            if len(roots[target]) != 1:
                unresolved(f"Reference {ref.get('Name')!r} has no unique top-level target")
                return result
            if target not in definitions:
                nodes = geometry_nodes(roots[target][0], work)
                if any(n.tag == "GeometryReference" for n in nodes):
                    unresolved("Nested geometry references require further mapping support; no footprint inferred")
                    return result
                definitions[target] = Counter(n.get("Name") for n in nodes)
            instances.append((ref, definitions[target]))
        reachable = set(direct_names) | reference_names
        ambiguous = {name for name, count in direct_names.items() if count > 1}
        for names in definitions.values():
            work.spend(len(names))
            reachable.update(names)
            ambiguous.update(name for name, count in names.items() if count > 1)

        channels = defaultdict(list)
        for channel in mode.findall("DMXChannels/DMXChannel"):
            work.spend()
            name = channel.get("Geometry")
            if name not in reachable:
                geometry_error("GDTF_CHANNEL_GEOMETRY", f"Channel geometry {name!r} is not reachable in this mode")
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
            if name in reference_names:
                unresolved(f"Physical channel targets reference node {name!r} directly")
                continue
            if name in ambiguous:
                unresolved(f"Channel geometry name {name!r} is ambiguous within a definition")
                continue
            channels[name].append((br, offsets))

        occupied = defaultdict(set)
        collisions = set()
        def occupy(br, offsets, delta):
            work.spend(len(offsets))
            for offset in offsets:
                effective = offset + delta
                if effective > INT_MAX:
                    unresolved("Effective address exceeds supported integer range")
                    return
                if effective in occupied[br]:
                    collisions.add(br)
                occupied[br].add(effective)

        for name in sorted(direct_names):
            for br, offsets in channels.get(name, ()):
                if br == "Overwrite":
                    unresolved(f"Overwrite channel {name!r} has no reference mapping")
                    continue
                occupy(br, offsets, 0)
        for ref, names in instances:
            work.spend(len(names))
            work.spend(sum(len(channels.get(name, ())) for name in names))
            physical = [channel for name in names for channel in channels.get(name, ())]
            if not physical:
                continue
            source_breaks = sorted({br for br, _ in physical if br != "Overwrite"})
            if any(br == "Overwrite" for br, _ in physical):
                source_breaks.append("Overwrite")
            mappings = ref.findall("Break")
            if len(mappings) != len(source_breaks):
                unresolved(f"Reference {ref.get('Name')!r}: {len(mappings)} Break entries for {len(source_breaks)} source breaks")
                continue
            mapped = {}
            try:
                for source, mapping in zip(source_breaks, mappings):
                    target = int(mapping.get("DMXBreak", "1"))
                    offset = int(mapping.get("DMXOffset", "1"))
                    if not 1 <= target <= 255 or not 1 <= offset <= INT_MAX:
                        raise ValueError("Invalid mapping")
                    mapped[source] = (target, offset - 1)
            except ValueError:
                unresolved(f"Reference {ref.get('Name')!r}: unsupported or invalid Break mapping")
                continue
            for source, offsets in physical:
                target, delta = mapped[source]
                occupy(target, offsets, delta)

        # Overlap may be intentional or indicate a profile issue; do not make
        # a blanket claim of normative invalidity. Never report a complete
        # footprint from partially resolved addressing.
        if result.complete:
            result.addresses = dict(occupied)
            for br in sorted(collisions):
                report("GDTF_EFFECTIVE_DMX_OVERLAP",
                       f"Multiple physical channel instances occupy a common byte in break {br}; review intended behavior",
                       "quality")
    except OverflowError as exc:
        unresolved(str(exc))
    return result

def validate_footprints(fixture, label):
    diagnostics = []
    work = Work()
    for mode in fixture.findall("DMXModes/DMXMode"):
        result = calculate_footprint(fixture, mode, label, work)
        diagnostics.extend(result.diagnostics)
        if work.remaining < 0:
            break
    return diagnostics
