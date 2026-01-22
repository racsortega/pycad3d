"""Base classes for feature recognition."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING, Any, Optional

from pycad3d.core.shape import Point3D

if TYPE_CHECKING:
    from OCC.Core.TopoDS import TopoDS_Face


class FeatureType(Enum):
    """Classification of mechanical features."""

    # Hole types
    THROUGH_HOLE = auto()
    BLIND_HOLE = auto()
    COUNTERBORE = auto()
    COUNTERSINK = auto()
    THREADED_HOLE = auto()

    # Edge treatments
    FILLET = auto()
    CHAMFER = auto()

    # Surface features
    POCKET = auto()
    SLOT = auto()
    BOSS = auto()
    RIB = auto()

    # Other
    PLANAR_FACE = auto()
    CYLINDRICAL_FACE = auto()
    CONICAL_FACE = auto()
    SPHERICAL_FACE = auto()
    FREEFORM_FACE = auto()
    UNKNOWN = auto()


@dataclass
class Feature(ABC):
    """
    Base class for all recognized features.

    A feature is a meaningful geometric entity that has engineering
    significance, such as a hole, fillet, pocket, etc.
    """

    feature_id: str
    feature_type: FeatureType
    faces: list["TopoDS_Face"] = field(default_factory=list, repr=False)
    parameters: dict[str, Any] = field(default_factory=dict)

    @property
    @abstractmethod
    def location(self) -> Point3D:
        """Get the characteristic location of this feature."""
        pass

    @abstractmethod
    def to_dict(self) -> dict:
        """Convert feature to dictionary representation."""
        pass

    def __str__(self) -> str:
        return f"{self.feature_type.name}({self.feature_id})"


@dataclass
class GenericFeature(Feature):
    """Generic feature for unclassified geometry."""

    _location: Point3D = field(default_factory=lambda: Point3D(0, 0, 0))

    @property
    def location(self) -> Point3D:
        return self._location

    def to_dict(self) -> dict:
        return {
            "id": self.feature_id,
            "type": self.feature_type.name,
            "location": {
                "x": self.location.x,
                "y": self.location.y,
                "z": self.location.z,
            },
            "parameters": self.parameters,
        }


class FeatureRecognizer(ABC):
    """Abstract base class for feature recognizers."""

    @property
    @abstractmethod
    def recognized_types(self) -> list[FeatureType]:
        """Return the feature types this recognizer can detect."""
        pass

    @abstractmethod
    def recognize(self, shape: Any) -> list[Feature]:
        """
        Recognize features in a shape.

        Args:
            shape: Shape to analyze.

        Returns:
            List of recognized features.
        """
        pass
