# Embedded resource checks

Sources: [GDTF 1.2](https://github.com/mvrdevelopment/spec/blob/098d3791f77f0895bd859adf01864b4826e2006f/gdtf-spec.md), file format and Model, Slot and FixtureType definitions; [MVR 1.6](https://github.com/mvrdevelopment/spec/blob/8e0e0ccf4d7855e190ee7f370f93ea58be490fef/mvr-spec.md), file format and Tables 36, 39, 44 and 46.

- GDTF: exact thumbnail, wheel media and model resource lookup, including standard LOD and SVG view directories; Khronos checks on embedded GLB (self-contained).
- MVR: exact root-level Geometry3D, GDTFSpec, File Source, Gobo and overwrite-template references; deprecated implicit .3ds suffix for Geometry3D, compatibility warning for extensionless GDTFSpec matching an archive entry. Validate embedded root GDTFs once and resolve requested mode names exactly. Validate root GLB/glTF and their archive-local dependencies; required extensions must be empty.
- No edits to source packages. Safe archive checks precede private temporary staging; no arbitrary extraction, external network requests or cross-package resource lookup. Shared cumulative declared uncompressed archive contents limit 512 MiB (reserved before integrity reads, including nested packages), 128 nested GDTFs and 128 models, 180-second cooperative deadline (a running validator may take up to its individual timeout). Recursion is limited to MVR → GDTF → models.

A successful check is not full conformance. XSD failures still prevent embedded inspection. SVG/PNG contents and dimensions, 3DS contents, Universal.gdtt contents, wiring/overwrite links and full resource semantics remain pending. A coverage warning for unsupported 3DS/template content is not a pass of those checks. GDTF/MVR source XML is never rewritten. Publication stays blocked.
