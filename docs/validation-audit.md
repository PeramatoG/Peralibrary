# Initial validation audit

Scope: static review of the validation modules, catalog contract, CI and pinned GDTF/MVR specifications after nested addressing support. Synthetic tests exercise the selected rules; this is not a full conformance certification or a real-asset interoperability audit.

| Area | Finding / action | Remaining limitation |
|---|---|---|
| Catalog / release | Replace unconditional blocker with evidence-bound gate; unsupported coverage cannot be acknowledged away. | Human rights, appearance, functionality and interoperability review; immutable version comparison against published history and candidate tooling. |
| ZIP / XML | Reject symlinks before opening, enforce outer archive bounds before decompression reservation, detect implicit directory case/Unicode collisions, handle deflate errors. | Hard aggregate timeout and additional hostile-input corpus; official XSD/prose discrepancies remain. |
| GDTF | Existing mode-local references, value encoding and nested footprint checks reviewed; unresolved coverage now blocks release. | Nested mapping interpretation, default ranges, other node links, physical data and revision checks need practical confirmation. Do not waive XSD failures, including dotted offsets. |
| MVR | Add multipatch target, inherited ID and cycle checks based on object tables and Annex A. | FixtureIDNumeric cardinality conflict, optional UserData, dotted addresses, actual GDTF break addressing, wiring and overwrite links remain unresolved. No blanket exemptions. |
| glTF | Exact external file spelling on every platform; unsupported extension diagnostic is coverage, not an ordinary warning. | Khronos does not implement every extension; visual and scale review still required. |
| 3DS / GDTT | Check 3DS main and top-level chunk lengths; warn for unvalidated contents or unknown embedded formats. | No full 3DS or Universal.gdtt validator; coverage blocks publishing affected candidates. |
| SVG / raster | Existing bounded XML/CSS/static subset and image decoding retained. | No rendering, exhaustive SVG semantics/security proof or full raster/media coverage. |
| CI / dependencies | Pin action revisions and run Linux/Windows matrix. Python/npm versions are exact. | npm integrity lock, wheel hashes, reproducible runner image and report artifacts still pending; CI is not evidence of human review. |

Review is conservative: errors must be fixed, not waived. Warnings may be acknowledged with specific evidence, except coverage warnings. Some unimplemented rules do not yet emit a file-specific diagnostic; manual technical review must cover the applicable standards and identify gaps. The gate is an initial policy, not a guarantee of complete standards compliance. Keep unsupported/unreviewed assets out of public Git history.
