"""STL file format handler."""

from pathlib import Path
from typing import Union

from pycad3d.core.exceptions import FileLoadError, ShapeError
from pycad3d.core.shape import Shape
from pycad3d.io.base import CADReader, CADWriter

try:
    from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh
    from OCC.Core.StlAPI import StlAPI_Reader, StlAPI_Writer

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


class STLReader(CADReader):
    """
    Reader for STL files.

    STL (Stereolithography) files contain triangulated mesh data.
    Note: STL files lose the parametric/BREP information present in
    STEP/IGES files.
    """

    SUPPORTED_EXTENSIONS = (".stl",)

    def read(self, filepath: Union[str, Path]) -> Shape:
        """
        Read an STL file.

        Args:
            filepath: Path to the STL file.

        Returns:
            Shape object containing the loaded geometry.

        Raises:
            FileLoadError: If the file cannot be read or parsed.
        """
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required to read STL files")

        path = Path(filepath)
        if not path.exists():
            raise FileLoadError(str(filepath), "File does not exist")

        if not path.is_file():
            raise FileLoadError(str(filepath), "Path is not a file")

        reader = StlAPI_Reader()
        from OCC.Core.TopoDS import TopoDS_Shape

        occ_shape = TopoDS_Shape()
        success = reader.Read(occ_shape, str(path))

        if not success:
            raise FileLoadError(str(filepath), "STL reader failed to parse file")

        if occ_shape.IsNull():
            raise FileLoadError(str(filepath), "Loaded shape is null")

        return Shape(
            _shape=occ_shape,
            filepath=str(path.absolute()),
            name=path.stem,
        )


class STLWriter(CADWriter):
    """Writer for STL files."""

    SUPPORTED_EXTENSIONS = (".stl",)

    def __init__(
        self,
        ascii_mode: bool = False,
        linear_deflection: float = 0.1,
        angular_deflection: float = 0.5,
    ):
        """
        Initialize STL writer.

        Args:
            ascii_mode: If True, write ASCII STL; otherwise binary.
            linear_deflection: Linear deflection for mesh generation.
            angular_deflection: Angular deflection for mesh generation.
        """
        self.ascii_mode = ascii_mode
        self.linear_deflection = linear_deflection
        self.angular_deflection = angular_deflection

    def write(self, shape: Shape, filepath: Union[str, Path]) -> None:
        """
        Write a Shape to an STL file.

        Args:
            shape: Shape object to write.
            filepath: Output file path.

        Raises:
            ShapeError: If the shape cannot be written.
        """
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required to write STL files")

        path = Path(filepath)

        # Generate mesh
        mesh = BRepMesh_IncrementalMesh(
            shape.occ_shape,
            self.linear_deflection,
            False,
            self.angular_deflection,
            True,
        )
        mesh.Perform()

        if not mesh.IsDone():
            raise ShapeError("Failed to generate mesh for STL export")

        writer = StlAPI_Writer()
        writer.SetASCIIMode(self.ascii_mode)

        if not writer.Write(shape.occ_shape, str(path)):
            raise ShapeError(f"Failed to write STL file: {path}")
