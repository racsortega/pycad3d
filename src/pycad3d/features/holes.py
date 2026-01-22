"""Hole feature detection."""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING, Optional, Union
import math

from pycad3d.core.shape import Face, Point3D, Shape, SurfaceType
from pycad3d.features.base import Feature, FeatureType

if TYPE_CHECKING:
    from OCC.Core.TopoDS import TopoDS_Face

try:
    from OCC.Core.BRep import BRep_Tool
    from OCC.Core.BRepAdaptor import BRepAdaptor_Surface
    from OCC.Core.BRepGProp import brepgprop_SurfaceProperties
    from OCC.Core.GeomAbs import GeomAbs_Cylinder
    from OCC.Core.GProp import GProp_GProps
    from OCC.Core.TopExp import TopExp_Explorer
    from OCC.Core.TopAbs import TopAbs_EDGE, TopAbs_WIRE
    from OCC.Core.TopoDS import topods_Edge, topods_Wire
    from OCC.Core.BRepTools import BRepTools_WireExplorer

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


class HoleType(Enum):
    """Classification of hole types."""

    THROUGH = auto()  # Goes through the part
    BLIND = auto()  # Has a bottom
    COUNTERBORE = auto()  # Stepped hole with larger top
    COUNTERSINK = auto()  # Conical top
    THREADED = auto()  # Has threads


@dataclass
class HoleFeature(Feature):
    """
    Represents a hole feature in a mechanical part.

    Holes are one of the most common features in machined parts.
    This class identifies cylindrical holes and classifies them.
    """

    hole_type: HoleType = HoleType.THROUGH
    diameter: float = 0.0
    depth: float = 0.0
    axis_direction: tuple[float, float, float] = (0, 0, 1)
    _location: Point3D = field(default_factory=lambda: Point3D(0, 0, 0))

    def __post_init__(self):
        self.feature_type = FeatureType.THROUGH_HOLE if self.hole_type == HoleType.THROUGH else FeatureType.BLIND_HOLE

    @property
    def location(self) -> Point3D:
        """Center point of the hole at its entry."""
        return self._location

    @property
    def radius(self) -> float:
        """Radius of the hole."""
        return self.diameter / 2

    def to_dict(self) -> dict:
        return {
            "id": self.feature_id,
            "type": self.feature_type.name,
            "hole_type": self.hole_type.name,
            "diameter": self.diameter,
            "radius": self.radius,
            "depth": self.depth,
            "axis": {
                "x": self.axis_direction[0],
                "y": self.axis_direction[1],
                "z": self.axis_direction[2],
            },
            "location": {
                "x": self.location.x,
                "y": self.location.y,
                "z": self.location.z,
            },
        }


def _analyze_cylindrical_face(face: "TopoDS_Face") -> Optional[dict]:
    """
    Analyze a cylindrical face to extract hole parameters.

    Returns dict with radius, axis_location, axis_direction, and bounds.
    """
    if not OCC_AVAILABLE:
        return None

    adaptor = BRepAdaptor_Surface(face)
    if adaptor.GetType() != GeomAbs_Cylinder:
        return None

    cylinder = adaptor.Cylinder()
    radius = cylinder.Radius()
    axis = cylinder.Axis()
    location = axis.Location()
    direction = axis.Direction()

    # Get the parameter bounds to determine height
    umin, umax, vmin, vmax = adaptor.FirstUParameter(), adaptor.LastUParameter(), adaptor.FirstVParameter(), adaptor.LastVParameter()
    height = abs(vmax - vmin)

    return {
        "radius": radius,
        "axis_location": Point3D(location.X(), location.Y(), location.Z()),
        "axis_direction": (direction.X(), direction.Y(), direction.Z()),
        "height": height,
        "v_bounds": (vmin, vmax),
    }


def _is_concave_cylindrical(face: "TopoDS_Face") -> bool:
    """
    Check if a cylindrical face is concave (interior of hole).

    A concave cylindrical surface has its normals pointing toward the axis.
    """
    if not OCC_AVAILABLE:
        return False

    adaptor = BRepAdaptor_Surface(face)
    if adaptor.GetType() != GeomAbs_Cylinder:
        return False

    # Check the orientation - reversed faces are concave (holes)
    from OCC.Core.TopAbs import TopAbs_REVERSED

    return face.Orientation() == TopAbs_REVERSED


def _count_boundary_loops(face: "TopoDS_Face") -> int:
    """Count the number of wire loops (boundaries) on a face."""
    if not OCC_AVAILABLE:
        return 0

    explorer = TopExp_Explorer(face, TopAbs_WIRE)
    count = 0
    while explorer.More():
        count += 1
        explorer.Next()
    return count


def detect_holes(shape: Union[Shape, "TopoDS_Face"]) -> list[HoleFeature]:
    """
    Detect hole features in a shape.

    Algorithm:
    1. Find all cylindrical faces
    2. Filter to concave (interior) cylindrical faces
    3. Group connected cylindrical faces
    4. Classify as through or blind based on boundaries

    Args:
        shape: Shape to analyze.

    Returns:
        List of detected HoleFeature objects.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    from pycad3d.core.topology import TopologyExplorer

    # Get the OCC shape
    if isinstance(shape, Shape):
        occ_shape = shape.occ_shape
    else:
        occ_shape = shape

    explorer = TopologyExplorer(occ_shape)
    holes: list[HoleFeature] = []
    hole_count = 0

    # Track processed faces to avoid duplicates
    processed_faces = set()

    for occ_face in explorer.faces():
        # Skip if already processed
        face_hash = hash(occ_face.HashCode(1000000))
        if face_hash in processed_faces:
            continue

        # Check if it's a concave cylindrical face
        if not _is_concave_cylindrical(occ_face):
            continue

        params = _analyze_cylindrical_face(occ_face)
        if params is None:
            continue

        processed_faces.add(face_hash)
        hole_count += 1

        # Determine hole type based on boundary count
        # Through holes typically have 2 circular edges (top and bottom)
        # Blind holes have 1 circular edge at top, and face at bottom
        num_loops = _count_boundary_loops(occ_face)

        if num_loops >= 2:
            hole_type = HoleType.THROUGH
        else:
            hole_type = HoleType.BLIND

        hole = HoleFeature(
            feature_id=f"HOLE_{hole_count}",
            feature_type=FeatureType.THROUGH_HOLE if hole_type == HoleType.THROUGH else FeatureType.BLIND_HOLE,
            faces=[occ_face],
            hole_type=hole_type,
            diameter=params["radius"] * 2,
            depth=params["height"],
            axis_direction=params["axis_direction"],
            _location=params["axis_location"],
        )
        holes.append(hole)

    return holes
