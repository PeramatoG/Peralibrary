# XSD provenance

| Schema | Standard | SHA-256 | Git blob |
|---|---|---|---|
| [gdtf/gdtf.xsd](gdtf/gdtf.xsd) | GDTF 1.2 / DIN SPEC 15800:2022-02 | 13a044d297f19d0437965657fb21d02f7b2b02541aabeba5f11e5000074ac2f2 | 92e9f865bf2a4526c8ea87bea59a5d0813ba69d6 |
| [mvr/mvr.xsd](mvr/mvr.xsd) | MVR 1.6 / DIN SPEC 15801:2023-12 | 85bc42015b706b2ab2bcc2ce69649e7245272b3606217263c90126cda21cb86c | a468d5af923f868600ec647267cac2689e9e3784 |

Upstream: [gdtf.xsd](https://github.com/mvrdevelopment/tools/blob/e199c6ed635de23cb5ebf9654ee54a358775a065/gdtf.xsd), [mvr.xsd](https://github.com/mvrdevelopment/tools/blob/e199c6ed635de23cb5ebf9654ee54a358775a065/mvr.xsd). Upstream revision matches the Perastage pinned copies in resources/standards. The Git blob IDs were compared with both upstream and Perastage; SHA-256 values are taken from Perastage provenance and checked by the validator.

Specification basis used in Perastage: [mvrdevelopment/spec revision 098d3791f77f0895bd859adf01864b4826e2006f](https://github.com/mvrdevelopment/spec/tree/098d3791f77f0895bd859adf01864b4826e2006f).

Permission context: the maintainer received confirmation from the GDTF team that both XSD schemas may be used as part of the software and are not subject to a specific license. No SPDX identifier or blanket license for upstream content is asserted; the scope of standalone redistribution has not been separately clarified. These copies are part of the validation toolchain, not downloadable library assets.

## Coverage limits

Both are XSD 1.0 schemas. The GDTF header lists higher-level checks (conditional cardinality, DMX channel naming, feature references, default function names and ModeMaster references). The MVR schema is backwards-compatible and leaves provider/providerVersion, Fixture ChildList and FixtureTypeId version-specific rules to the parser. The library targets only 1.2 and 1.6; other versions are reported as unsupported coverage, not intrinsically invalid.

Known discrepancies require explicit review against normative prose; for example, the GDTF schema enforces section cardinalities that can differ from prose, and the MVR Data type does not model arbitrary provider payloads. An XSD failure is therefore reported as an XSD failure, not automatically a definitive normative violation. No schema edits or exemptions are introduced here. Package references, embedded files, UUID graph checks, and interoperability are separate future checks.
