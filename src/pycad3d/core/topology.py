"""Topology navigation utilities for OpenCASCADE shapes."""

from __future__ import annotations

from typing import TYPE_CHECKING, Iterator

if TYPE_CHECKING:
    from OCC.Core.TopoDS import TopoDS_Shape

try:
    from OCC.Core.TopAbs import (
        TopAbs_COMPOUND,
        TopAbs_COMPSOLID,
        TopAbs_EDGE,
        TopAbs_FACE,
        TopAbs_SHELL,
        TopAbs_SOLID,
        TopAbs_VERTEX,
        TopAbs_WIRE,
    )
    from OCC.Core.TopExp import TopExp_Explorer
    from OCC.Core.TopoDS import (
        TopoDS_Edge,
        TopoDS_Face,
        TopoDS_Shell,
        TopoDS_Solid,
        TopoDS_Vertex,
        TopoDS_Wire,
        topods_Edge,
        topods_Face,
        topods_Shell,
        topods_Solid,
        topods_Vertex,
        topods_Wire,
    )

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


class TopologyExplorer:
    """
    Navigate the topology of an OpenCASCADE shape.

    Provides iterators over different topological elements:
    - Solids
    - Shells
    - Faces
    - Wires
    - Edges
    - Vertices
    """

    def __init__(self, shape: "TopoDS_Shape"):
        """
        Initialize topology explorer.

        Args:
            shape: The TopoDS_Shape to explore.
        """
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required for topology exploration")
        self._shape = shape

    def _explore(self, topo_type: int) -> Iterator:
        """Generic explorer for any topology type."""
        explorer = TopExp_Explorer(self._shape, topo_type)
        while explorer.More():
            yield explorer.Current()
            explorer.Next()

    def solids(self) -> Iterator[TopoDS_Solid]:
        """Iterate over all solids in the shape."""
        for shape in self._explore(TopAbs_SOLID):
            yield topods_Solid(shape)

    def shells(self) -> Iterator[TopoDS_Shell]:
        """Iterate over all shells in the shape."""
        for shape in self._explore(TopAbs_SHELL):
            yield topods_Shell(shape)

    def faces(self) -> Iterator[TopoDS_Face]:
        """Iterate over all faces in the shape."""
        for shape in self._explore(TopAbs_FACE):
            yield topods_Face(shape)

    def wires(self) -> Iterator[TopoDS_Wire]:
        """Iterate over all wires in the shape."""
        for shape in self._explore(TopAbs_WIRE):
            yield topods_Wire(shape)

    def edges(self) -> Iterator[TopoDS_Edge]:
        """Iterate over all edges in the shape."""
        for shape in self._explore(TopAbs_EDGE):
            yield topods_Edge(shape)

    def vertices(self) -> Iterator[TopoDS_Vertex]:
        """Iterate over all vertices in the shape."""
        for shape in self._explore(TopAbs_VERTEX):
            yield topods_Vertex(shape)

    def number_of_solids(self) -> int:
        """Return the number of solids."""
        return sum(1 for _ in self.solids())

    def number_of_shells(self) -> int:
        """Return the number of shells."""
        return sum(1 for _ in self.shells())

    def number_of_faces(self) -> int:
        """Return the number of faces."""
        return sum(1 for _ in self.faces())

    def number_of_wires(self) -> int:
        """Return the number of wires."""
        return sum(1 for _ in self.wires())

    def number_of_edges(self) -> int:
        """Return the number of edges."""
        return sum(1 for _ in self.edges())

    def number_of_vertices(self) -> int:
        """Return the number of vertices."""
        return sum(1 for _ in self.vertices())
