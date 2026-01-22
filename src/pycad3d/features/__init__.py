"""Feature recognition for CAD shapes."""

from pycad3d.features.base import Feature, FeatureType
from pycad3d.features.detector import FeatureDetector, detect_features
from pycad3d.features.holes import HoleFeature, HoleType, detect_holes
from pycad3d.features.fillets import FilletFeature, ChamferFeature, detect_fillets, detect_chamfers
from pycad3d.features.graph import AttributedAdjacencyGraph, AAGNode, AAGEdge

__all__ = [
    "Feature",
    "FeatureType",
    "FeatureDetector",
    "detect_features",
    "HoleFeature",
    "HoleType",
    "detect_holes",
    "FilletFeature",
    "ChamferFeature",
    "detect_fillets",
    "detect_chamfers",
    "AttributedAdjacencyGraph",
    "AAGNode",
    "AAGEdge",
]
