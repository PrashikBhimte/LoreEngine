"""Procedural native geometry for the runtime's primitive meshes."""

from panda3d.core import (
    Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat,
    GeomVertexWriter, Vec3,
)


def box_geometry(size):
    data = GeomVertexData("box", GeomVertexFormat.getV3n3(), Geom.UHStatic)
    data.setNumRows(24)
    positions = GeomVertexWriter(data, "vertex")
    normals = GeomVertexWriter(data, "normal")
    triangles = GeomTriangles(Geom.UHStatic)
    # Each face uses its own vertices so its lighting normal stays flat.
    for axis in range(3):
        tangent_axis, bitangent_axis = (axis + 1) % 3, (axis + 2) % 3
        for sign in (-1, 1):
            normal, center, tangent, bitangent = (Vec3(0) for _ in range(4))
            normal[axis] = sign
            center[axis] = sign * size[axis] / 2
            tangent[tangent_axis] = size[tangent_axis] / 2
            bitangent[bitangent_axis] = sign * size[bitangent_axis] / 2
            start = positions.getWriteRow()
            for vertex in (
                center - tangent - bitangent, center + tangent - bitangent,
                center + tangent + bitangent, center - tangent + bitangent,
            ):
                positions.addData3(vertex)
                normals.addData3(normal)
            triangles.addVertices(start, start + 1, start + 2)
            triangles.addVertices(start, start + 2, start + 3)
    geometry = Geom(data)
    geometry.addPrimitive(triangles)
    node = GeomNode("box")
    node.addGeom(geometry)
    return node
