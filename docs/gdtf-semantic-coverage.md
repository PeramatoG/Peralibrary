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

| GDTF_INITIAL_FUNCTION_REFERENCE | Explicit InitialFunction resolves uniquely to a function of its own DMX channel. |
| GDTF_MODE_MASTER_REFERENCE | ModeMaster resolves uniquely to a channel or function within its mode. |
| GDTF_RELATION_MASTER_REFERENCE / GDTF_RELATION_FOLLOWER_REFERENCE | Relation endpoints resolve to a channel and function respectively within the mode. |
| GDTF_GEOMETRY_REFERENCE | GeometryReference points to a top-level geometry. |
| GDTF_GEOMETRY_REFERENCE_CYCLE | Recursive geometry expansion is rejected as a library integrity requirement, not an asserted normative rule. |

Reference syntax follows the [pinned specification](https://github.com/mvrdevelopment/spec/blob/098d3791f77f0895bd859adf01864b4826e2006f/gdtf-spec.md), Tables 48, 58–60 and 63, including default function names and mode-local paths. Forward references and repeated instances are accepted.

These rules do not reject virtual channels or geometry references merely because they exist, and do not assume one break per fixture. Defaults are evaluated without mutating the document.

Pending: other node-link resolution, geometry break mapping and resources, DMX offset expansion and value ranges (including mode dependencies), revision and physical-data checks. The implemented subset is not a complete semantic validator; the publication guard remains active.
