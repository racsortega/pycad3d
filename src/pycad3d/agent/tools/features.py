"""Feature detection tool for the CAD agent."""

from typing import Optional

try:
    from langchain_core.tools import tool

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

    def tool(func):
        return func


@tool
def detect_features_tool(feature_type: Optional[str] = None) -> str:
    """
    Detect mechanical features in the currently loaded part.

    Detectable feature types:
    - "all": Detect all feature types (default)
    - "holes": Detect holes (through and blind)
    - "fillets": Detect fillets (rounded edges)
    - "chamfers": Detect chamfers (beveled edges)

    Args:
        feature_type: Type of features to detect. If None, detects all types.

    Returns:
        Summary of detected features with their parameters.
    """
    from pycad3d.agent.tools.load_part import get_loaded_shape
    from pycad3d.agent.tools.measure import set_detected_features

    shape = get_loaded_shape()
    if shape is None:
        return "Error: No part is currently loaded. Use load_part first."

    try:
        from pycad3d.features.detector import detect_features, FeatureDetectionResult
        from pycad3d.features.holes import detect_holes
        from pycad3d.features.fillets import detect_fillets, detect_chamfers

        if feature_type is None or feature_type == "all":
            result = detect_features(shape)

            # Cache features for distance measurements
            set_detected_features({
                "all_features": result.all_features,
                "holes": result.holes,
                "fillets": result.fillets,
                "chamfers": result.chamfers,
            })

            lines = [
                "Feature Detection Results:",
                f"",
                f"Summary:",
                f"  Total features: {result.total_count}",
                f"  Holes: {len(result.holes)}",
                f"  Fillets: {len(result.fillets)}",
                f"  Chamfers: {len(result.chamfers)}",
            ]

            if result.holes:
                lines.append(f"")
                lines.append(f"Holes:")
                for hole in result.holes:
                    lines.append(
                        f"  {hole.feature_id}: {hole.hole_type.name}, "
                        f"diameter={hole.diameter:.2f}mm, depth={hole.depth:.2f}mm"
                    )

            if result.fillets:
                lines.append(f"")
                lines.append(f"Fillets:")
                for fillet in result.fillets:
                    lines.append(
                        f"  {fillet.feature_id}: radius={fillet.radius:.2f}mm, "
                        f"length={fillet.length:.2f}mm"
                    )

            if result.chamfers:
                lines.append(f"")
                lines.append(f"Chamfers:")
                for chamfer in result.chamfers:
                    lines.append(
                        f"  {chamfer.feature_id}: width={chamfer.width:.2f}mm, "
                        f"angle={chamfer.angle:.1f}deg"
                    )

            return "\n".join(lines)

        elif feature_type == "holes":
            holes = detect_holes(shape)

            set_detected_features({
                "all_features": holes,
                "holes": holes,
                "fillets": [],
                "chamfers": [],
            })

            if not holes:
                return "No holes detected in this part."

            lines = [f"Detected {len(holes)} hole(s):", ""]
            for hole in holes:
                lines.append(
                    f"  {hole.feature_id}:\n"
                    f"    Type: {hole.hole_type.name}\n"
                    f"    Diameter: {hole.diameter:.2f} mm\n"
                    f"    Depth: {hole.depth:.2f} mm\n"
                    f"    Location: ({hole.location.x:.2f}, {hole.location.y:.2f}, {hole.location.z:.2f})\n"
                    f"    Axis: ({hole.axis_direction[0]:.2f}, {hole.axis_direction[1]:.2f}, {hole.axis_direction[2]:.2f})"
                )

            return "\n".join(lines)

        elif feature_type == "fillets":
            fillets = detect_fillets(shape)

            set_detected_features({
                "all_features": fillets,
                "holes": [],
                "fillets": fillets,
                "chamfers": [],
            })

            if not fillets:
                return "No fillets detected in this part."

            lines = [f"Detected {len(fillets)} fillet(s):", ""]
            for fillet in fillets:
                lines.append(
                    f"  {fillet.feature_id}:\n"
                    f"    Radius: {fillet.radius:.2f} mm\n"
                    f"    Length: {fillet.length:.2f} mm\n"
                    f"    Location: ({fillet.location.x:.2f}, {fillet.location.y:.2f}, {fillet.location.z:.2f})"
                )

            return "\n".join(lines)

        elif feature_type == "chamfers":
            chamfers = detect_chamfers(shape)

            set_detected_features({
                "all_features": chamfers,
                "holes": [],
                "fillets": [],
                "chamfers": chamfers,
            })

            if not chamfers:
                return "No chamfers detected in this part."

            lines = [f"Detected {len(chamfers)} chamfer(s):", ""]
            for chamfer in chamfers:
                lines.append(
                    f"  {chamfer.feature_id}:\n"
                    f"    Width: {chamfer.width:.2f} mm\n"
                    f"    Angle: {chamfer.angle:.1f} deg\n"
                    f"    Length: {chamfer.length:.2f} mm\n"
                    f"    Location: ({chamfer.location.x:.2f}, {chamfer.location.y:.2f}, {chamfer.location.z:.2f})"
                )

            return "\n".join(lines)

        else:
            return f"Unknown feature type: {feature_type}. Valid options: all, holes, fillets, chamfers"

    except Exception as e:
        return f"Error detecting features: {str(e)}"
