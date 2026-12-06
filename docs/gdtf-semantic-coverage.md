# GDTF 1.2 semantic checks

Source: [GDTF 1.2 file format definition](https://gdtf-development.com/help/developers/gdtf_1_2/file-format-definition/index.html), sections Properties, Attribute, DMX Channel, Logical Channel and Channel Function; see also the [official XSD header](../schemas/gdtf/gdtf.xsd).

After XSD validation, additional read-only checks cover:

| Diagnostic | Rule |
|---|---|
| GDTF_PROPERTY_CARDINALITY | OperatingTemperature, Weight and LegHeight are individually optional but not repeatable. |
| GDTF_FEATURE_REFERENCE | Attribute Feature resolves to a feature group and feature. |
| GDTF_DMX_CHANNEL_NAME | Derived geometry/first logical attribute channel names are unique within each mode. |
| GDTF_LOGICAL_CHANNEL_PAIR | Geometry/logical attribute pairs are unique within each mode. |
| GDTF_CHANNEL_FUNCTION_NAME | Explicit and default effective function names are unique within each logical channel. |

These rules do not reject virtual channels or geometry references merely because they exist, and do not assume one break per fixture. Defaults are evaluated without mutating the document.

Pending: ModeMaster/InitialFunction and other node-link resolution, geometry reference graphs, resources, DMX break/offset expansion and value ranges, revision and physical-data checks. The implemented subset is not a complete semantic validator; the publication guard remains active.
