"""Shape wrapper providing Pythonic interface to OpenCASCADE TopoDS_Shape."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING, Iterator, Optional

from pycad3d.core.exceptions import InvalidGeometryError, ShapeError
from pycad3d.core.topology import TopologyExplorer

if TYPE_CHECKING:
    from OCC.Core.TopoDS import TopoDS_Edge, TopoDS_Face, TopoDS_Shape, TopoDS_Vertex

try:
    from OCC.Core.BRep import BRep_Tool
    from OCC.Core.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
    from OCC.Core.BRepGProp import (
        brepgprop_LinearProperties,
        brepgprop_SurfaceProperties,
        brepgprop_VolumeProperties,
    )
    from OCC.Core.GeomAbs import (
        GeomAbs_BezierCurve,
        GeomAbs_BezierSurface,
        GeomAbs_BSplineCurve,
        GeomAbs_BSplineSurface,
        GeomAbs_Circle,
        GeomAbs_Cone,
        GeomAbs_Cylinder,
        GeomAbs_Ellipse,
        GeomAbs_Hyperbola,
        GeomAbs_Line,
        GeomAbs_OtherCurve,
        GeomAbs_OtherSurface,
        GeomAbs_Parabola,
        GeomAbs_Plane,
        GeomAbs_Sphere,
        GeomAbs_SurfaceOfExtrusion,
        GeomAbs_SurfaceOfRevolution,
        GeomAbs_Torus,
    )
    from OCC.Core.GProp import GProp_GProps
    from OCC.Core.gp import gp_Pnt
    from OCC.Core.TopoDS import TopoDS_Shape

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


class SurfaceType(Enum):
    """Classification of surface types."""

    PLANE = auto()
    CYLINDER = auto()
    CONE = auto()
    SPHERE = auto()
    TORUS = auto()
    BEZIER = auto()
    BSPLINE = auto()
    REVOLUTION = auto()
    EXTRUSION = auto()
    OTHER = auto()


class CurveType(Enum):
    """Classification of curve types."""

    LINE = auto()
    CIRCLE = auto()
    ELLIPSE = auto()
    HYPERBOLA = auto()
    PARABOLA = auto()
    BEZIER = auto()
    BSPLINE = auto()
    OTHER = auto()


@dataclass
class Point3D:
    """3D point representation."""

    x: float
    y: float
    z: float

    def to_gp_pnt(self) -> "gp_Pnt":
        """Convert to OpenCASCADE gp_Pnt."""
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required")
        return gp_Pnt(self.x, self.y, self.z)

    @classmethod
    def from_gp_pnt(cls, pnt: "gp_Pnt") -> "Point3D":
        """Create from OpenCASCADE gp_Pnt."""
        return cls(x=pnt.X(), y=pnt.Y(), z=pnt.Z())

    def distance_to(self, other: "Point3D") -> float:
        """Calculate Euclidean distance to another point."""
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2 + (self.z - other.z) ** 2) ** 0.5


@dataclass
class BoundingBox:
    """Axis-aligned bounding box."""

    min_point: Point3D
    max_point: Point3D

    @property
    def size_x(self) -> float:
        """Size in X direction."""
        return self.max_point.x - self.min_point.x

    @property
    def size_y(self) -> float:
        """Size in Y direction."""
        return self.max_point.y - self.min_point.y

    @property
    def size_z(self) -> float:
        """Size in Z direction."""
        return self.max_point.z - self.min_point.z

    @property
    def center(self) -> Point3D:
        """Center point of the bounding box."""
        return Point3D(
            x=(self.min_point.x + self.max_point.x) / 2,
            y=(self.min_point.y + self.max_point.y) / 2,
            z=(self.min_point.z + self.max_point.z) / 2,
        )

    @property
    def diagonal(self) -> float:
        """Diagonal length of the bounding box."""
        return (self.size_x**2 + self.size_y**2 + self.size_z**2) ** 0.5


class Vertex:
    """Wrapper for TopoDS_Vertex."""

    def __init__(self, vertex: "TopoDS_Vertex"):
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required")
        self._vertex = vertex
        self._point: Optional[Point3D] = None

    @property
    def occ_vertex(self) -> "TopoDS_Vertex":
        """Access underlying OpenCASCADE vertex."""
        return self._vertex

    @property
    def point(self) -> Point3D:
        """Get the 3D point of this vertex."""
        if self._point is None:
            pnt = BRep_Tool.Pnt(self._vertex)
            self._point = Point3D.from_gp_pnt(pnt)
        return self._point


class Edge:
    """Wrapper for TopoDS_Edge with curve analysis."""

    def __init__(self, edge: "TopoDS_Edge"):
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required")
        self._edge = edge
        self._curve_type: Optional[CurveType] = None
        self._length: Optional[float] = None

    @property
    def occ_edge(self) -> "TopoDS_Edge":
        """Access underlying OpenCASCADE edge."""
        return self._edge

    @property
    def curve_type(self) -> CurveType:
        """Get the type of curve for this edge."""
        if self._curve_type is None:
            adaptor = BRepAdaptor_Curve(self._edge)
            curve_map = {
                GeomAbs_Line: CurveType.LINE,
                GeomAbs_Circle: CurveType.CIRCLE,
                GeomAbs_Ellipse: CurveType.ELLIPSE,
                GeomAbs_Hyperbola: CurveType.HYPERBOLA,
                GeomAbs_Parabola: CurveType.PARABOLA,
                GeomAbs_BezierCurve: CurveType.BEZIER,
                GeomAbs_BSplineCurve: CurveType.BSPLINE,
                GeomAbs_OtherCurve: CurveType.OTHER,
            }
            self._curve_type = curve_map.get(adaptor.GetType(), CurveType.OTHER)
        return self._curve_type

    @property
    def length(self) -> float:
        """Calculate the length of this edge."""
        if self._length is None:
            props = GProp_GProps()
            brepgprop_LinearProperties(self._edge, props)
            self._length = props.Mass()
        return self._length

    @property
    def is_linear(self) -> bool:
        """Check if this edge is a straight line."""
        return self.curve_type == CurveType.LINE

    @property
    def is_circular(self) -> bool:
        """Check if this edge is circular."""
        return self.curve_type == CurveType.CIRCLE


class Face:
    """Wrapper for TopoDS_Face with surface analysis."""

    def __init__(self, face: "TopoDS_Face"):
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required")
        self._face = face
        self._surface_type: Optional[SurfaceType] = None
        self._area: Optional[float] = None

    @property
    def occ_face(self) -> "TopoDS_Face":
        """Access underlying OpenCASCADE face."""
        return self._face

    @property
    def surface_type(self) -> SurfaceType:
        """Get the type of surface for this face."""
        if self._surface_type is None:
            adaptor = BRepAdaptor_Surface(self._face)
            surface_map = {
                GeomAbs_Plane: SurfaceType.PLANE,
                GeomAbs_Cylinder: SurfaceType.CYLINDER,
                GeomAbs_Cone: SurfaceType.CONE,
                GeomAbs_Sphere: SurfaceType.SPHERE,
                GeomAbs_Torus: SurfaceType.TORUS,
                GeomAbs_BezierSurface: SurfaceType.BEZIER,
                GeomAbs_BSplineSurface: SurfaceType.BSPLINE,
                GeomAbs_SurfaceOfRevolution: SurfaceType.REVOLUTION,
                GeomAbs_SurfaceOfExtrusion: SurfaceType.EXTRUSION,
                GeomAbs_OtherSurface: SurfaceType.OTHER,
            }
            self._surface_type = surface_map.get(adaptor.GetType(), SurfaceType.OTHER)
        return self._surface_type

    @property
    def area(self) -> float:
        """Calculate the surface area of this face."""
        if self._area is None:
            props = GProp_GProps()
            brepgprop_SurfaceProperties(self._face, props)
            self._area = props.Mass()
        return self._area

    @property
    def is_planar(self) -> bool:
        """Check if this face is planar."""
        return self.surface_type == SurfaceType.PLANE

    @property
    def is_cylindrical(self) -> bool:
        """Check if this face is cylindrical."""
        return self.surface_type == SurfaceType.CYLINDER

    def edges(self) -> Iterator[Edge]:
        """Iterate over all edges bounding this face."""
        explorer = TopologyExplorer(self._face)
        for occ_edge in explorer.edges():
            yield Edge(occ_edge)


@dataclass
class Shape:
    """
    Pythonic wrapper for OpenCASCADE TopoDS_Shape.

    Provides lazy evaluation of geometric properties and
    easy iteration over topological elements.
    """

    _shape: "TopoDS_Shape"
    filepath: Optional[str] = None
    name: Optional[str] = None

    # Cached properties
    _volume: Optional[float] = field(default=None, repr=False)
    _area: Optional[float] = field(default=None, repr=False)
    _center_of_mass: Optional[Point3D] = field(default=None, repr=False)
    _bounding_box: Optional[BoundingBox] = field(default=None, repr=False)
    _topology: Optional[TopologyExplorer] = field(default=None, repr=False)

    def __post_init__(self):
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required for Shape operations")

    @property
    def occ_shape(self) -> "TopoDS_Shape":
        """Access underlying OpenCASCADE shape."""
        return self._shape

    @property
    def topology(self) -> TopologyExplorer:
        """Get topology explorer for this shape."""
        if self._topology is None:
            self._topology = TopologyExplorer(self._shape)
        return self._topology

    @property
    def volume(self) -> float:
        """
        Calculate the volume of the shape.

        Returns:
            Volume in cubic units (typically mm3 for CAD files).
        """
        if self._volume is None:
            props = GProp_GProps()
            brepgprop_VolumeProperties(self._shape, props)
            self._volume = props.Mass()
        return self._volume

    @property
    def area(self) -> float:
        """
        Calculate the total surface area of the shape.

        Returns:
            Surface area in square units (typically mm2).
        """
        if self._area is None:
            props = GProp_GProps()
            brepgprop_SurfaceProperties(self._shape, props)
            self._area = props.Mass()
        return self._area

    @property
    def center_of_mass(self) -> Point3D:
        """
        Calculate the center of mass of the shape.

        Returns:
            Point3D representing the center of mass.
        """
        if self._center_of_mass is None:
            props = GProp_GProps()
            brepgprop_VolumeProperties(self._shape, props)
            com = props.CentreOfMass()
            self._center_of_mass = Point3D.from_gp_pnt(com)
        return self._center_of_mass

    @property
    def bounding_box(self) -> BoundingBox:
        """
        Calculate the axis-aligned bounding box.

        Returns:
            BoundingBox with min and max corners.
        """
        if self._bounding_box is None:
            from OCC.Core.Bnd import Bnd_Box
            from OCC.Core.BRepBndLib import brepbndlib_Add

            bbox = Bnd_Box()
            brepbndlib_Add(self._shape, bbox)
            xmin, ymin, zmin, xmax, ymax, zmax = bbox.Get()
            self._bounding_box = BoundingBox(
                min_point=Point3D(xmin, ymin, zmin),
                max_point=Point3D(xmax, ymax, zmax),
            )
        return self._bounding_box

    def faces(self) -> Iterator[Face]:
        """Iterate over all faces in the shape."""
        for occ_face in self.topology.faces():
            yield Face(occ_face)

    def edges(self) -> Iterator[Edge]:
        """Iterate over all edges in the shape."""
        for occ_edge in self.topology.edges():
            yield Edge(occ_edge)

    def vertices(self) -> Iterator[Vertex]:
        """Iterate over all vertices in the shape."""
        for occ_vertex in self.topology.vertices():
            yield Vertex(occ_vertex)

    @property
    def num_faces(self) -> int:
        """Number of faces in the shape."""
        return self.topology.number_of_faces()

    @property
    def num_edges(self) -> int:
        """Number of edges in the shape."""
        return self.topology.number_of_edges()

    @property
    def num_vertices(self) -> int:
        """Number of vertices in the shape."""
        return self.topology.number_of_vertices()

    @property
    def num_solids(self) -> int:
        """Number of solids in the shape."""
        return self.topology.number_of_solids()

    def summary(self) -> dict:
        """
        Get a summary of the shape's properties.

        Returns:
            Dictionary with key geometric properties.
        """
        return {
            "name": self.name or "unnamed",
            "filepath": self.filepath,
            "volume": self.volume,
            "area": self.area,
            "center_of_mass": {
                "x": self.center_of_mass.x,
                "y": self.center_of_mass.y,
                "z": self.center_of_mass.z,
            },
            "bounding_box": {
                "size_x": self.bounding_box.size_x,
                "size_y": self.bounding_box.size_y,
                "size_z": self.bounding_box.size_z,
            },
            "topology": {
                "solids": self.num_solids,
                "faces": self.num_faces,
                "edges": self.num_edges,
                "vertices": self.num_vertices,
            },
        }
