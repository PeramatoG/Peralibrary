# Image and static SVG checks

Raster PNG, JPEG and WebP files are checked against their extension, verified and decoded using pinned Pillow. Limits: 32 MiB per file, 16 Mi pixels, static images only. GDTF 1.2 FixtureType Thumbnail and Slot MediaFileName PNGs are limited to 1024 x 1024 per the specification; other images do not inherit that normative limit. Other image formats and animated raster images are outside current coverage.

SVG: bounded 4 MiB XML, no DTDs or external entities, SVG namespace, positive viewBox or absolute dimensions, unique IDs and resolved local fragment references. The static-symbol publication policy restricts supported elements and CSS functions, prohibits processing instructions, active content, external references (including data URIs), CSS at-rules and foreign elements. CSS tokens are parsed rather than evaluated. These restrictions are library policy, not general SVG conformance rules. No rendering, full SVG schema/path validation, exhaustive browser security assurance or visual review is claimed.

Checks run on individual files, catalog images and embedded PNG/JPEG/WebP/SVG resources in GDTF/MVR. GDTF PNG dimension rules apply to referenced thumbnails and wheel images only. Embedded image count and package budgets are shared. Source files are not changed. glTF internal image validation remains the responsibility of Khronos Validator.
