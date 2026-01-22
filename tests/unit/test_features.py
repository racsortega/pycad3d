"""Tests for features module."""

import pytest
import math


class TestFeatureTypes:
    """Tests for feature type enums."""

    def test_feature_type_enum(self):
        """Test FeatureType enum values."""
        from pycad3d.features.base import FeatureType

        assert FeatureType.THROUGH_HOLE is not None
        assert FeatureType.BLIND_HOLE is not None
        assert FeatureType.FILLET is not None
        assert FeatureType.CHAMFER is not None

    def test_hole_type_enum(self):
        """Test HoleType enum values."""
        from pycad3d.features.holes import HoleType

        assert HoleType.THROUGH is not None
        assert HoleType.BLIND is not None
        assert HoleType.COUNTERBORE is not None
        assert HoleType.COUNTERSINK is not None


class TestHoleFeature:
    """Tests for HoleFeature class."""

    def test_hole_feature_creation(self):
        """Test creating a hole feature."""
        from pycad3d.features.holes import HoleFeature, HoleType
        from pycad3d.core.shape import Point3D

        hole = HoleFeature(
            feature_id="HOLE_1",
            hole_type=HoleType.THROUGH,
            diameter=10.0,
            depth=20.0,
            _location=Point3D(0, 0, 0),
        )

        assert hole.feature_id == "HOLE_1"
        assert hole.diameter == 10.0
        assert hole.radius == 5.0
        assert hole.depth == 20.0

    def test_hole_feature_to_dict(self):
        """Test hole feature dictionary conversion."""
        from pycad3d.features.holes import HoleFeature, HoleType
        from pycad3d.core.shape import Point3D

        hole = HoleFeature(
            feature_id="HOLE_1",
            hole_type=HoleType.THROUGH,
            diameter=10.0,
            depth=20.0,
            _location=Point3D(5, 10, 15),
        )

        data = hole.to_dict()

        assert data["id"] == "HOLE_1"
        assert data["diameter"] == 10.0
        assert data["depth"] == 20.0
        assert data["location"]["x"] == 5


class TestFilletFeature:
    """Tests for FilletFeature class."""

    def test_fillet_feature_creation(self):
        """Test creating a fillet feature."""
        from pycad3d.features.fillets import FilletFeature
        from pycad3d.core.shape import Point3D

        fillet = FilletFeature(
            feature_id="FILLET_1",
            radius=2.5,
            length=50.0,
            _location=Point3D(0, 0, 0),
        )

        assert fillet.feature_id == "FILLET_1"
        assert fillet.radius == 2.5
        assert fillet.length == 50.0

    def test_fillet_feature_to_dict(self):
        """Test fillet feature dictionary conversion."""
        from pycad3d.features.fillets import FilletFeature
        from pycad3d.core.shape import Point3D

        fillet = FilletFeature(
            feature_id="FILLET_1",
            radius=2.5,
            length=50.0,
            _location=Point3D(0, 0, 0),
        )

        data = fillet.to_dict()

        assert data["id"] == "FILLET_1"
        assert data["radius"] == 2.5
        assert data["length"] == 50.0


class TestChamferFeature:
    """Tests for ChamferFeature class."""

    def test_chamfer_feature_creation(self):
        """Test creating a chamfer feature."""
        from pycad3d.features.fillets import ChamferFeature
        from pycad3d.core.shape import Point3D

        chamfer = ChamferFeature(
            feature_id="CHAMFER_1",
            width=1.0,
            height=1.0,
            angle=45.0,
            _location=Point3D(0, 0, 0),
        )

        assert chamfer.feature_id == "CHAMFER_1"
        assert chamfer.width == 1.0
        assert chamfer.angle == 45.0


class TestFeatureDetector:
    """Tests for FeatureDetector class."""

    def test_detector_creation(self):
        """Test creating a feature detector."""
        from pycad3d.features.detector import FeatureDetector

        detector = FeatureDetector()
        assert detector is not None

    def test_detect_features_on_box(self, sample_box_shape):
        """Test feature detection on a simple box (should find no features)."""
        from pycad3d.features.detector import detect_features

        result = detect_features(sample_box_shape)

        # A simple box has no holes, fillets, or chamfers
        assert len(result.holes) == 0
        assert len(result.fillets) == 0
        assert len(result.chamfers) == 0

    def test_detection_result_methods(self, sample_box_shape):
        """Test FeatureDetectionResult methods."""
        from pycad3d.features.detector import detect_features
        from pycad3d.features.base import FeatureType

        result = detect_features(sample_box_shape)

        # Test count method
        assert result.count(FeatureType.THROUGH_HOLE) == 0
        assert result.count("THROUGH_HOLE") == 0

        # Test get_by_type method
        holes = result.get_by_type(FeatureType.THROUGH_HOLE)
        assert len(holes) == 0

        # Test to_dict method
        data = result.to_dict()
        assert "summary" in data
        assert "holes" in data
        assert "fillets" in data
        assert "chamfers" in data


class TestAttributedAdjacencyGraph:
    """Tests for AAG."""

    def test_aag_creation(self):
        """Test creating an AAG."""
        try:
            import networkx
        except ImportError:
            pytest.skip("networkx is not installed")

        from pycad3d.features.graph import AttributedAdjacencyGraph

        aag = AttributedAdjacencyGraph()
        assert aag is not None
        assert aag.num_nodes == 0
        assert aag.num_edges == 0

    def test_aag_from_box(self, sample_box_shape):
        """Test building AAG from a box."""
        try:
            import networkx
        except ImportError:
            pytest.skip("networkx is not installed")

        from pycad3d.features.graph import AttributedAdjacencyGraph

        aag = AttributedAdjacencyGraph(sample_box_shape)

        # A box has 6 faces
        assert aag.num_nodes == 6

        # Each face of a box is adjacent to 4 other faces
        # Total edges = 6 * 4 / 2 = 12
        assert aag.num_edges == 12

    def test_aag_get_adjacent_faces(self, sample_box_shape):
        """Test getting adjacent faces."""
        try:
            import networkx
        except ImportError:
            pytest.skip("networkx is not installed")

        from pycad3d.features.graph import AttributedAdjacencyGraph

        aag = AttributedAdjacencyGraph(sample_box_shape)

        # Each face of a box should have 4 adjacent faces
        for face_id in range(1, 7):
            adjacent = aag.get_adjacent_faces(face_id)
            assert len(adjacent) == 4

    def test_aag_to_dict(self, sample_box_shape):
        """Test AAG dictionary conversion."""
        try:
            import networkx
        except ImportError:
            pytest.skip("networkx is not installed")

        from pycad3d.features.graph import AttributedAdjacencyGraph

        aag = AttributedAdjacencyGraph(sample_box_shape)
        data = aag.to_dict()

        assert "nodes" in data
        assert "edges" in data
        assert "statistics" in data
        assert len(data["nodes"]) == 6
