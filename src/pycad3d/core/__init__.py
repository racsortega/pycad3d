"""Core CAD functionality."""

from pycad3d.core.exceptions import (
    PyCAD3DError,
    ShapeError,
    FileLoadError,
    InvalidGeometryError,
)
from pycad3d.core.shape import Shape, Face, Edge, Vertex
from pycad3d.core.topology import TopologyExplorer

__all__ = [
    "PyCAD3DError",
    "ShapeError",
    "FileLoadError",
    "InvalidGeometryError",
    "Shape",
    "Face",
    "Edge",
    "Vertex",
    "TopologyExplorer",
]
