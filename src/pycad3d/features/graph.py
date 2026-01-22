"""Attributed Adjacency Graph (AAG) for feature recognition."""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING, Optional, Union

from pycad3d.core.shape import Shape, SurfaceType

if TYPE_CHECKING:
    from OCC.Core.TopoDS import TopoDS_Face, TopoDS_Edge

try:
    import networkx as nx

    NETWORKX_AVAILABLE = True
except ImportError:
    NETWORKX_AVAILABLE = False

try:
    from OCC.Core.BRep import BRep_Tool
    from OCC.Core.BRepAdaptor import BRepAdaptor_Surface
    from OCC.Core.GeomAbs import (
        GeomAbs_Plane,
        GeomAbs_Cylinder,
        GeomAbs_Cone,
        GeomAbs_Sphere,
        GeomAbs_Torus,
    )
    from OCC.Core.TopExp import TopExp_Explorer, topexp_MapShapesAndAncestors
    from OCC.Core.TopAbs import TopAbs_FACE, TopAbs_EDGE
    from OCC.Core.TopoDS import topods_Face, topods_Edge
    from OCC.Core.TopTools import TopTools_IndexedDataMapOfShapeListOfShape

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


class EdgeConvexity(Enum):
    """Classification of edge convexity."""

    CONVEX = auto()  # Exterior angle < 180 degrees
    CONCAVE = auto()  # Exterior angle > 180 degrees
    SMOOTH = auto()  # Tangent continuous (180 degrees)
    UNKNOWN = auto()


@dataclass
class AAGNode:
    """
    Node in the Attributed Adjacency Graph representing a face.

    Attributes:
        face_id: Unique identifier for the face.
        surface_type: Type of surface (plane, cylinder, etc.).
        area: Surface area.
        is_convex: Whether the face is convex.
    """

    face_id: int
    surface_type: SurfaceType
    area: float = 0.0
    is_convex: bool = True
    attributes: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "face_id": self.face_id,
            "surface_type": self.surface_type.name,
            "area": self.area,
            "is_convex": self.is_convex,
            "attributes": self.attributes,
        }


@dataclass
class AAGEdge:
    """
    Edge in the AAG representing adjacency between two faces.

    Attributes:
        edge_id: Unique identifier for the edge.
        face1_id: First adjacent face.
        face2_id: Second adjacent face.
        convexity: Convexity classification.
        length: Length of the shared edge.
    """

    edge_id: int
    face1_id: int
    face2_id: int
    convexity: EdgeConvexity = EdgeConvexity.UNKNOWN
    length: float = 0.0
    attributes: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "edge_id": self.edge_id,
            "face1_id": self.face1_id,
            "face2_id": self.face2_id,
            "convexity": self.convexity.name,
            "length": self.length,
            "attributes": self.attributes,
        }


def _get_surface_type(face: "TopoDS_Face") -> SurfaceType:
    """Determine the surface type of a face."""
    if not OCC_AVAILABLE:
        return SurfaceType.OTHER

    adaptor = BRepAdaptor_Surface(face)
    geom_type = adaptor.GetType()

    type_map = {
        GeomAbs_Plane: SurfaceType.PLANE,
        GeomAbs_Cylinder: SurfaceType.CYLINDER,
        GeomAbs_Cone: SurfaceType.CONE,
        GeomAbs_Sphere: SurfaceType.SPHERE,
        GeomAbs_Torus: SurfaceType.TORUS,
    }

    return type_map.get(geom_type, SurfaceType.OTHER)


def _compute_edge_length(edge: "TopoDS_Edge") -> float:
    """Compute the length of an edge."""
    if not OCC_AVAILABLE:
        return 0.0

    from OCC.Core.BRepGProp import brepgprop_LinearProperties
    from OCC.Core.GProp import GProp_GProps

    props = GProp_GProps()
    brepgprop_LinearProperties(edge, props)
    return props.Mass()


def _compute_face_area(face: "TopoDS_Face") -> float:
    """Compute the area of a face."""
    if not OCC_AVAILABLE:
        return 0.0

    from OCC.Core.BRepGProp import brepgprop_SurfaceProperties
    from OCC.Core.GProp import GProp_GProps

    props = GProp_GProps()
    brepgprop_SurfaceProperties(face, props)
    return props.Mass()


