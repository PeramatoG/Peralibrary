"""Original synthetic glTF/GLB fixtures. No downloaded assets."""
import json
import struct

def model(animated=False):
    data = bytearray()
    views = []
    accessors = []
    def accessor(fmt, values, component, count, kind, **bounds):
        while len(data) % 4:
            data.append(0)
        raw = struct.pack("<" + fmt, *values)
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(raw)})
        data.extend(raw)
        accessors.append({"bufferView": len(views)-1, "componentType": component,
                          "count": count, "type": kind, **bounds})
        return len(accessors)-1
    pos = accessor("9f", (0,0,0, 1,0,0, 0,1,0), 5126, 3, "VEC3",
                   min=[0,0,0], max=[1,1,0])
    primitive = {"attributes": {"POSITION": pos}}
    doc = {"asset": {"version": "2.0", "generator": "Peralibrary synthetic tests"},
           "scene": 0, "scenes": [{"nodes":[0]}],
           "nodes": [{"mesh": 0}], "meshes":[{"primitives":[primitive]}],
           "bufferViews": views, "accessors": accessors}
    if animated:
        joints = accessor("12B", (0,0,0,0)*3, 5121, 3, "VEC4")
        weights = accessor("12f", (1,0,0,0)*3, 5126, 3, "VEC4")
        primitive["attributes"].update(JOINTS_0=joints, WEIGHTS_0=weights)
        doc["nodes"][0]["skin"] = 0
        doc["nodes"].append({"name": "Joint"})
        doc["scenes"][0]["nodes"].append(1)
        doc["skins"] = [{"joints":[1], "skeleton":1}]
        time = accessor("2f", (0,1), 5126, 2, "SCALAR", min=[0], max=[1])
        move = accessor("6f", (0,0,0, 0,1,0), 5126, 2, "VEC3")
        turn = accessor("8f", (0,0,0,1, 0,0,1,0), 5126, 2, "VEC4")
        doc["animations"] = [
            {"name": name, "samplers":[{"input":time,"output":output}],
             "channels":[{"sampler":0,"target":{"node":1,"path":channel}}]}
            for name, output, channel in (("Move",move,"translation"),("Turn",turn,"rotation"))]
    doc["buffers"] = [{"byteLength":len(data)}]
    return doc, bytes(data)

def glb(doc, data):
    raw = json.dumps(doc, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    data += b"\0" * (-len(data) % 4)
    chunks = struct.pack("<I4s", len(raw), b"JSON") + raw
    chunks += struct.pack("<I4s", len(data), b"BIN\0") + data
    return struct.pack("<4sII", b"glTF", 2, 12+len(chunks)) + chunks
