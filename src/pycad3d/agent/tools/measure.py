"""Measurement tools for the CAD agent."""

from typing import Optional

try:
    from langchain_core.tools import tool

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

    def tool(func):
        return func


# Cache for detected features
_detected_features: Optional[dict] = None


def get_detected_features():
    """Get cached detected features."""
    global _detected_features
    return _detected_features


def set_detected_features(features: dict):
    """Cache detected features."""
    global _detected_features
    _detected_features = features


@tool
def measure_distance_tool(feature1_id: str, feature2_id: str) -> str:
    """
    Measure the minimum distance between two features.

    Features are identified by their IDs (e.g., "HOLE_1", "HOLE_2", "FILLET_1").
    The features must have been detected using detect_features first.

    Args:
        feature1_id: ID of the first feature (e.g., "HOLE_1").
        feature2_id: ID of the second feature (e.g., "HOLE_2").

    Returns:
        Distance measurement and closest points.
    """
    from pycad3d.agent.tools.load_part import get_loaded_shape

    shape = get_loaded_shape()
    if shape is None:
        return "Error: No part is currently loaded. Use load_part first."

    features = get_detected_features()
    if features is None:
        return "Error: Features not detected. Use detect_features first."

    try:
        # Find the features
        all_features = features.get("all_features", [])
        feature1 = None
        feature2 = None

        for f in all_features:
            if f.feature_id == feature1_id:
                feature1 = f
            if f.feature_id == feature2_id:
                feature2 = f

        if feature1 is None:
            return f"Error: Feature '{feature1_id}' not found. Available features: {[f.feature_id for f in all_features]}"

        if feature2 is None:
            return f"Error: Feature '{feature2_id}' not found. Available features: {[f.feature_id for f in all_features]}"

        # For holes, measure between their axis locations
        from pycad3d.features.holes import HoleFeature

        if isinstance(feature1, HoleFeature) and isinstance(feature2, HoleFeature):
            loc1 = feature1.location
            loc2 = feature2.location
            distance = loc1.distance_to(loc2)

            return (
                f"Distance between {feature1_id} and {feature2_id}:\n"
                f"  Center-to-center distance: {distance:.4f} mm\n"
                f"  {feature1_id} location: ({loc1.x:.2f}, {loc1.y:.2f}, {loc1.z:.2f})\n"
                f"  {feature2_id} location: ({loc2.x:.2f}, {loc2.y:.2f}, {loc2.z:.2f})\n"
                f"  {feature1_id} diameter: {feature1.diameter:.2f} mm\n"
                f"  {feature2_id} diameter: {feature2.diameter:.2f} mm\n"
                f"  Edge-to-edge distance: {distance - feature1.radius - feature2.radius:.4f} mm"
            )

        # For other features, use their face geometry
        if feature1.faces and feature2.faces:
            from pycad3d.analysis.distance import compute_minimum_distance

            result = compute_minimum_distance(feature1.faces[0], feature2.faces[0])

            return (
                f"Distance between {feature1_id} and {feature2_id}:\n"
                f"  Minimum distance: {result.distance:.4f} mm\n"
                f"  Closest point on {feature1_id}: ({result.point1.x:.2f}, {result.point1.y:.2f}, {result.point1.z:.2f})\n"
                f"  Closest point on {feature2_id}: ({result.point2.x:.2f}, {result.point2.y:.2f}, {result.point2.z:.2f})"
            )

        # Fallback to location-based distance
        loc1 = feature1.location
        loc2 = feature2.location
        distance = loc1.distance_to(loc2)

        return (
            f"Distance between {feature1_id} and {feature2_id}:\n"
            f"  Location distance: {distance:.4f} mm\n"
            f"  {feature1_id} location: ({loc1.x:.2f}, {loc1.y:.2f}, {loc1.z:.2f})\n"
            f"  {feature2_id} location: ({loc2.x:.2f}, {loc2.y:.2f}, {loc2.z:.2f})"
        )

    except Exception as e:
        return f"Error measuring distance: {str(e)}"


@tool
def measure_face_distance_tool(face1_index: int, face2_index: int) -> str:
    """
    Measure the minimum distance between two faces by their index.

    Face indices start at 1 and correspond to the order faces are enumerated.

    Args:
        face1_index: Index of the first face (1-based).
        face2_index: Index of the second face (1-based).

    Returns:
        Distance measurement and closest points.
    """
    from pycad3d.agent.tools.load_part import get_loaded_shape

    shape = get_loaded_shape()
    if shape is None:
        return "Error: No part is currently loaded. Use load_part first."

    try:
        faces = list(shape.faces())

        if face1_index < 1 or face1_index > len(faces):
            return f"Error: Face index {face1_index} out of range. Part has {len(faces)} faces."

        if face2_index < 1 or face2_index > len(faces):
            return f"Error: Face index {face2_index} out of range. Part has {len(faces)} faces."

        face1 = faces[face1_index - 1]
        face2 = faces[face2_index - 1]

        from pycad3d.analysis.distance import compute_minimum_distance

        result = compute_minimum_distance(face1.occ_face, face2.occ_face)

        return (
            f"Distance between Face {face1_index} and Face {face2_index}:\n"
            f"  Minimum distance: {result.distance:.4f} mm\n"
            f"  Face {face1_index} type: {face1.surface_type.name}\n"
            f"  Face {face2_index} type: {face2.surface_type.name}\n"
            f"  Closest point on Face {face1_index}: ({result.point1.x:.2f}, {result.point1.y:.2f}, {result.point1.z:.2f})\n"
            f"  Closest point on Face {face2_index}: ({result.point2.x:.2f}, {result.point2.y:.2f}, {result.point2.z:.2f})"
        )

    except Exception as e:
        return f"Error measuring distance: {str(e)}"
