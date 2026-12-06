# MVR 1.6 semantic checks

Reference: [published MVR 1.6 specification](https://github.com/mvrdevelopment/spec/blob/8e0e0ccf4d7855e190ee7f370f93ea58be490fef/mvr-spec.md).

After successful XSD validation:

- Required provider and providerVersion (Table 2); legacy FixtureTypeId rejected.
- Non-nil, formatted UUIDs and persistent unique identities across layers, objects, auxiliary definitions and symbol instances; identity comparison is case-insensitive.
- Typed, unique Classing, Position, Focus, Symbol symdef, Mapping linkedDef and Connection toObject references. Connection must refer to another object.
- Symbol definition cycles are an integrity error, not a separately asserted normative rule.
- GDTFMode required when GDTFSpec is present; embedded mode resolution is described in [resource coverage](embedded-coverage.md).
- Address break identifiers unique per object, with default zero (Table 50). No cross-object overlap restriction.
- Finite 4x3 matrix components (Table 35); Layer may translate only along Z, with identity rotation and scale (Table 17). No general restriction on object matrices.
- Scene traversal excludes provider UserData.

## Limits

Fixture ChildList is optional in the published Table 26 despite the XSD header note. Other schema/prose discrepancies remain under review, including UserData payloads, dotted DMX addresses, FixtureIDNumeric cardinality and multipatch identity requirements. No schema exemptions or edits are introduced here. Multipatch target, inherited nonempty IDs and cycle checks are implemented; other multipatch cardinality and selection semantics, remaining embedded resource semantics and wiring links, address ranges, effective footprints and other semantic checks are pending. Passing these checks is not full MVR conformance. Incomplete checks remain publication blockers when reported.
