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
| GDTF_DMX_VALUE | Numeric value fits its declared byte count; None only where specified. |
| GDTF_DMX_INTEGER / GDTF_DMX_OFFSET | Positive local offsets and break numbers within the specified integer sizes. |
| GDTF_DMX_OFFSET_DUPLICATE | Repeated byte offset within one channel (integrity). |
| GDTF_DMX_BREAK_DUPLICATE | Repeated break number within one geometry reference. |
| GDTF_MODE_RANGE | ModeFrom/ModeTo ordered at the resolved master channel resolution. |
| GDTF_FUNCTION_RANGE_ORDER / GDTF_CHANNEL_SET_ORDER / GDTF_CHANNEL_SET_RANGE | Ordered starts and channel-set bounds where effective ranges are determinable. |

DMX values are converted using byte mirroring or shifting; virtual channels are checked for value encoding but no resolution is inferred. Comparison is bounded to 64 bytes (coverage warning, not a normative limit). Relative offsets are not capped at 512, and offsets across distinct channels are not compared before geometry expansion. Mode-dependent function bounds are not inferred. See specification DMXValue, Tables 49 and 58–61. The pinned XSD restricts Break DMXOffset to 1–512 despite the prose allowing the alternative Universe.Address syntax; this discrepancy remains unresolved.

Reference syntax follows the [pinned specification](https://github.com/mvrdevelopment/spec/blob/098d3791f77f0895bd859adf01864b4826e2006f/gdtf-spec.md), Tables 48, 58–60 and 63, including default function names and mode-local paths. Forward references and repeated instances are accepted.

These rules do not reject virtual channels or geometry references merely because they exist, and do not assume one break per fixture. Defaults are evaluated without mutating the document.

## Effective addressing (selected coverage)

Direct geometry channels and single-level GeometryReference instances are evaluated per mode. Numeric source breaks are mapped in ascending order, with Overwrite using the remaining mapping (an explicit interpretation of Tables 48–49). The effective byte is local Offset + DMXOffset - 1. Virtual channels contribute no bytes; sparse addresses and separate breaks are preserved. No 512-byte cap is imposed on the calculated footprint. Overlap in a single effective break is a quality warning, not a normative error. Missing or unreachable mode/channel geometry produces semantic diagnostics. Unresolved or ambiguous mapping, nested references, direct channels targeting a reference node and budget exhaustion produce coverage warnings and no complete footprint; the validator does not guess. Shared work budget: 500,000 evaluation units per fixture. Calculation is internal and read-only; the CLI emits diagnostics, not a footprint report.

Pending: other node-link resolution, nested and ambiguous geometry break mapping, remaining resource semantics, mode-dependent function ranges and defaults, revision and physical-data checks. The implemented subset is not a complete semantic validator; the publication guard remains active.

See [embedded resource coverage](embedded-coverage.md) for packaged model and media checks.
