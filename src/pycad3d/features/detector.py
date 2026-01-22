"""Main feature detection engine."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional, Union

from pycad3d.core.shape import Shape
from pycad3d.features.base import Feature, FeatureType
from pycad3d.features.holes import HoleFeature, detect_holes
from pycad3d.features.fillets import FilletFeature, ChamferFeature, detect_fillets, detect_chamfers

if TYPE_CHECKING:
    from pycad3d.features.graph import AttributedAdjacencyGraph


@dataclass
class FeatureDetectionResult:
    """
    Result of feature detection containing all recognized features.
    """

    holes: list[HoleFeature] = field(default_factory=list)
    fillets: list[FilletFeature] = field(default_factory=list)
    chamfers: list[ChamferFeature] = field(default_factory=list)
    other_features: list[Feature] = field(default_factory=list)

    @property
    def all_features(self) -> list[Feature]:
        """Get all detected features."""
        return self.holes + self.fillets + self.chamfers + self.other_features

    @property
    def total_count(self) -> int:
        """Total number of detected features."""
        return len(self.all_features)

    def count(self, feature_type: Union[FeatureType, str]) -> int:
        """
        Count features of a specific type.

        Args:
            feature_type: FeatureType enum or string name.

        Returns:
            Number of features of that type.
        """
        if isinstance(feature_type, str):
            try:
                feature_type = FeatureType[feature_type]
            except KeyError:
                return 0

        return sum(1 for f in self.all_features if f.feature_type == feature_type)

    def get_by_type(self, feature_type: Union[FeatureType, str]) -> list[Feature]:
        """
        Get all features of a specific type.

        Args:
            feature_type: FeatureType enum or string name.

        Returns:
            List of features of that type.
        """
        if isinstance(feature_type, str):
            try:
                feature_type = FeatureType[feature_type]
            except KeyError:
                return []

        return [f for f in self.all_features if f.feature_type == feature_type]

    def get_by_id(self, feature_id: str) -> Optional[Feature]:
        """
        Get a feature by its ID.

        Args:
            feature_id: Feature ID string.

        Returns:
            Feature if found, None otherwise.
        """
        for f in self.all_features:
            if f.feature_id == feature_id:
                return f
        return None

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "summary": {
                "total_features": self.total_count,
                "holes": len(self.holes),
                "fillets": len(self.fillets),
                "chamfers": len(self.chamfers),
                "other": len(self.other_features),
            },
            "holes": [h.to_dict() for h in self.holes],
            "fillets": [f.to_dict() for f in self.fillets],
            "chamfers": [c.to_dict() for c in self.chamfers],
            "other": [o.to_dict() for o in self.other_features],
        }

    def __str__(self) -> str:
        lines = [
            f"Feature Detection Result:",
            f"  Holes: {len(self.holes)}",
            f"  Fillets: {len(self.fillets)}",
            f"  Chamfers: {len(self.chamfers)}",
            f"  Total: {self.total_count}",
        ]
        return "\n".join(lines)


class FeatureDetector:
    """
    Main feature detection engine.

    Coordinates multiple feature recognizers to identify
    mechanical features in a CAD model.
    """

    def __init__(self, use_aag: bool = False):
        """
        Initialize the feature detector.

        Args:
            use_aag: Whether to build and use AAG for detection.
        """
        self.use_aag = use_aag
        self._aag: Optional["AttributedAdjacencyGraph"] = None

    def detect(self, shape: Shape) -> FeatureDetectionResult:
        """
        Detect all features in a shape.

        Args:
            shape: Shape to analyze.

        Returns:
            FeatureDetectionResult containing all detected features.
        """
        result = FeatureDetectionResult()

        # Build AAG if requested
        if self.use_aag:
            from pycad3d.features.graph import AttributedAdjacencyGraph

            self._aag = AttributedAdjacencyGraph(shape)

        # Detect holes
        try:
            result.holes = detect_holes(shape)
        except Exception:
            result.holes = []

        # Detect fillets
        try:
            result.fillets = detect_fillets(shape)
        except Exception:
            result.fillets = []

        # Detect chamfers
        try:
            result.chamfers = detect_chamfers(shape)
        except Exception:
            result.chamfers = []

        return result

    @property
    def aag(self) -> Optional["AttributedAdjacencyGraph"]:
        """Get the AAG if it was built."""
        return self._aag


def detect_features(
    shape: Shape,
    use_aag: bool = False,
) -> FeatureDetectionResult:
    """
    Convenience function to detect all features in a shape.

    Args:
        shape: Shape to analyze.
        use_aag: Whether to use AAG-based detection.

    Returns:
        FeatureDetectionResult containing all detected features.

    Example:
        >>> part = load_part("bracket.step")
        >>> features = detect_features(part)
        >>> print(f"Found {features.count('THROUGH_HOLE')} through holes")
    """
    detector = FeatureDetector(use_aag=use_aag)
    return detector.detect(shape)
