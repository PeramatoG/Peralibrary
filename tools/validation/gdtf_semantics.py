"""Selected GDTF 1.2 rules beyond XSD 1.0; read-only."""
from collections import Counter, deque

from .diagnostics import Diagnostic
from .gdtf_dmx import validate_dmx
from .gdtf_footprint import validate_footprints

SPEC = "GDTF 1.2 / DIN SPEC 15800:2022-02"

def effective_function_name(function, index):
    name = function.get("Name")
    return name if name is not None else f"{function.get('Attribute', 'NoFeature')} {index}"

def validate_gdtf_semantics(root, label, footprint_reports=None):
    """Run after successful structural validation.

    These checks cover a subset of the rules identified in the official
    XSD header. Footprint calculation is conservative; physical values are not inferred.
    """
    diagnostics = []
    def error(code, element, message, section):
        location = element.getroottree().getpath(element)
        diagnostics.append(Diagnostic(code, "semantic", label,
            f"line {element.sourceline}, {location}: {message} ({SPEC}, {section})"))
    fixture = root.find("FixtureType")
    if fixture is None:
        return diagnostics

    # Physical property cardinality (PowerConsumption is repeatable).
    for properties in fixture.findall("PhysicalDescriptions/Properties"):
        for tag in ("OperatingTemperature", "Weight", "LegHeight"):
            for duplicate in properties.findall(tag)[1:]:
                error("GDTF_PROPERTY_CARDINALITY", duplicate,
                      f"At most one {tag} is allowed", "Properties")

    # Feature links use the group name followed by the feature name.
    features = {
        f"{group.get('Name')}.{feature.get('Name')}"
        for group in fixture.findall("AttributeDefinitions/FeatureGroups/FeatureGroup")
        for feature in group.findall("Feature")
    }
    for attribute in fixture.findall("AttributeDefinitions/Attributes/Attribute"):
        reference = attribute.get("Feature")
        if reference not in features:
            error("GDTF_FEATURE_REFERENCE", attribute,
                  f"Feature {reference!r} does not resolve", "Attribute")

    # A mode is the uniqueness scope, regardless of breaks or offsets.
    for mode in fixture.findall("DMXModes/DMXMode"):
        channel_names = set()
        logical_pairs = set()
        for channel in mode.findall("DMXChannels/DMXChannel"):
            geometry = channel.get("Geometry")
            logicals = channel.findall("LogicalChannel")
            if logicals:
                channel_name = f"{geometry}_{logicals[0].get('Attribute')}"
                if channel_name in channel_names:
                    error("GDTF_DMX_CHANNEL_NAME", channel,
                          f"Duplicate derived DMX channel name {channel_name!r}", "DMX Channel")
                channel_names.add(channel_name)
            for logical in logicals:
                attribute = logical.get("Attribute")
                pair = (geometry, attribute)
                if pair in logical_pairs:
                    error("GDTF_LOGICAL_CHANNEL_PAIR", logical,
                          f"Repeated geometry/attribute pair {pair!r}", "Logical Channel")
                logical_pairs.add(pair)
                names = set()
                for index, function in enumerate(logical.findall("ChannelFunction"), 1):
                    name = effective_function_name(function, index)
                    if name in names:
                        error("GDTF_CHANNEL_FUNCTION_NAME", function,
                              f"Repeated effective function name {name!r}", "Channel Function")
                    names.add(name)
        # Build mode-local node paths before resolving forward references.
        channel_index = Counter()
        function_index = Counter()
        channel_functions = []
        for channel in mode.findall("DMXChannels/DMXChannel"):
            logicals = channel.findall("LogicalChannel")
            if not logicals:
                continue
            channel_path = f"{channel.get('Geometry')}_{logicals[0].get('Attribute')}"
            channel_index[channel_path] += 1
            owned = Counter()
            functions = []
            for logical in logicals:
                logical_path = f"{channel_path}.{logical.get('Attribute')}"
                for index, function in enumerate(logical.findall("ChannelFunction"), 1):
                    path = f"{logical_path}.{effective_function_name(function, index)}"
                    owned[path] += 1
                    function_index[path] += 1
                    functions.append(function)
            channel_functions.append((channel, owned, functions))

        for channel, owned, functions in channel_functions:
            initial = channel.get("InitialFunction")
            if initial is not None and (owned[initial] != 1 or function_index[initial] != 1):
                error("GDTF_INITIAL_FUNCTION_REFERENCE", channel,
                      f"InitialFunction {initial!r} must resolve uniquely within its DMX channel",
                      "Table 58, DMX Channel")
            for function in functions:
                master = function.get("ModeMaster")
                if master is not None and channel_index[master] + function_index[master] != 1:
                    error("GDTF_MODE_MASTER_REFERENCE", function,
                          f"ModeMaster {master!r} must resolve uniquely to a DMX channel or channel function in this mode",
                          "Table 60, Channel Function")

        for relation in mode.findall("Relations/Relation"):
            master = relation.get("Master")
            follower = relation.get("Follower")
            if channel_index[master] != 1:
                error("GDTF_RELATION_MASTER_REFERENCE", relation,
                      f"Relation Master {master!r} must resolve uniquely to a DMX channel in this mode",
                      "Table 63, Relation")
            if function_index[follower] != 1:
                error("GDTF_RELATION_FOLLOWER_REFERENCE", relation,
                      f"Relation Follower {follower!r} must resolve uniquely to a channel function in this mode",
                      "Table 63, Relation")

    # GeometryReference targets must be top-level geometries (Table 48).
    # Construct a graph of top-level definitions, including references nested
    # inside them; repeated instances of a target are allowed.
    geometries = fixture.find("Geometries")
    if geometries is not None:
        roots = {node.get("Name"): node for node in geometries
                 if isinstance(node.tag, str) and node.get("Name") is not None}
        edges = {name: set() for name in roots}
        for name, geometry in roots.items():
            for reference in geometry.iter("GeometryReference"):
                target = reference.get("Geometry")
                if target not in roots:
                    error("GDTF_GEOMETRY_REFERENCE", reference,
                          f"GeometryReference target {target!r} is not a top-level geometry",
                          "Table 48, Geometry Reference")
                else:
                    edges[name].add(target)

        # A cyclic reference graph cannot be expanded to finite instances.
        # Treat this as a library integrity gate, not a quoted normative rule.
        incoming = Counter({name: 0 for name in roots})
        for targets in edges.values():
            incoming.update(targets)
        pending = deque(name for name in roots if incoming[name] == 0)
        visited = 0
        while pending:
            name = pending.popleft()
            visited += 1
            for target in sorted(edges[name]):
                incoming[target] -= 1
                if incoming[target] == 0:
                    pending.append(target)
        if visited != len(roots):
            diagnostics.append(Diagnostic("GDTF_GEOMETRY_REFERENCE_CYCLE",
                "integrity", label, "GeometryReference graph contains a cycle; finite expansion is impossible"))
    diagnostics.extend(validate_dmx(fixture, label))
    diagnostics.extend(validate_footprints(fixture, label, footprint_reports))
    return diagnostics
