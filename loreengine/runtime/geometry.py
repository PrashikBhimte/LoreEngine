"""Procedural native geometry for the runtime's primitive meshes."""

from math import ceil

from panda3d.core import (
    Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat,
    GeomVertexWriter, Vec3,
)


def box_geometry(size, segment_size=None):
    counts = [ceil(min(length / segment_size, 128)) if segment_size else 1 for length in size]
    nx, ny, nz = counts
    data = GeomVertexData("box", GeomVertexFormat.getV3n3(), Geom.UHStatic)
    data.setNumRows(8 * (nx * ny + ny * nz + nz * nx))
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
            columns, rows = counts[tangent_axis], counts[bitangent_axis]
            tangent[tangent_axis] = size[tangent_axis] / (2 * columns)
            bitangent[bitangent_axis] = sign * size[bitangent_axis] / (2 * rows)
            for row in range(rows):
                for column in range(columns):
                    cell = center + tangent * (2 * column + 1 - columns) + bitangent * (2 * row + 1 - rows)
                    start = positions.getWriteRow()
                    for vertex in (
                        cell - tangent - bitangent, cell + tangent - bitangent,
                        cell + tangent + bitangent, cell - tangent + bitangent,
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
