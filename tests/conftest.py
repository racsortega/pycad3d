"""Pytest configuration and fixtures for PyCAD3D tests."""

import pytest
from pathlib import Path

# Test data directory
TEST_DATA_DIR = Path(__file__).parent / "test_data"


@pytest.fixture
def test_data_dir() -> Path:
    """Return the test data directory path."""
    return TEST_DATA_DIR


@pytest.fixture
def occ_available() -> bool:
    """Check if pythonocc-core is available."""
    try:
        from OCC.Core.TopoDS import TopoDS_Shape
        return True
    except ImportError:
        return False


@pytest.fixture
def skip_if_no_occ(occ_available):
    """Skip test if pythonocc-core is not available."""
    if not occ_available:
        pytest.skip("pythonocc-core is not installed")


@pytest.fixture
def sample_box_shape(occ_available):
    """Create a sample box shape for testing."""
    if not occ_available:
        pytest.skip("pythonocc-core is not installed")

    from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeBox
    from pycad3d.core.shape import Shape

    # Create a 10x20x30 box
    box_maker = BRepPrimAPI_MakeBox(10.0, 20.0, 30.0)
    occ_shape = box_maker.Shape()

    return Shape(_shape=occ_shape, name="test_box")


@pytest.fixture
def sample_cylinder_shape(occ_available):
    """Create a sample cylinder shape for testing."""
    if not occ_available:
        pytest.skip("pythonocc-core is not installed")

    from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from pycad3d.core.shape import Shape

    # Create a cylinder with radius 5 and height 20
    cyl_maker = BRepPrimAPI_MakeCylinder(5.0, 20.0)
    occ_shape = cyl_maker.Shape()

    return Shape(_shape=occ_shape, name="test_cylinder")
