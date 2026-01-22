"""Tests for analysis module."""

import pytest
import math


class TestProperties:
    """Tests for properties calculations."""

    def test_compute_volume(self, sample_box_shape):
        """Test volume computation."""
        from pycad3d.analysis.properties import compute_volume

        volume = compute_volume(sample_box_shape)
        assert volume == pytest.approx(6000.0, rel=0.01)

    def test_compute_surface_area(self, sample_box_shape):
        """Test surface area computation."""
        from pycad3d.analysis.properties import compute_surface_area

        area = compute_surface_area(sample_box_shape)
        assert area == pytest.approx(2200.0, rel=0.01)

    def test_compute_center_of_mass(self, sample_box_shape):
        """Test center of mass computation."""
        from pycad3d.analysis.properties import compute_center_of_mass

        com = compute_center_of_mass(sample_box_shape)
        # Center of 10x20x30 box at origin is (5, 10, 15)
        assert com.x == pytest.approx(5.0, rel=0.01)
        assert com.y == pytest.approx(10.0, rel=0.01)
        assert com.z == pytest.approx(15.0, rel=0.01)

    def test_compute_mass_properties(self, sample_box_shape):
        """Test mass properties computation."""
        from pycad3d.analysis.properties import compute_mass_properties

        props = compute_mass_properties(sample_box_shape)

        assert props.volume == pytest.approx(6000.0, rel=0.01)
        assert props.surface_area == pytest.approx(2200.0, rel=0.01)
        assert props.center_of_mass.x == pytest.approx(5.0, rel=0.01)

    def test_mass_properties_to_dict(self, sample_box_shape):
        """Test mass properties dictionary conversion."""
        from pycad3d.analysis.properties import compute_mass_properties

        props = compute_mass_properties(sample_box_shape)
        data = props.to_dict()

        assert "volume" in data
        assert "surface_area" in data
        assert "center_of_mass" in data


class TestDistance:
    """Tests for distance calculations."""

    def test_compute_distance_same_shape(self, sample_box_shape):
        """Test distance computation (same shape returns 0)."""
        from pycad3d.analysis.distance import compute_distance

        # Distance from shape to itself should be 0
        distance = compute_distance(sample_box_shape, sample_box_shape)
        assert distance == pytest.approx(0.0, abs=0.001)

    def test_distance_between_boxes(self, occ_available):
        """Test distance between two separate boxes."""
        if not occ_available:
            pytest.skip("pythonocc-core is not installed")

        from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeBox
        from OCC.Core.gp import gp_Pnt
        from pycad3d.core.shape import Shape
        from pycad3d.analysis.distance import compute_minimum_distance

        # Create first box at origin
        box1 = BRepPrimAPI_MakeBox(10.0, 10.0, 10.0).Shape()

        # Create second box offset by 20 in X
        box2 = BRepPrimAPI_MakeBox(gp_Pnt(20.0, 0.0, 0.0), gp_Pnt(30.0, 10.0, 10.0)).Shape()

        shape1 = Shape(_shape=box1, name="box1")
        shape2 = Shape(_shape=box2, name="box2")

        result = compute_minimum_distance(shape1, shape2)

        # Distance should be 10 (gap between boxes)
        assert result.distance == pytest.approx(10.0, rel=0.01)

    def test_distance_result_to_dict(self, sample_box_shape):
        """Test distance result dictionary conversion."""
        from pycad3d.analysis.distance import compute_minimum_distance

        result = compute_minimum_distance(sample_box_shape, sample_box_shape)
        data = result.to_dict()

        assert "distance" in data
        assert "point1" in data
        assert "point2" in data


class TestBounds:
    """Tests for bounding box calculations."""

    def test_compute_bounding_box(self, sample_box_shape):
        """Test bounding box computation."""
        from pycad3d.analysis.bounds import compute_bounding_box

        bbox = compute_bounding_box(sample_box_shape)

        assert bbox.size_x == pytest.approx(10.0, rel=0.01)
        assert bbox.size_y == pytest.approx(20.0, rel=0.01)
        assert bbox.size_z == pytest.approx(30.0, rel=0.01)

    def test_bounding_box_with_gap(self, sample_box_shape):
        """Test bounding box with gap."""
        from pycad3d.analysis.bounds import compute_bounding_box

        bbox = compute_bounding_box(sample_box_shape, gap=1.0)

        # Should be 2mm larger in each direction (1mm on each side)
        assert bbox.size_x == pytest.approx(12.0, rel=0.01)
        assert bbox.size_y == pytest.approx(22.0, rel=0.01)
        assert bbox.size_z == pytest.approx(32.0, rel=0.01)

    def test_oriented_bounding_box(self, sample_box_shape):
        """Test oriented bounding box computation."""
        from pycad3d.analysis.bounds import compute_oriented_bounding_box

        obb = compute_oriented_bounding_box(sample_box_shape)

        # For an axis-aligned box, OBB should match AABB
        assert obb.size_x == pytest.approx(10.0, rel=0.1)
        assert obb.size_y == pytest.approx(20.0, rel=0.1)
        assert obb.size_z == pytest.approx(30.0, rel=0.1)

    def test_shapes_overlap(self, occ_available):
        """Test shapes overlap detection."""
        if not occ_available:
            pytest.skip("pythonocc-core is not installed")

        from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeBox
        from OCC.Core.gp import gp_Pnt
        from pycad3d.core.shape import Shape
        from pycad3d.analysis.bounds import shapes_overlap

        # Create two overlapping boxes
        box1 = BRepPrimAPI_MakeBox(10.0, 10.0, 10.0).Shape()
        box2 = BRepPrimAPI_MakeBox(gp_Pnt(5.0, 0.0, 0.0), gp_Pnt(15.0, 10.0, 10.0)).Shape()

        shape1 = Shape(_shape=box1, name="box1")
        shape2 = Shape(_shape=box2, name="box2")

        assert shapes_overlap(shape1, shape2) is True

    def test_shapes_not_overlap(self, occ_available):
        """Test shapes non-overlap detection."""
        if not occ_available:
            pytest.skip("pythonocc-core is not installed")

        from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeBox
        from OCC.Core.gp import gp_Pnt
        from pycad3d.core.shape import Shape
        from pycad3d.analysis.bounds import shapes_overlap

        # Create two non-overlapping boxes
        box1 = BRepPrimAPI_MakeBox(10.0, 10.0, 10.0).Shape()
        box2 = BRepPrimAPI_MakeBox(gp_Pnt(20.0, 0.0, 0.0), gp_Pnt(30.0, 10.0, 10.0)).Shape()

        shape1 = Shape(_shape=box1, name="box1")
        shape2 = Shape(_shape=box2, name="box2")

        assert shapes_overlap(shape1, shape2) is False
