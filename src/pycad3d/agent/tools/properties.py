"""Properties tool for the CAD agent."""

from typing import Optional

try:
    from langchain_core.tools import tool

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

    def tool(func):
        return func


@tool
def get_properties_tool(property_type: Optional[str] = None) -> str:
    """
    Get geometric properties of the currently loaded part.

    Available property types:
    - "all": All properties (default)
    - "volume": Volume in mm3
    - "area": Surface area in mm2
    - "mass": Center of mass coordinates
    - "bbox": Bounding box dimensions
    - "inertia": Inertia tensor (if computed)

    Args:
        property_type: Type of property to retrieve. If None, returns all properties.

    Returns:
        Property values as formatted string.
    """
    from pycad3d.agent.tools.load_part import get_loaded_shape

    shape = get_loaded_shape()
    if shape is None:
        return "Error: No part is currently loaded. Use load_part first."

    try:
        if property_type is None or property_type == "all":
            summary = shape.summary()
            lines = [
                "Part Properties:",
                f"  Name: {summary['name']}",
                f"",
                f"Geometric Properties:",
                f"  Volume: {summary['volume']:.4f} mm3",
                f"  Surface Area: {summary['area']:.4f} mm2",
                f"",
                f"Center of Mass:",
                f"  X: {summary['center_of_mass']['x']:.4f} mm",
                f"  Y: {summary['center_of_mass']['y']:.4f} mm",
                f"  Z: {summary['center_of_mass']['z']:.4f} mm",
                f"",
                f"Bounding Box:",
                f"  Size X: {summary['bounding_box']['size_x']:.4f} mm",
                f"  Size Y: {summary['bounding_box']['size_y']:.4f} mm",
                f"  Size Z: {summary['bounding_box']['size_z']:.4f} mm",
                f"",
                f"Topology:",
                f"  Solids: {summary['topology']['solids']}",
                f"  Faces: {summary['topology']['faces']}",
                f"  Edges: {summary['topology']['edges']}",
                f"  Vertices: {summary['topology']['vertices']}",
            ]
            return "\n".join(lines)

        elif property_type == "volume":
            return f"Volume: {shape.volume:.4f} mm3"

        elif property_type == "area":
            return f"Surface Area: {shape.area:.4f} mm2"

        elif property_type == "mass" or property_type == "center_of_mass":
            com = shape.center_of_mass
            return f"Center of Mass: ({com.x:.4f}, {com.y:.4f}, {com.z:.4f}) mm"

        elif property_type == "bbox" or property_type == "bounding_box":
            bb = shape.bounding_box
            lines = [
                "Bounding Box:",
                f"  Min: ({bb.min_point.x:.4f}, {bb.min_point.y:.4f}, {bb.min_point.z:.4f})",
                f"  Max: ({bb.max_point.x:.4f}, {bb.max_point.y:.4f}, {bb.max_point.z:.4f})",
                f"  Size: {bb.size_x:.4f} x {bb.size_y:.4f} x {bb.size_z:.4f} mm",
                f"  Diagonal: {bb.diagonal:.4f} mm",
            ]
            return "\n".join(lines)

        elif property_type == "inertia":
            from pycad3d.analysis.properties import compute_inertia_tensor

            inertia = compute_inertia_tensor(shape)
            lines = [
                "Inertia Tensor (at center of mass):",
                f"  Ixx: {inertia.ixx:.4f}",
                f"  Iyy: {inertia.iyy:.4f}",
                f"  Izz: {inertia.izz:.4f}",
                f"  Ixy: {inertia.ixy:.4f}",
                f"  Ixz: {inertia.ixz:.4f}",
                f"  Iyz: {inertia.iyz:.4f}",
            ]
            return "\n".join(lines)

        else:
            return f"Unknown property type: {property_type}. Valid options: all, volume, area, mass, bbox, inertia"

    except Exception as e:
        return f"Error computing properties: {str(e)}"
