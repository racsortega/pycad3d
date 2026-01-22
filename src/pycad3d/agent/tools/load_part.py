"""Load part tool for the CAD agent."""

from typing import Any, Optional

try:
    from langchain_core.tools import tool

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

    def tool(func):
        return func


# Global shape cache for the agent
_loaded_shape: Optional[Any] = None


def get_loaded_shape():
    """Get the currently loaded shape."""
    global _loaded_shape
    return _loaded_shape


def set_loaded_shape(shape):
    """Set the currently loaded shape."""
    global _loaded_shape
    _loaded_shape = shape


@tool
def load_part_tool(filepath: str) -> str:
    """
    Load a CAD part file for analysis.

    Supports STEP (.step, .stp), IGES (.iges, .igs), and STL (.stl) formats.
    After loading, the part will be available for measurements and feature detection.

    Args:
        filepath: Path to the CAD file to load.

    Returns:
        Summary of the loaded part including volume, area, and topology.
    """
    try:
        from pycad3d.io.factory import load_part

        shape = load_part(filepath)
        set_loaded_shape(shape)

        summary = shape.summary()

        result_lines = [
            f"Successfully loaded: {summary['name']}",
            f"File: {summary['filepath']}",
            f"",
            f"Geometric Properties:",
            f"  Volume: {summary['volume']:.2f} mm3",
            f"  Surface Area: {summary['area']:.2f} mm2",
            f"  Center of Mass: ({summary['center_of_mass']['x']:.2f}, "
            f"{summary['center_of_mass']['y']:.2f}, {summary['center_of_mass']['z']:.2f})",
            f"  Bounding Box: {summary['bounding_box']['size_x']:.2f} x "
            f"{summary['bounding_box']['size_y']:.2f} x {summary['bounding_box']['size_z']:.2f} mm",
            f"",
            f"Topology:",
            f"  Solids: {summary['topology']['solids']}",
            f"  Faces: {summary['topology']['faces']}",
            f"  Edges: {summary['topology']['edges']}",
            f"  Vertices: {summary['topology']['vertices']}",
        ]

        return "\n".join(result_lines)

    except FileNotFoundError:
        return f"Error: File not found: {filepath}"
    except Exception as e:
        return f"Error loading file: {str(e)}"
