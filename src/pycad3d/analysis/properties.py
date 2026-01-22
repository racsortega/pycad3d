"""Mass and geometric property calculations using BRepGProp."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional, Union

from pycad3d.core.shape import Point3D, Shape

if TYPE_CHECKING:
    from OCC.Core.TopoDS import TopoDS_Shape

try:
    from OCC.Core.BRepGProp import (
        brepgprop_LinearProperties,
        brepgprop_SurfaceProperties,
        brepgprop_VolumeProperties,
    )
    from OCC.Core.GProp import GProp_GProps
    from OCC.Core.gp import gp_Mat

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


@dataclass
class InertiaTensor:
    """3x3 inertia tensor representation."""

    ixx: float
    iyy: float
    izz: float
    ixy: float
    ixz: float
    iyz: float

    def as_matrix(self) -> list[list[float]]:
        """Return as 3x3 matrix."""
        return [
            [self.ixx, self.ixy, self.ixz],
            [self.ixy, self.iyy, self.iyz],
            [self.ixz, self.iyz, self.izz],
        ]


@dataclass
class MassProperties:
    """Complete mass properties of a shape."""

    volume: float
    surface_area: float
    center_of_mass: Point3D
    inertia_tensor: Optional[InertiaTensor] = None
    principal_moments: Optional[tuple[float, float, float]] = None

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        result = {
            "volume": self.volume,
            "surface_area": self.surface_area,
            "center_of_mass": {
                "x": self.center_of_mass.x,
                "y": self.center_of_mass.y,
                "z": self.center_of_mass.z,
            },
        }
        if self.inertia_tensor:
            result["inertia_tensor"] = {
                "ixx": self.inertia_tensor.ixx,
                "iyy": self.inertia_tensor.iyy,
                "izz": self.inertia_tensor.izz,
                "ixy": self.inertia_tensor.ixy,
                "ixz": self.inertia_tensor.ixz,
                "iyz": self.inertia_tensor.iyz,
            }
        if self.principal_moments:
            result["principal_moments"] = {
                "i1": self.principal_moments[0],
                "i2": self.principal_moments[1],
                "i3": self.principal_moments[2],
            }
        return result


def _get_occ_shape(shape: Union[Shape, "TopoDS_Shape"]) -> "TopoDS_Shape":
    """Extract OCC shape from Shape wrapper or return as-is."""
    if isinstance(shape, Shape):
        return shape.occ_shape
    return shape


def compute_volume(shape: Union[Shape, "TopoDS_Shape"]) -> float:
    """
    Compute the volume of a shape.

    Args:
        shape: Shape or TopoDS_Shape to analyze.

    Returns:
        Volume in cubic units (typically mm3).
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape = _get_occ_shape(shape)
    props = GProp_GProps()
    brepgprop_VolumeProperties(occ_shape, props)
    return props.Mass()


def compute_surface_area(shape: Union[Shape, "TopoDS_Shape"]) -> float:
    """
    Compute the total surface area of a shape.

    Args:
        shape: Shape or TopoDS_Shape to analyze.

    Returns:
        Surface area in square units (typically mm2).
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape = _get_occ_shape(shape)
    props = GProp_GProps()
    brepgprop_SurfaceProperties(occ_shape, props)
    return props.Mass()


def compute_center_of_mass(shape: Union[Shape, "TopoDS_Shape"]) -> Point3D:
    """
    Compute the center of mass of a shape.

    Args:
        shape: Shape or TopoDS_Shape to analyze.

    Returns:
        Point3D representing the center of mass.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape = _get_occ_shape(shape)
    props = GProp_GProps()
    brepgprop_VolumeProperties(occ_shape, props)
    com = props.CentreOfMass()
    return Point3D(x=com.X(), y=com.Y(), z=com.Z())


def compute_inertia_tensor(
    shape: Union[Shape, "TopoDS_Shape"],
    at_center_of_mass: bool = True,
) -> InertiaTensor:
    """
    Compute the inertia tensor of a shape.

    Args:
        shape: Shape or TopoDS_Shape to analyze.
        at_center_of_mass: If True, compute at center of mass;
                          otherwise at origin.

    Returns:
        InertiaTensor with moments and products of inertia.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape = _get_occ_shape(shape)
    props = GProp_GProps()
    brepgprop_VolumeProperties(occ_shape, props)

    if at_center_of_mass:
        mat = props.MatrixOfInertia()
    else:
        # Compute at origin
        from OCC.Core.gp import gp_Pnt

        mat = gp_Mat()
        props.StaticMoments(mat)

    return InertiaTensor(
        ixx=mat.Value(1, 1),
        iyy=mat.Value(2, 2),
        izz=mat.Value(3, 3),
        ixy=mat.Value(1, 2),
        ixz=mat.Value(1, 3),
        iyz=mat.Value(2, 3),
    )


def compute_linear_properties(shape: Union[Shape, "TopoDS_Shape"]) -> float:
    """
    Compute linear properties (total edge length) of a shape.

    Args:
        shape: Shape or TopoDS_Shape to analyze.

    Returns:
        Total length of all edges.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape = _get_occ_shape(shape)
    props = GProp_GProps()
    brepgprop_LinearProperties(occ_shape, props)
    return props.Mass()


def compute_mass_properties(
    shape: Union[Shape, "TopoDS_Shape"],
    compute_inertia: bool = False,
) -> MassProperties:
    """
    Compute comprehensive mass properties of a shape.

    Args:
        shape: Shape or TopoDS_Shape to analyze.
        compute_inertia: If True, also compute inertia tensor.

    Returns:
        MassProperties with volume, area, center of mass, and optionally inertia.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    volume = compute_volume(shape)
    area = compute_surface_area(shape)
    com = compute_center_of_mass(shape)

    inertia = None
    principal = None
    if compute_inertia:
        inertia = compute_inertia_tensor(shape)
        # Principal moments are the diagonal values when at center of mass
        principal = (inertia.ixx, inertia.iyy, inertia.izz)

    return MassProperties(
        volume=volume,
        surface_area=area,
        center_of_mass=com,
        inertia_tensor=inertia,
        principal_moments=principal,
    )
