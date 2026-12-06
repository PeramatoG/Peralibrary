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

Direct geometry channels and nested GeometryReference instances are expanded bottom-up per mode. Each mapping uses sorted numeric source breaks and the remaining entry for Overwrite. A child mapping produces the local addresses of its containing definition; the next mapping adds its offset minus one and remaps its break. This is a documented composition of Tables 48–49 and 58, which do not give a complete nested example. Numeric channels assigned to a reference node itself are local to the containing definition; Overwrite on that node joins the referenced Overwrite group. This interpretation needs practical interoperability confirmation. Virtual channels contribute no bytes; sparse addresses and separate breaks are preserved. No 512-byte cap is imposed. Overlap remains a quality warning. Missing/ambiguous targets, cycles, incomplete mappings, integer overflow and budgets yield no complete footprint. Limits: 64 reference levels and 500,000 shared work units per fixture. The evaluator supports dotted mapping offsets, but package XSD validation still rejects them. The read-only CLI footprint command exposes per-mode completeness, break footprints, occupied bytes and gaps; it fails if any mode is unresolved or other validation errors exist.

Pending: other node-link resolution, interoperability confirmation of reference-node and nested mapping interpretations, remaining resource semantics, mode-dependent function ranges and defaults, revision and physical-data checks. The implemented subset is not a complete semantic validator; unresolved coverage warnings block publication.

See [embedded resource coverage](embedded-coverage.md) for packaged model and media checks.
