// Offline adapter to the official Khronos glTF Validator.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const validator = require("gltf-validator");
const version = require("gltf-validator/package.json").version;
const LIMIT = 256 * 1024 * 1024;
const TOTAL = 512 * 1024 * 1024;
const EXPECTED = "2.0.0-dev.3.10";

async function main() {
    if (version !== EXPECTED) throw new Error("Unexpected validator version: " + version);
    const request = JSON.parse(fs.readFileSync(0, "utf8"));
    const filename = path.resolve(request.path);
    const root = path.dirname(filename);
    const allowed = request.allowed === null ? null : new Set(request.allowed.map(p => path.resolve(p)));
    const failures = [];
    const resources = new Set();
    let consumed = 0;
    function readBounded(file) {
        const stat = fs.lstatSync(file);
        if (!stat.isFile() || stat.isSymbolicLink() || stat.size > LIMIT)
            throw new Error("Non-regular or oversized resource");
        consumed += stat.size;
        if (consumed > TOTAL) throw new Error("Resource read budget exceeded");
        return fs.readFileSync(file);
    }
    const asset = readBounded(filename);
    const report = await validator.validateBytes(new Uint8Array(asset), {
        uri: path.basename(filename),
        format: request.format,
        writeTimestamp: false,
        maxIssues: 1000,
        externalResourceFunction: async uri => {
            try {
                const decoded = decodeURIComponent(uri);
                if (/[:\\?#\x00-\x1f\x7f]/.test(decoded) || decoded.startsWith("/"))
                    throw new Error("Remote, absolute or unsafe URI");
                const parts = decoded.split("/");
                if (parts.some(p => !p || p === "." || p === ".." ||
                    /[<>"|?*]/.test(p) || /[ .]$/.test(p) ||
                    /^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)/i.test(p)))
                    throw new Error("Unsafe or non-portable resource path");
                let target = root;
                for (const part of parts) {
                    if (!fs.readdirSync(target).includes(part)) throw new Error("Resource spelling does not match an exact local entry");
                    target = path.join(target, part);
                    if (fs.lstatSync(target).isSymbolicLink()) throw new Error("Symlink resource");
                }
                if (allowed !== null && !allowed.has(target))
                    throw new Error("Resource not listed for this catalog asset");
                resources.add(parts.join("/"));
                return new Uint8Array(readBounded(target));
            } catch (error) {
                failures.push({uri: String(uri), message: String(error.message)});
                throw error;
            }
        }
    });
    let animations = null;
    let requiredExtensions = null;
    // Inspect names only after format validation; never rewrite or strip clips.
    if (report.issues.numErrors === 0) {
        try {
            const json = request.format === "glb"
                ? asset.subarray(20, 20 + asset.readUInt32LE(12))
                : asset;
            const doc = JSON.parse(json.toString("utf8").replace(/^\uFEFF/, ""));
            animations = (doc.animations || []).map(a => a.name ?? null);
            requiredExtensions = doc.extensionsRequired || [];
        } catch (error) {
            failures.push({uri: path.basename(filename), message: "Animation metadata unavailable: " + error.message});
        }
    }
    process.stdout.write(JSON.stringify({version, report, failures, animations, requiredExtensions, resources: [...resources].sort()}));
}
main().catch(error => {
    process.stderr.write(String(error.message || error) + "\n");
    process.exitCode = 1;
});
