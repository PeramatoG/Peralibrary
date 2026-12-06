# Semantic preservation and interoperability

The governing principle is preservation of valid information whenever possible, not byte-for-byte immutability of every file. Users may edit data; software may repair malformed information and supply missing information when reliable. Preserve valid but unsupported fields, embedded resources and allowed extensions. Do not silently discard information during conversions, export or optimization. Record repairs, changed identities and references, uncertainty and unavoidable losses. Do not invent unknown physical values. Follow stricter normative requirements where the relevant standard explicitly requires unchanged resources or revision entries.

Keep original canonical assets separate from generated preview, cache and LOD derivatives. A repair or new version must be traceable to its source; preserve attribution and revision history. For GDTF changes use standard revision mechanisms. Never extend XML outside permitted mechanisms. In MVR use canonical standard data and permitted application data only when appropriate.

## GLB and PVZ

A single GLB can contain multiple named animation clips, skeletons, materials and textures. MVR may carry a compatible GLB as scene geometry, but other implementations are not guaranteed to preserve or play animations. Perastage may render a static preview yet must retain valid original animation data or an equivalent lossless semantic representation. Peraviz stores active clip, playback time/speed/loop, routes, triggers and transitions as visual state in PVZ, keyed to stable scene-object identity. Do not require MVR UserData for this playback state.

## Different gates

Applications must tolerate imperfect user files, repair safely and preserve user work; recoverable standard problems must not prevent native project saving. The curated library publication gate is intentionally strict. Do not publish an invalid asset or advertise untested compatibility. Keep malformed regression inputs separate from reference assets.

Round-trip tests should compare meaningful content rather than raw archive bytes, with explicit checks of any standard-mandated unchanged resources, references and revisions. Verify that only intended modifications and documented repairs occur.
