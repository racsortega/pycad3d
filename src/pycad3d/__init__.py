"""
PyCAD3D - Python CAD analysis tool with AI agent for mechanical engineering tasks.

This package provides:
- 3D CAD file loading (STEP, IGES, STL)
- Geometric analysis and measurements
- Feature detection (holes, fillets, chamfers)
- AI-powered conversational interface for CAD analysis
"""

from pycad3d.core.shape import Shape
from pycad3d.io.factory import load_part

__version__ = "0.1.0"
__all__ = ["Shape", "load_part", "__version__"]
