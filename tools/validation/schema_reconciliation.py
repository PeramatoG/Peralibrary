"""Narrow, revision-bound schema corrections derived from published specifications.

The on-disk XSD and input document are never changed. This is not a general
waiver mechanism. Corrected schemas retain every unrelated constraint.
"""
from lxml import etree

NS = {"xs": "http://www.w3.org/2001/XMLSchema"}
STRUCTURE_RULE = "GDTF12_STRUCTURE_BASE"
PINNED_GDTF_SHA256 = "13a044d297f19d0437965657fb21d02f7b2b02541aabeba5f11e5000074ac2f2"

def structure_schema(schema_root, descriptor):
    if (descriptor.kind, descriptor.version, descriptor.sha256) != (
            "gdtf", (1, 2), PINNED_GDTF_SHA256):
        raise ValueError("Structure reconciliation is not registered for this schema")
    extensions = schema_root.xpath(
        "//xs:complexType[@name='Structure']/xs:complexContent/xs:extension",
        namespaces=NS)
    if len(extensions) != 1 or extensions[0].get("base") != "GeometryReference":
        raise ValueError("Pinned Structure schema shape changed; review reconciliation")
    # DIN SPEC 15800:2022-02 Tables 34 and 53: common geometry attributes
    # and children, NOT GeometryReference's required Geometry or Break nodes.
    extensions[0].set("base", "BasicGeometryType")
    return etree.XMLSchema(schema_root)
