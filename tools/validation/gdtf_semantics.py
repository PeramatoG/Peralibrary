"""Selected GDTF 1.2 rules beyond XSD 1.0; read-only."""
from .diagnostics import Diagnostic

SPEC = "GDTF 1.2 / DIN SPEC 15800:2022-02"

def validate_gdtf_semantics(root, label):
    """Run after successful structural validation.

    These checks cover a subset of the rules identified in the official
    XSD header. They do not infer a DMX footprint or physical values.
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
                    name = function.get("Name")
                    if name is None:
                        name = f"{function.get('Attribute', 'NoFeature')} {index}"
                    if name in names:
                        error("GDTF_CHANNEL_FUNCTION_NAME", function,
                              f"Repeated effective function name {name!r}", "Channel Function")
                    names.add(name)
    return diagnostics
