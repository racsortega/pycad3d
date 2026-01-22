"""Geometric analysis tools for CAD shapes."""

from pycad3d.analysis.properties import (
    compute_volume,
    compute_surface_area,
    compute_center_of_mass,
    compute_inertia_tensor,
    MassProperties,
)
from pycad3d.analysis.distance import (
    compute_distance,
    compute_minimum_distance,
    DistanceResult,
)
from pycad3d.analysis.bounds import (
    compute_bounding_box,
    compute_oriented_bounding_box,
)

__all__ = [
    "compute_volume",
    "compute_surface_area",
    "compute_center_of_mass",
    "compute_inertia_tensor",
    "MassProperties",
    "compute_distance",
    "compute_minimum_distance",
    "DistanceResult",
    "compute_bounding_box",
    "compute_oriented_bounding_box",
]
