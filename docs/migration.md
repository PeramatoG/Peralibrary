# Migration from Perastage

Migration is incremental. No resource is automatically eligible merely because it already ships with Perastage.

1. Inventory source and installed resources, including GDTF, GLB, 3DS, SVG, MVR, generated internal placeholders and test-only assets. Record exact source path, hash, origin, role and dependencies.
2. Classify each: internal essential, candidate downloadable, test-only, or exclude/pending.
3. Establish rights and embedded resource provenance. Unknown rights mean no public copy into Peralibrary; keep inventory metadata only.
4. Run all applicable validation and document repairs, without avoidable loss of valid information. Preserve source identities and revisions where required.
5. Verify in both applications and record results. Use the same reviewed resource as a regression fixture where appropriate.
6. Publish only after review, versioning and CI pass. Record source path and migration mapping to the stable asset ID/version.
7. In a separate Perastage change, decide whether to retain or move the bundled resource. Preserve essential offline placeholders, basic fallback geometry and any resources necessary for existing projects or startup. Do not remove resources until the replacement and offline behavior are tested; existing local and embedded resources must remain usable.

Audit report fields: path, SHA-256, type, current role, source/author, rights evidence, validation results, repair needed, target asset ID, disposition, notes. Do not change Perastage or Peraviz during the library foundation phase.
