"""Distance calculations using BRepExtrema."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional, Union

from pycad3d.core.shape import Point3D, Shape, Face, Edge

if TYPE_CHECKING:
    from OCC.Core.TopoDS import TopoDS_Shape

try:
    from OCC.Core.BRepExtrema import BRepExtrema_DistShapeShape
    from OCC.Core.Extrema import Extrema_ExtFlag_MIN

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


@dataclass
class DistanceResult:
    """Result of a distance calculation."""

    distance: float
    point1: Point3D
    point2: Point3D
    is_parallel: bool = False
    num_solutions: int = 1

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "distance": self.distance,
            "point1": {"x": self.point1.x, "y": self.point1.y, "z": self.point1.z},
            "point2": {"x": self.point2.x, "y": self.point2.y, "z": self.point2.z},
            "is_parallel": self.is_parallel,
            "num_solutions": self.num_solutions,
        }


def _get_occ_shape(shape: Union[Shape, Face, Edge, "TopoDS_Shape"]) -> "TopoDS_Shape":
    """Extract OCC shape from wrapper or return as-is."""
    if isinstance(shape, Shape):
        return shape.occ_shape
    elif isinstance(shape, Face):
        return shape.occ_face
    elif isinstance(shape, Edge):
        return shape.occ_edge
    return shape


def compute_minimum_distance(
    shape1: Union[Shape, Face, Edge, "TopoDS_Shape"],
    shape2: Union[Shape, Face, Edge, "TopoDS_Shape"],
) -> DistanceResult:
    """
    Compute the minimum distance between two shapes.

    Uses BRepExtrema_DistShapeShape for precise B-Rep distance calculation.

    Args:
        shape1: First shape (Shape, Face, Edge, or TopoDS_Shape).
        shape2: Second shape (Shape, Face, Edge, or TopoDS_Shape).

    Returns:
        DistanceResult with distance and closest points.

    Raises:
        ValueError: If distance calculation fails.

    Example:
        >>> result = compute_minimum_distance(face1, face2)
        >>> print(f"Distance: {result.distance} mm")
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape1 = _get_occ_shape(shape1)
    occ_shape2 = _get_occ_shape(shape2)

    dist_calc = BRepExtrema_DistShapeShape(occ_shape1, occ_shape2)

    if not dist_calc.IsDone():
        raise ValueError("Distance calculation failed")

    distance = dist_calc.Value()
    num_solutions = dist_calc.NbSolution()

    # Get closest points (first solution)
    if num_solutions > 0:
        pnt1 = dist_calc.PointOnShape1(1)
        pnt2 = dist_calc.PointOnShape2(1)
        point1 = Point3D(x=pnt1.X(), y=pnt1.Y(), z=pnt1.Z())
        point2 = Point3D(x=pnt2.X(), y=pnt2.Y(), z=pnt2.Z())
    else:
        point1 = Point3D(0, 0, 0)
        point2 = Point3D(0, 0, 0)

    # Check for parallel surfaces (multiple solutions at same distance)
    is_parallel = num_solutions > 1 and distance > 0

    return DistanceResult(
        distance=distance,
        point1=point1,
        point2=point2,
        is_parallel=is_parallel,
        num_solutions=num_solutions,
    )


def compute_distance(
    shape1: Union[Shape, Face, Edge, "TopoDS_Shape"],
    shape2: Union[Shape, Face, Edge, "TopoDS_Shape"],
) -> float:
    """
    Compute the minimum distance between two shapes.

    Simplified version that returns just the distance value.

    Args:
        shape1: First shape.
        shape2: Second shape.

    Returns:
        Minimum distance between the shapes.
    """
    result = compute_minimum_distance(shape1, shape2)
    return result.distance


def compute_all_distances(
    shape1: Union[Shape, Face, Edge, "TopoDS_Shape"],
    shape2: Union[Shape, Face, Edge, "TopoDS_Shape"],
) -> list[DistanceResult]:
    """
    Compute all distance solutions between two shapes.

    For parallel surfaces, this returns all points at minimum distance.

    Args:
        shape1: First shape.
        shape2: Second shape.

    Returns:
        List of DistanceResult for each solution.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    occ_shape1 = _get_occ_shape(shape1)
    occ_shape2 = _get_occ_shape(shape2)

    dist_calc = BRepExtrema_DistShapeShape(occ_shape1, occ_shape2)

    if not dist_calc.IsDone():
        raise ValueError("Distance calculation failed")

    distance = dist_calc.Value()
    num_solutions = dist_calc.NbSolution()

    results = []
    for i in range(1, num_solutions + 1):
        pnt1 = dist_calc.PointOnShape1(i)
        pnt2 = dist_calc.PointOnShape2(i)

        results.append(
            DistanceResult(
                distance=distance,
                point1=Point3D(x=pnt1.X(), y=pnt1.Y(), z=pnt1.Z()),
                point2=Point3D(x=pnt2.X(), y=pnt2.Y(), z=pnt2.Z()),
                is_parallel=(num_solutions > 1),
                num_solutions=num_solutions,
            )
        )

    return results


def point_to_shape_distance(
    point: Point3D,
    shape: Union[Shape, Face, Edge, "TopoDS_Shape"],
) -> DistanceResult:
    """
    Compute distance from a point to a shape.

    Args:
        point: 3D point.
        shape: Shape to measure distance to.

    Returns:
        DistanceResult with distance and closest point on shape.
    """
    if not OCC_AVAILABLE:
        raise ImportError("pythonocc-core is required")

    from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_MakeVertex

    # Create a vertex from the point
    vertex = BRepBuilderAPI_MakeVertex(point.to_gp_pnt()).Vertex()
    occ_shape = _get_occ_shape(shape)

    dist_calc = BRepExtrema_DistShapeShape(vertex, occ_shape)

    if not dist_calc.IsDone():
        raise ValueError("Distance calculation failed")

    pnt2 = dist_calc.PointOnShape2(1)

    return DistanceResult(
        distance=dist_calc.Value(),
        point1=point,
        point2=Point3D(x=pnt2.X(), y=pnt2.Y(), z=pnt2.Z()),
        num_solutions=dist_calc.NbSolution(),
    )
