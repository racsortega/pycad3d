"""STEP file format handler (AP203/AP214)."""

from pathlib import Path
from typing import Union

from pycad3d.core.exceptions import FileLoadError, ShapeError
from pycad3d.core.shape import Shape
from pycad3d.io.base import CADReader, CADWriter

try:
    from OCC.Core.IFSelect import IFSelect_RetDone
    from OCC.Core.Interface import Interface_Static_SetCVal
    from OCC.Core.STEPControl import (
        STEPControl_AsIs,
        STEPControl_Reader,
        STEPControl_Writer,
    )

    OCC_AVAILABLE = True
except ImportError:
    OCC_AVAILABLE = False


class STEPReader(CADReader):
    """
    Reader for STEP files (AP203/AP214).

    STEP (Standard for the Exchange of Product Data) is the most common
    format for exchanging CAD data in engineering applications.
    """

    SUPPORTED_EXTENSIONS = (".step", ".stp")

    def read(self, filepath: Union[str, Path]) -> Shape:
        """
        Read a STEP file.

        Args:
            filepath: Path to the STEP file.

        Returns:
            Shape object containing the loaded geometry.

        Raises:
            FileLoadError: If the file cannot be read or parsed.
        """
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required to read STEP files")

        path = Path(filepath)
        if not path.exists():
            raise FileLoadError(str(filepath), "File does not exist")

        if not path.is_file():
            raise FileLoadError(str(filepath), "Path is not a file")

        reader = STEPControl_Reader()
        status = reader.ReadFile(str(path))

        if status != IFSelect_RetDone:
            raise FileLoadError(str(filepath), f"STEP reader returned status: {status}")

        reader.TransferRoots()
        occ_shape = reader.OneShape()

        if occ_shape.IsNull():
            raise FileLoadError(str(filepath), "Loaded shape is null")

        return Shape(
            _shape=occ_shape,
            filepath=str(path.absolute()),
            name=path.stem,
        )


class STEPWriter(CADWriter):
    """Writer for STEP files."""

    SUPPORTED_EXTENSIONS = (".step", ".stp")

    def __init__(self, application_protocol: str = "AP214"):
        """
        Initialize STEP writer.

        Args:
            application_protocol: STEP AP to use (AP203 or AP214).
        """
        self.application_protocol = application_protocol

    def write(self, shape: Shape, filepath: Union[str, Path]) -> None:
        """
        Write a Shape to a STEP file.

        Args:
            shape: Shape object to write.
            filepath: Output file path.

        Raises:
            ShapeError: If the shape cannot be written.
        """
        if not OCC_AVAILABLE:
            raise ImportError("pythonocc-core is required to write STEP files")

        path = Path(filepath)

        writer = STEPControl_Writer()
        Interface_Static_SetCVal("write.step.schema", self.application_protocol)

        status = writer.Transfer(shape.occ_shape, STEPControl_AsIs)
        if status != IFSelect_RetDone:
            raise ShapeError(f"Failed to transfer shape to STEP writer: status {status}")

        status = writer.Write(str(path))
        if status != IFSelect_RetDone:
            raise ShapeError(f"Failed to write STEP file: status {status}")