class AttributedAdjacencyGraph:
    """
    Attributed Adjacency Graph (AAG) for a B-Rep model.

    The AAG represents the topological structure of a CAD model where:
    - Nodes represent faces with attributes (surface type, area, etc.)
    - Edges represent adjacency between faces with attributes (convexity, edge length)

    This graph structure is fundamental for feature recognition algorithms.
    """

    def __init__(self, shape: Optional[Shape] = None):
        """
        Initialize the AAG, optionally from a shape.

        Args:
            shape: Optional Shape to build graph from.
        """
        if not NETWORKX_AVAILABLE:
            raise ImportError("networkx is required for AAG")

        self._graph = nx.Graph()
        self._nodes: dict[int, AAGNode] = {}
        self._edges: dict[tuple[int, int], AAGEdge] = {}
        self._face_map: dict[int, "TopoDS_Face"] = {}
        self._edge_count = 0

        if shape is not None:
            self.build_from_shape(shape)

    def build_from_shape(self, shape: Shape) -> None:
        """
        Build the AAG from a Shape.

        Args:
            shape: Shape to analyze.
        """
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required")

        from pycad3d.core.topology import TopologyExplorer

        occ_shape = shape.occ_shape

        # Build map of edges to adjacent faces
        edge_face_map = TopTools_IndexedDataMapOfShapeListOfShape()
        topexp_MapShapesAndAncestors(occ_shape, TopAbs_EDGE, TopAbs_FACE, edge_face_map)

        # First pass: create nodes for all faces
        explorer = TopologyExplorer(occ_shape)
        face_id = 0
        face_to_id: dict[int, int] = {}

        for occ_face in explorer.faces():
            face_id += 1
            face_hash = occ_face.HashCode(1000000)
            face_to_id[face_hash] = face_id

            surface_type = _get_surface_type(occ_face)
            area = _compute_face_area(occ_face)

            node = AAGNode(
                face_id=face_id,
                surface_type=surface_type,
                area=area,
            )
            self._nodes[face_id] = node
            self._face_map[face_id] = occ_face
            self._graph.add_node(face_id, **node.to_dict())

        # Second pass: create edges from adjacency
        for i in range(1, edge_face_map.Extent() + 1):
            occ_edge = topods_Edge(edge_face_map.FindKey(i))
            face_list = edge_face_map.FindFromIndex(i)

            # Get adjacent faces
            adjacent_faces = []
            it = face_list.begin()
            while it != face_list.end():
                adjacent_faces.append(topods_Face(it.Value()))
                it.Next()

            # Create AAG edge if exactly 2 faces share this edge
            if len(adjacent_faces) == 2:
                face1_hash = adjacent_faces[0].HashCode(1000000)
                face2_hash = adjacent_faces[1].HashCode(1000000)

                face1_id = face_to_id.get(face1_hash)
                face2_id = face_to_id.get(face2_hash)

                if face1_id and face2_id and face1_id != face2_id:
                    edge_key = (min(face1_id, face2_id), max(face1_id, face2_id))

                    if edge_key not in self._edges:
                        self._edge_count += 1
                        edge_length = _compute_edge_length(occ_edge)

                        aag_edge = AAGEdge(
                            edge_id=self._edge_count,
                            face1_id=face1_id,
                            face2_id=face2_id,
                            length=edge_length,
                        )
                        self._edges[edge_key] = aag_edge
                        self._graph.add_edge(face1_id, face2_id, **aag_edge.to_dict())

    @property
    def num_nodes(self) -> int:
        """Number of nodes (faces) in the graph."""
        return len(self._nodes)

    @property
    def num_edges(self) -> int:
        """Number of edges (adjacencies) in the graph."""
        return len(self._edges)

    @property
    def graph(self) -> "nx.Graph":
        """Access the underlying NetworkX graph."""
        return self._graph

    def get_node(self, face_id: int) -> Optional[AAGNode]:
        """Get a node by face ID."""
        return self._nodes.get(face_id)

    def get_edge(self, face1_id: int, face2_id: int) -> Optional[AAGEdge]:
        """Get an edge by the two face IDs."""
        key = (min(face1_id, face2_id), max(face1_id, face2_id))
        return self._edges.get(key)

    def get_adjacent_faces(self, face_id: int) -> list[int]:
        """Get IDs of faces adjacent to a given face."""
        if face_id not in self._graph:
            return []
        return list(self._graph.neighbors(face_id))

    def get_faces_by_type(self, surface_type: SurfaceType) -> list[int]:
        """Get all face IDs with a given surface type."""
        return [
            node.face_id
            for node in self._nodes.values()
            if node.surface_type == surface_type
        ]

    def get_occ_face(self, face_id: int) -> Optional["TopoDS_Face"]:
        """Get the OCC face for a given face ID."""
        return self._face_map.get(face_id)

    def to_dict(self) -> dict:
        """Convert the entire graph to a dictionary representation."""
        return {
            "nodes": [node.to_dict() for node in self._nodes.values()],
            "edges": [edge.to_dict() for edge in self._edges.values()],
            "statistics": {
                "num_nodes": self.num_nodes,
                "num_edges": self.num_edges,
            },
        }

    def find_connected_components(self) -> list[list[int]]:
        """Find connected components in the graph."""
        return [list(c) for c in nx.connected_components(self._graph)]

    def find_cycles(self, max_length: int = 10) -> list[list[int]]:
        """Find cycles in the graph up to a maximum length."""
        try:
            return list(nx.simple_cycles(self._graph.to_directed()))[:100]
        except Exception:
            return []
