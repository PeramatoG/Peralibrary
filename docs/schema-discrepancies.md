# Specification / XSD discrepancy registry

The original official XSDs are immutable and hash-checked. A pinned, narrow in-memory correction is permitted only with explicit specification evidence and positive/negative tests. Original schema errors are reported as compatibility warnings only when the entire document passes the effective schema; all other errors remain blocking. No document is rewritten.

## GDTF12_STRUCTURE_BASE — implemented

- Target: GDTF 1.2, DIN SPEC 15800:2022-02, Tables 34 and 53.
- [Specification, pinned revision](https://github.com/mvrdevelopment/spec/blob/098d3791f77f0895bd859adf01864b4826e2006f/gdtf-spec.md#geometry-type-structure).
- [Official XSD, pinned revision](https://github.com/mvrdevelopment/tools/blob/e199c6ed635de23cb5ebf9654ee54a358775a065/gdtf.xsd).
- Defect: Structure extends GeometryReference, inheriting a required Geometry attribute and Break children absent from Table 53 and the Table 34 child list.
- Correction: only Structure's base changes to BasicGeometryType in the verified in-memory XSD. All other declarations, keys, types and constraints remain. Ordinary GeometryReference still requires its target.
- Validate the original schema first and the effective schema whenever Structure is present, even if the original passed. A missing required Description, invalid enum, invalid reference or malformed Magnet remains an error. Do not invent a Geometry target or remove valid Structure attributes.
- Warning acknowledgement remains bound to the exact review manifest.

## Pending (not waived)

Support has a similar inheritance issue (Table 54); it needs its own tests. Other previously noted discrepancies (dotted DMX addresses, MVR UserData and Gobo text, etc.) require separate evidence and regression tests before activation. A mismatch alone is not evidence that the file conforms.
