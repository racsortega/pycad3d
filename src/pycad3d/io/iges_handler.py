"""IGES file format handler."""

from pathlib import Path
from typing import Union

from pycad3d.core.exceptions import FileLoadError, ShapeError
from pycad3d.core.shape import Shape
from pycad3d.io.base import CADReader, CADWriter

try:
    from OCC.Core.IFSelect import IFSelect_RetDone
    from OCC.Core.IGESControl import IGESControl_Reader, IGESControl_Writer

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


class IGESReader(CADReader):
    """
    Reader for IGES files.

    IGES (Initial Graphics Exchange Specification) is an older but still
    widely used format for CAD data exchange.
    """

    SUPPORTED_EXTENSIONS = (".iges", ".igs")

    def read(self, filepath: Union[str, Path]) -> Shape:
        """
        Read an IGES file.

        Args:
            filepath: Path to the IGES file.

        Returns:
            Shape object containing the loaded geometry.

        Raises:
            FileLoadError: If the file cannot be read or parsed.
        """
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required to read IGES files")

        path = Path(filepath)
        if not path.exists():
            raise FileLoadError(str(filepath), "File does not exist")

        if not path.is_file():
            raise FileLoadError(str(filepath), "Path is not a file")

        reader = IGESControl_Reader()
        status = reader.ReadFile(str(path))

        if status != IFSelect_RetDone:
            raise FileLoadError(str(filepath), f"IGES reader returned status: {status}")

        reader.TransferRoots()
        occ_shape = reader.OneShape()

        if occ_shape.IsNull():
            raise FileLoadError(str(filepath), "Loaded shape is null")

        return Shape(
            _shape=occ_shape,
            filepath=str(path.absolute()),
            name=path.stem,
        )


class IGESWriter(CADWriter):
    """Writer for IGES files."""

    SUPPORTED_EXTENSIONS = (".iges", ".igs")

    def write(self, shape: Shape, filepath: Union[str, Path]) -> None:
        """
        Write a Shape to an IGES file.

        Args:
            shape: Shape object to write.
            filepath: Output file path.

        Raises:
            ShapeError: If the shape cannot be written.
        """
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required to write IGES files")

        path = Path(filepath)

        writer = IGESControl_Writer()
        writer.AddShape(shape.occ_shape)

        if not writer.Write(str(path)):
            raise ShapeError(f"Failed to write IGES file: {path}")
