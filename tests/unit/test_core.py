"""Tests for core module."""

import pytest
import math


class TestPoint3D:
    """Tests for Point3D class."""

    def test_point_creation(self):
        """Test basic point creation."""
        from pycad3d.core.shape import Point3D

        p = Point3D(1.0, 2.0, 3.0)
        assert p.x == 1.0
        assert p.y == 2.0
        assert p.z == 3.0

    def test_distance_calculation(self):
        """Test distance calculation between points."""
        from pycad3d.core.shape import Point3D

        p1 = Point3D(0, 0, 0)
        p2 = Point3D(3, 4, 0)

        distance = p1.distance_to(p2)
        assert distance == pytest.approx(5.0)

    def test_distance_3d(self):
        """Test 3D distance calculation."""
        from pycad3d.core.shape import Point3D

        p1 = Point3D(0, 0, 0)
        p2 = Point3D(1, 1, 1)

        distance = p1.distance_to(p2)
        assert distance == pytest.approx(math.sqrt(3))


class TestBoundingBox:
    """Tests for BoundingBox class."""

    def test_bounding_box_creation(self):
        """Test bounding box creation."""
        from pycad3d.core.shape import BoundingBox, Point3D

        bbox = BoundingBox(
            min_point=Point3D(0, 0, 0),
            max_point=Point3D(10, 20, 30),
        )

        assert bbox.size_x == 10
        assert bbox.size_y == 20
        assert bbox.size_z == 30

    def test_bounding_box_center(self):
        """Test bounding box center calculation."""
        from pycad3d.core.shape import BoundingBox, Point3D

        bbox = BoundingBox(
            min_point=Point3D(0, 0, 0),
            max_point=Point3D(10, 20, 30),
        )

        center = bbox.center
        assert center.x == 5
        assert center.y == 10
        assert center.z == 15

    def test_bounding_box_diagonal(self):
        """Test bounding box diagonal calculation."""
        from pycad3d.core.shape import BoundingBox, Point3D

        bbox = BoundingBox(
            min_point=Point3D(0, 0, 0),
            max_point=Point3D(3, 4, 0),
        )

        assert bbox.diagonal == pytest.approx(5.0)


class TestShape:
    """Tests for Shape class."""

    def test_shape_volume(self, sample_box_shape):
        """Test volume calculation."""
        # 10 x 20 x 30 = 6000
        assert sample_box_shape.volume == pytest.approx(6000.0, rel=0.01)

    def test_shape_area(self, sample_box_shape):
        """Test surface area calculation."""
        # 2*(10*20 + 10*30 + 20*30) = 2*(200 + 300 + 600) = 2200
        assert sample_box_shape.area == pytest.approx(2200.0, rel=0.01)

    def test_shape_num_faces(self, sample_box_shape):
        """Test face count."""
        # A box has 6 faces
        assert sample_box_shape.num_faces == 6

    def test_shape_bounding_box(self, sample_box_shape):
        """Test bounding box."""
        bbox = sample_box_shape.bounding_box
        assert bbox.size_x == pytest.approx(10.0, rel=0.01)
        assert bbox.size_y == pytest.approx(20.0, rel=0.01)
        assert bbox.size_z == pytest.approx(30.0, rel=0.01)

    def test_shape_summary(self, sample_box_shape):
        """Test summary generation."""
        summary = sample_box_shape.summary()

        assert summary["name"] == "test_box"
        assert "volume" in summary
        assert "area" in summary
        assert "center_of_mass" in summary
        assert "bounding_box" in summary
        assert "topology" in summary

    def test_cylinder_volume(self, sample_cylinder_shape):
        """Test cylinder volume calculation."""
        # pi * r^2 * h = pi * 25 * 20 = 500*pi
        expected = math.pi * 25 * 20
        assert sample_cylinder_shape.volume == pytest.approx(expected, rel=0.01)


class TestTopologyExplorer:
    """Tests for TopologyExplorer class."""

    def test_face_iteration(self, sample_box_shape):
        """Test iterating over faces."""
        faces = list(sample_box_shape.faces())
        assert len(faces) == 6

    def test_edge_iteration(self, sample_box_shape):
        """Test iterating over edges."""
        edges = list(sample_box_shape.edges())
        # A box has 12 edges
        assert len(edges) == 12

    def test_vertex_iteration(self, sample_box_shape):
        """Test iterating over vertices."""
        vertices = list(sample_box_shape.vertices())
        # A box has 8 vertices
        assert len(vertices) == 8


class TestExceptions:
    """Tests for custom exceptions."""

    def test_pycad3d_error(self):
        """Test base exception."""
        from pycad3d.core.exceptions import PyCAD3DError

        with pytest.raises(PyCAD3DError):
            raise PyCAD3DError("Test error")

    def test_file_load_error(self):
        """Test file load error."""
        from pycad3d.core.exceptions import FileLoadError

        error = FileLoadError("/path/to/file.step", "Test message")
        assert "/path/to/file.step" in str(error)
        assert "Test message" in str(error)

    def test_unsupported_format_error(self):
        """Test unsupported format error."""
        from pycad3d.core.exceptions import UnsupportedFormatError

        error = UnsupportedFormatError("/path/to/file.xyz", ".xyz")
        assert ".xyz" in str(error)
