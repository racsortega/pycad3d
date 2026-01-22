"""Main CLI entry point for PyCAD3D."""

import argparse
import sys
from pathlib import Path

try:
    from rich.console import Console
    from rich.table import Table

    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    parser = argparse.ArgumentParser(
        prog="pycad3d",
        description="Python CAD analysis tool for 3D mechanical parts",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Info command
    info_parser = subparsers.add_parser("info", help="Show part information")
    info_parser.add_argument("filepath", help="Path to CAD file (STEP, IGES, STL)")

    # Features command
    features_parser = subparsers.add_parser("features", help="Detect features in a part")
    features_parser.add_argument("filepath", help="Path to CAD file")
    features_parser.add_argument(
        "--type",
        choices=["all", "holes", "fillets", "chamfers"],
        default="all",
        help="Type of features to detect",
    )

    # Distance command
    distance_parser = subparsers.add_parser("distance", help="Measure distance between features")
    distance_parser.add_argument("filepath", help="Path to CAD file")
    distance_parser.add_argument("feature1", help="First feature ID")
    distance_parser.add_argument("feature2", help="Second feature ID")

    # Chat command
    chat_parser = subparsers.add_parser("chat", help="Start interactive chat")
    chat_parser.add_argument(
        "--model",
        default="claude-sonnet-4-20250514",
        help="Model to use for chat",
    )

    # Version command
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0",
    )

    return parser


def cmd_info(filepath: str) -> int:
    """Show part information."""
    try:
        from pycad3d.io.factory import load_part

        print(f"Loading {filepath}...")
        part = load_part(filepath)
        summary = part.summary()

        if RICH_AVAILABLE:
            console = Console()

            # Properties table
            table = Table(title=f"Part: {summary['name']}")
            table.add_column("Property", style="cyan")
            table.add_column("Value", style="green")

            table.add_row("File", summary["filepath"])
            table.add_row("Volume", f"{summary['volume']:.4f} mm3")
            table.add_row("Surface Area", f"{summary['area']:.4f} mm2")
            table.add_row(
                "Center of Mass",
                f"({summary['center_of_mass']['x']:.2f}, "
                f"{summary['center_of_mass']['y']:.2f}, "
                f"{summary['center_of_mass']['z']:.2f})",
            )
            table.add_row(
                "Bounding Box",
                f"{summary['bounding_box']['size_x']:.2f} x "
                f"{summary['bounding_box']['size_y']:.2f} x "
                f"{summary['bounding_box']['size_z']:.2f} mm",
            )
            table.add_row("Solids", str(summary["topology"]["solids"]))
            table.add_row("Faces", str(summary["topology"]["faces"]))
            table.add_row("Edges", str(summary["topology"]["edges"]))
            table.add_row("Vertices", str(summary["topology"]["vertices"]))

            console.print(table)
        else:
            print(f"\nPart: {summary['name']}")
            print(f"File: {summary['filepath']}")
            print(f"Volume: {summary['volume']:.4f} mm3")
            print(f"Surface Area: {summary['area']:.4f} mm2")
            print(
                f"Center of Mass: ({summary['center_of_mass']['x']:.2f}, "
                f"{summary['center_of_mass']['y']:.2f}, "
                f"{summary['center_of_mass']['z']:.2f})"
            )
            print(
                f"Bounding Box: {summary['bounding_box']['size_x']:.2f} x "
                f"{summary['bounding_box']['size_y']:.2f} x "
                f"{summary['bounding_box']['size_z']:.2f} mm"
            )
            print(f"Topology: {summary['topology']['solids']} solids, "
                  f"{summary['topology']['faces']} faces, "
                  f"{summary['topology']['edges']} edges, "
                  f"{summary['topology']['vertices']} vertices")

        return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def cmd_features(filepath: str, feature_type: str) -> int:
    """Detect features in a part."""
    try:
        from pycad3d.io.factory import load_part
        from pycad3d.features.detector import detect_features
        from pycad3d.features.holes import detect_holes
        from pycad3d.features.fillets import detect_fillets, detect_chamfers

        print(f"Loading {filepath}...")
        part = load_part(filepath)

        print(f"Detecting {feature_type} features...")

        if feature_type == "all":
            result = detect_features(part)
            print(result)
        elif feature_type == "holes":
            holes = detect_holes(part)
            print(f"Detected {len(holes)} hole(s)")
            for hole in holes:
                print(f"  {hole.feature_id}: {hole.hole_type.name}, "
                      f"D={hole.diameter:.2f}mm, depth={hole.depth:.2f}mm")
        elif feature_type == "fillets":
            fillets = detect_fillets(part)
            print(f"Detected {len(fillets)} fillet(s)")
            for fillet in fillets:
                print(f"  {fillet.feature_id}: R={fillet.radius:.2f}mm, "
                      f"L={fillet.length:.2f}mm")
        elif feature_type == "chamfers":
            chamfers = detect_chamfers(part)
            print(f"Detected {len(chamfers)} chamfer(s)")
            for chamfer in chamfers:
                print(f"  {chamfer.feature_id}: W={chamfer.width:.2f}mm, "
                      f"angle={chamfer.angle:.1f}deg")

        return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def cmd_distance(filepath: str, feature1: str, feature2: str) -> int:
    """Measure distance between features."""
    try:
        from pycad3d.io.factory import load_part
        from pycad3d.features.detector import detect_features

        print(f"Loading {filepath}...")
        part = load_part(filepath)

        print("Detecting features...")
        result = detect_features(part)

        # Find features
        f1 = result.get_by_id(feature1)
        f2 = result.get_by_id(feature2)

        if f1 is None:
            print(f"Feature not found: {feature1}")
            print(f"Available features: {[f.feature_id for f in result.all_features]}")
            return 1

        if f2 is None:
            print(f"Feature not found: {feature2}")
            print(f"Available features: {[f.feature_id for f in result.all_features]}")
            return 1

        # Calculate distance
        loc1 = f1.location
        loc2 = f2.location
        distance = loc1.distance_to(loc2)

        print(f"\nDistance between {feature1} and {feature2}:")
        print(f"  {distance:.4f} mm")
        print(f"\n{feature1} location: ({loc1.x:.2f}, {loc1.y:.2f}, {loc1.z:.2f})")
        print(f"{feature2} location: ({loc2.x:.2f}, {loc2.y:.2f}, {loc2.z:.2f})")

        return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def main() -> int:
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 0

    if args.command == "info":
        return cmd_info(args.filepath)
    elif args.command == "features":
        return cmd_features(args.filepath, args.type)
    elif args.command == "distance":
        return cmd_distance(args.filepath, args.feature1, args.feature2)
    elif args.command == "chat":
        from pycad3d.cli.chat import main as chat_main
        return chat_main()

    return 0


if __name__ == "__main__":
    sys.exit(main())
