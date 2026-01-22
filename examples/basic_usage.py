"""
Basic usage example for PyCAD3D.

This example demonstrates how to:
1. Load a CAD file
2. Get geometric properties
3. Detect features
4. Measure distances
"""

from pathlib import Path


def main():
    # Import PyCAD3D modules
    from pycad3d import load_part
    from pycad3d.analysis.properties import compute_mass_properties
    from pycad3d.analysis.distance import compute_distance
    from pycad3d.analysis.bounds import compute_bounding_box, compute_oriented_bounding_box
    from pycad3d.features.detector import detect_features

    # Example: Load a STEP file
    # Replace with your actual file path
    filepath = "path/to/your/part.step"

    # Check if file exists
    if not Path(filepath).exists():
        print(f"File not found: {filepath}")
        print("\nTo run this example, replace 'filepath' with a valid STEP file path.")
        print("\nExample usage:")
        print("  part = load_part('bracket.step')")
        return

    # Load the part
    print(f"Loading {filepath}...")
    part = load_part(filepath)

    # Get basic properties
    print(f"\n=== Part: {part.name} ===")
    print(f"Volume: {part.volume:.2f} mm3")
    print(f"Surface Area: {part.area:.2f} mm2")

    # Center of mass
    com = part.center_of_mass
    print(f"Center of Mass: ({com.x:.2f}, {com.y:.2f}, {com.z:.2f})")

    # Bounding box
    bbox = part.bounding_box
    print(f"Bounding Box: {bbox.size_x:.2f} x {bbox.size_y:.2f} x {bbox.size_z:.2f} mm")

    # Topology
    print(f"\n=== Topology ===")
    print(f"Solids: {part.num_solids}")
    print(f"Faces: {part.num_faces}")
    print(f"Edges: {part.num_edges}")
    print(f"Vertices: {part.num_vertices}")

    # Detect features
    print(f"\n=== Feature Detection ===")
    features = detect_features(part)
    print(features)

    # List holes
    if features.holes:
        print(f"\nDetected Holes:")
        for hole in features.holes:
            print(f"  {hole.feature_id}: D={hole.diameter:.2f}mm, "
                  f"depth={hole.depth:.2f}mm, type={hole.hole_type.name}")

    # Measure distance between holes if we have at least 2
    if len(features.holes) >= 2:
        h1 = features.holes[0]
        h2 = features.holes[1]
        distance = h1.location.distance_to(h2.location)
        print(f"\nDistance between {h1.feature_id} and {h2.feature_id}: {distance:.2f} mm")

    # Iterate over faces and analyze surface types
    print(f"\n=== Face Analysis ===")
    face_types = {}
    for face in part.faces():
        face_type = face.surface_type.name
        face_types[face_type] = face_types.get(face_type, 0) + 1

    for surface_type, count in sorted(face_types.items()):
        print(f"  {surface_type}: {count}")


if __name__ == "__main__":
    main()
