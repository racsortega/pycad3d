"""Bounding box calculations."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Union

from pycad3d.core.shape import BoundingBox, Point3D, Shape

if TYPE_CHECKING:
    from OCC.Core.TopoDS import TopoDS_Shape

try:
    from OCC.Core.Bnd import Bnd_Box, Bnd_OBB
    from OCC.Core.BRepBndLib import brepbndlib_Add, brepbndlib_AddOBB
    from OCC.Core.gp import gp_Ax3, gp_Dir, gp_Pnt, gp_XYZ

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


@dataclass
class OrientedBoundingBox:
    """Oriented bounding box (OBB) that can be rotated."""

    center: Point3D
    half_extents: tuple[float, float, float]
    x_direction: tuple[float, float, float]
    y_direction: tuple[float, float, float]
    z_direction: tuple[float, float, float]

    @property
    def size_x(self) -> float:
        """Full size in local X direction."""
        return self.half_extents[0] * 2

    @property
    def size_y(self) -> float:
        """Full size in local Y direction."""
        return self.half_extents[1] * 2

    @property
    def size_z(self) -> float:
        """Full size in local Z direction."""
        return self.half_extents[2] * 2

    @property
    def volume(self) -> float:
        """Volume of the OBB."""
        return self.size_x * self.size_y * self.size_z

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "center": {"x": self.center.x, "y": self.center.y, "z": self.center.z},
            "half_extents": {
                "x": self.half_extents[0],
                "y": self.half_extents[1],
                "z": self.half_extents[2],
            },
            "size": {
                "x": self.size_x,
                "y": self.size_y,
                "z": self.size_z,
            },
            "x_direction": self.x_direction,
            "y_direction": self.y_direction,
            "z_direction": self.z_direction,
            "volume": self.volume,
        }


def _get_occ_shape(shape: Union[Shape, "TopoDS_Shape"]) -> "TopoDS_Shape":
    """Extract OCC shape from wrapper or return as-is."""
    if isinstance(shape, Shape):
        return shape.occ_shape
    return shape


def compute_bounding_box(
    shape: Union[Shape, "TopoDS_Shape"],
    gap: float = 0.0,
) -> BoundingBox:
    """
    Compute the axis-aligned bounding box (AABB) of a shape.

    Args:
        shape: Shape or TopoDS_Shape to analyze.
        gap: Optional gap to add around the bounding box.

    Returns:
        BoundingBox with min and max corners.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape = _get_occ_shape(shape)

    bbox = Bnd_Box()
    if gap > 0:
        bbox.SetGap(gap)
    brepbndlib_Add(occ_shape, bbox)

    xmin, ymin, zmin, xmax, ymax, zmax = bbox.Get()

    return BoundingBox(
        min_point=Point3D(xmin, ymin, zmin),
        max_point=Point3D(xmax, ymax, zmax),
    )


def compute_oriented_bounding_box(
    shape: Union[Shape, "TopoDS_Shape"],
) -> OrientedBoundingBox:
    """
    Compute the oriented bounding box (OBB) of a shape.

    The OBB is the minimum-volume bounding box aligned to the
    principal axes of the shape. It provides a tighter fit than
    an axis-aligned bounding box for rotated objects.

    Args:
        shape: Shape or TopoDS_Shape to analyze.

    Returns:
        OrientedBoundingBox with center, half-extents, and directions.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape = _get_occ_shape(shape)

    obb = Bnd_OBB()
    brepbndlib_AddOBB(occ_shape, obb)

    # Get center
    center_pnt = obb.Center()
    center = Point3D(center_pnt.X(), center_pnt.Y(), center_pnt.Z())

    # Get half-extents
    half_extents = (obb.XHSize(), obb.YHSize(), obb.ZHSize())

    # Get directions
    x_dir = obb.XDirection()
    y_dir = obb.YDirection()
    z_dir = obb.ZDirection()

    return OrientedBoundingBox(
        center=center,
        half_extents=half_extents,
        x_direction=(x_dir.X(), x_dir.Y(), x_dir.Z()),
        y_direction=(y_dir.X(), y_dir.Y(), y_dir.Z()),
        z_direction=(z_dir.X(), z_dir.Y(), z_dir.Z()),
    )


def shapes_overlap(
    shape1: Union[Shape, "TopoDS_Shape"],
    shape2: Union[Shape, "TopoDS_Shape"],
) -> bool:
    """
    Check if two shapes' bounding boxes overlap.

    This is a quick check that can be used before more expensive
    intersection calculations.

    Args:
        shape1: First shape.
        shape2: Second shape.

    Returns:
        True if bounding boxes overlap.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape1 = _get_occ_shape(shape1)
    occ_shape2 = _get_occ_shape(shape2)

    bbox1 = Bnd_Box()
    bbox2 = Bnd_Box()
    brepbndlib_Add(occ_shape1, bbox1)
    brepbndlib_Add(occ_shape2, bbox2)

    return not bbox1.IsOut(bbox2)


def compute_combined_bounding_box(
    shapes: list[Union[Shape, "TopoDS_Shape"]],
) -> BoundingBox:
    """
    Compute the bounding box that encloses all given shapes.

    Args:
        shapes: List of shapes to enclose.

    Returns:
        BoundingBox enclosing all shapes.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    if not shapes:
        raise ValueError("At least one shape is required")

    combined_bbox = Bnd_Box()
    for shape in shapes:
        occ_shape = _get_occ_shape(shape)
        brepbndlib_Add(occ_shape, combined_bbox)

    xmin, ymin, zmin, xmax, ymax, zmax = combined_bbox.Get()

    return BoundingBox(
        min_point=Point3D(xmin, ymin, zmin),
        max_point=Point3D(xmax, ymax, zmax),
    )
