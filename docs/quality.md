# Quality and release policy

All downloadable assets must be reviewed before publication. Validation is based on the exact applicable specification, not merely on whether Perastage or Peraviz opens a file.

## Common gates

1. Rights/provenance: documented source, author, redistribution and modification rights, embedded component notices.
2. Integrity: safe paths, no traversal/symlinks or archive bombs, no missing dependencies or uncontrolled network references, checksum and size verified.
3. Structural: validate against the exact supported normative version using pinned tools and schemas.
4. Semantic: references resolve, identity is coherent, values and coordinate/unit conventions comply with the applicable standard.
5. Visual/functional: inspect the resource at true scale, verify expected appearance and behavior.
6. Interoperability: test applicable operations in Perastage and Peraviz; record application versions and results. Test other applications when available; absence of a test must not be presented as a pass.
7. Release: no unresolved errors; warnings reviewed with written justification, standard violations never waived as mere compatibility warnings. Maintainer approval and automated checks required.

## GDTF

Validate archive and description.xml against the applicable GDTF specification and official XSD where available (initial target 1.2). Validate referenced models, thumbnails, symbols, wheels/gobos and other embedded files; geometry hierarchy, units, axes and dimensions; fixture identity and revisions; modes, DMX breaks, channel offsets, logical channels, attributes and references; channel functions, ranges, defaults, physical data and relationships. Check behavior appropriate to each fixture: intensity/shutter, color, pan/tilt, zoom, gobos, multi-emitter/multi-pixel etc. Do not fabricate manufacturer specifications. Generic fixtures must be labeled generic.

## GLB/glTF

Use Khronos glTF Validator for glTF 2.0 plus semantic and visual review. Check units (meters), orientation and origin documented for intended use, transforms, normals, mesh integrity, materials, images and dependency completeness. Prefer efficient geometry/textures with measured budgets, not universal polygon limits. For animated assets verify skins, joint references, inverse bind matrices, named clips, expected duration and playback. MVR-bound assets must additionally satisfy the applicable MVR geometry restrictions (including extensions requirements).

## MVR

Initial target MVR 1.6. Validate archive, GeneralSceneDescription.xml against pinned applicable XSD, resource paths, UUIDs and references, classes/layers/groups, matrices, fixture modes, addresses/breaks, geometry definitions and resource completeness. Check import/export/reimport semantic equivalence, including data unused by a consumer and embedded animation clips. Keep examples self-contained and use only redistributable resources. Intentional unusual but valid cases are welcome; invalid cases stay in the test corpus, not the release catalog.

## SVG and preview images

Check safe, self-contained files without scripts, external references or active content; ensure viewBox/scale and representation are appropriate. Record licenses as for models.

## Automation

Next PR: pin official schemas and validator versions, implement offline/reproducible validation, add positive/negative tests and CI. A passing schema is not sufficient for semantic conformance. Manual checks require dated evidence. No asset publishing until the pipeline exists.
