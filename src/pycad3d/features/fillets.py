"""Fillet and chamfer feature detection."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional, Union
import math

from pycad3d.core.shape import Face, Point3D, Shape, SurfaceType
from pycad3d.features.base import Feature, FeatureType

if TYPE_CHECKING:
    from OCC.Core.TopoDS import TopoDS_Face

try:
    from OCC.Core.BRepAdaptor import BRepAdaptor_Surface
    from OCC.Core.BRepGProp import brepgprop_SurfaceProperties
    from OCC.Core.GeomAbs import (
        GeomAbs_Cylinder,
        GeomAbs_Cone,
        GeomAbs_Torus,
        GeomAbs_Plane,
        GeomAbs_BSplineSurface,
    )
    from OCC.Core.GProp import GProp_GProps
    from OCC.Core.TopAbs import TopAbs_FORWARD
    from OCC.Core.gp import gp_Pnt

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


@dataclass
class FilletFeature(Feature):
    """
    Represents a fillet (rounded edge) feature.

    Fillets are typically cylindrical or toroidal surfaces
    that smooth the transition between two faces.
    """

    radius: float = 0.0
    length: float = 0.0
    _location: Point3D = field(default_factory=lambda: Point3D(0, 0, 0))

    def __post_init__(self):
        self.feature_type = FeatureType.FILLET

    @property
    def location(self) -> Point3D:
        """Center of the fillet along its spine."""
        return self._location

    def to_dict(self) -> dict:
        return {
            "id": self.feature_id,
            "type": self.feature_type.name,
            "radius": self.radius,
            "length": self.length,
            "location": {
                "x": self.location.x,
                "y": self.location.y,
                "z": self.location.z,
            },
        }


@dataclass
class ChamferFeature(Feature):
    """
    Represents a chamfer (beveled edge) feature.

    Chamfers are planar surfaces at an angle that replace
    a sharp edge.
    """

    width: float = 0.0  # Distance from edge on first face
    height: float = 0.0  # Distance from edge on second face
    angle: float = 45.0  # Angle in degrees
    length: float = 0.0  # Length along the edge
    _location: Point3D = field(default_factory=lambda: Point3D(0, 0, 0))

    def __post_init__(self):
        self.feature_type = FeatureType.CHAMFER

    @property
    def location(self) -> Point3D:
        """Center of the chamfer along its length."""
        return self._location

    def to_dict(self) -> dict:
        return {
            "id": self.feature_id,
            "type": self.feature_type.name,
            "width": self.width,
            "height": self.height,
            "angle": self.angle,
            "length": self.length,
            "location": {
                "x": self.location.x,
                "y": self.location.y,
                "z": self.location.z,
            },
        }


def _is_fillet_face(face: "TopoDS_Face") -> tuple[bool, Optional[float]]:
    """
    Check if a face is likely a fillet surface.

    Fillets are typically:
    - Cylindrical surfaces with small radius relative to the part
    - Convex (exterior blend)
    - Connect two other faces

    Returns:
        Tuple of (is_fillet, radius).
    """
    if not OCC_AVAILABLE:
        return False, None

    adaptor = BRepAdaptor_Surface(face)
    surface_type = adaptor.GetType()

    # Fillets are typically cylindrical or toroidal
    if surface_type == GeomAbs_Cylinder:
        cylinder = adaptor.Cylinder()
        radius = cylinder.Radius()

        # Check if it's convex (exterior blend) - forward orientation
        is_convex = face.Orientation() == TopAbs_FORWARD

        if is_convex:
            return True, radius

    elif surface_type == GeomAbs_Torus:
        torus = adaptor.Torus()
        # Minor radius is the fillet radius
        radius = torus.MinorRadius()
        return True, radius

    return False, None


def _is_chamfer_face(face: "TopoDS_Face") -> tuple[bool, Optional[dict]]:
    """
    Check if a face is likely a chamfer surface.

    Chamfers are:
    - Planar surfaces
    - Narrow and elongated
    - At an angle to adjacent faces

    Returns:
        Tuple of (is_chamfer, parameters).
    """
    if not OCC_AVAILABLE:
        return False, None

    adaptor = BRepAdaptor_Surface(face)

    # Chamfers are planar
    if adaptor.GetType() != GeomAbs_Plane:
        return False, None

    # Get the face area and bounds to check if it's narrow
    props = GProp_GProps()
    brepgprop_SurfaceProperties(face, props)
    area = props.Mass()

    # Get parameter bounds
    umin, umax = adaptor.FirstUParameter(), adaptor.LastUParameter()
    vmin, vmax = adaptor.FirstVParameter(), adaptor.LastVParameter()

    u_size = abs(umax - umin)
    v_size = abs(vmax - vmin)

    # Chamfers are typically elongated (narrow strips)
    aspect_ratio = max(u_size, v_size) / max(min(u_size, v_size), 0.001)

    # Consider it a chamfer if aspect ratio is high (elongated)
    if aspect_ratio > 3.0:
        width = min(u_size, v_size)
        length = max(u_size, v_size)
        return True, {"width": width, "length": length, "angle": 45.0}

    return False, None


def _get_face_center(face: "TopoDS_Face") -> Point3D:
    """Get the center point of a face."""
    if not OCC_AVAILABLE:
        return Point3D(0, 0, 0)

    props = GProp_GProps()
    brepgprop_SurfaceProperties(face, props)
    center = props.CentreOfMass()
    return Point3D(center.X(), center.Y(), center.Z())


def detect_fillets(shape: Union[Shape, "TopoDS_Face"]) -> list[FilletFeature]:
    """
    Detect fillet features in a shape.

    Args:
        shape: Shape to analyze.

    Returns:
        List of detected FilletFeature objects.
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
    fillets: list[FilletFeature] = []
    fillet_count = 0

    for occ_face in explorer.faces():
        is_fillet, radius = _is_fillet_face(occ_face)

        if is_fillet and radius is not None:
            fillet_count += 1

            # Calculate length from surface area and radius
            props = GProp_GProps()
            brepgprop_SurfaceProperties(occ_face, props)
            area = props.Mass()

            # For a cylindrical fillet, area = pi * radius * length (quarter cylinder)
            # Approximation: length = area / (pi * radius / 2)
            length = area / (math.pi * radius / 2) if radius > 0 else 0

            center = _get_face_center(occ_face)

            fillet = FilletFeature(
                feature_id=f"FILLET_{fillet_count}",
                feature_type=FeatureType.FILLET,
                faces=[occ_face],
                radius=radius,
                length=length,
                _location=center,
            )
            fillets.append(fillet)

    return fillets


def detect_chamfers(shape: Union[Shape, "TopoDS_Face"]) -> list[ChamferFeature]:
    """
    Detect chamfer features in a shape.

    Args:
        shape: Shape to analyze.

    Returns:
        List of detected ChamferFeature objects.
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
    chamfers: list[ChamferFeature] = []
    chamfer_count = 0

    for occ_face in explorer.faces():
        is_chamfer, params = _is_chamfer_face(occ_face)

        if is_chamfer and params is not None:
            chamfer_count += 1

            center = _get_face_center(occ_face)

            chamfer = ChamferFeature(
                feature_id=f"CHAMFER_{chamfer_count}",
                feature_type=FeatureType.CHAMFER,
                faces=[occ_face],
                width=params["width"],
                height=params["width"],  # 45-degree chamfer
                angle=params["angle"],
                length=params["length"],
                _location=center,
            )
            chamfers.append(chamfer)

    return chamfers
