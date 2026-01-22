"""Factory for CAD file I/O operations."""

from pathlib import Path
from typing import Optional, Type, Union

from pycad3d.core.exceptions import UnsupportedFormatError
from pycad3d.core.shape import Shape
from pycad3d.io.base import CADReader, CADWriter
from pycad3d.io.iges_handler import IGESReader, IGESWriter
from pycad3d.io.step_handler import STEPReader, STEPWriter
from pycad3d.io.stl_handler import STLReader, STLWriter

# Registry of available readers and writers
_READERS: list[Type[CADReader]] = [
    STEPReader,
    IGESReader,
    STLReader,
]

_WRITERS: list[Type[CADWriter]] = [
    STEPWriter,
    IGESWriter,
    STLWriter,
]


def get_reader_for_file(filepath: Union[str, Path]) -> CADReader:
    """
    Get the appropriate reader for a file based on its extension.

    Args:
        filepath: Path to the file.

    Returns:
        Instantiated CADReader for the file format.

    Raises:
        UnsupportedFormatError: If no reader supports the file format.
    """
    path = Path(filepath)
    extension = path.suffix.lower()

    for reader_class in _READERS:
        if reader_class.supports(filepath):
            return reader_class()

    raise UnsupportedFormatError(str(filepath), extension)


def get_writer_for_file(filepath: Union[str, Path]) -> CADWriter:
    """
    Get the appropriate writer for a file based on its extension.

    Args:
        filepath: Path to the file.

    Returns:
        Instantiated CADWriter for the file format.

    Raises:
        UnsupportedFormatError: If no writer supports the file format.
    """
    path = Path(filepath)
    extension = path.suffix.lower()

    for writer_class in _WRITERS:
        if writer_class.supports(filepath):
            return writer_class()

    raise UnsupportedFormatError(str(filepath), extension)


def load_part(filepath: Union[str, Path], name: Optional[str] = None) -> Shape:
    """
    Load a CAD file and return a Shape.

    This is the main entry point for loading CAD files. It automatically
    selects the appropriate reader based on the file extension.

    Supported formats:
    - STEP (.step, .stp) - Primary engineering format
    - IGES (.iges, .igs) - Legacy format
    - STL (.stl) - Mesh format

    Args:
        filepath: Path to the CAD file.
        name: Optional name for the shape (defaults to filename).

    Returns:
        Shape object containing the loaded geometry.

    Raises:
        FileLoadError: If the file cannot be read.
        UnsupportedFormatError: If the format is not supported.

    Example:
        >>> part = load_part("bracket.step")
        >>> print(f"Volume: {part.volume} mm3")
    """
    reader = get_reader_for_file(filepath)
    shape = reader.read(filepath)

    if name:
        shape.name = name

    return shape


def save_part(shape: Shape, filepath: Union[str, Path]) -> None:
    """
    Save a Shape to a CAD file.

    Automatically selects the appropriate writer based on the file extension.

    Args:
        shape: Shape object to save.
        filepath: Output file path.

    Raises:
        ShapeError: If the shape cannot be written.
        UnsupportedFormatError: If the format is not supported.

    Example:
        >>> save_part(shape, "output.step")
    """
    writer = get_writer_for_file(filepath)
    writer.write(shape, filepath)


def get_supported_extensions() -> dict[str, list[str]]:
    """
    Get all supported file extensions.

    Returns:
        Dictionary with 'read' and 'write' keys containing lists of extensions.
    """
    read_extensions = []
    for reader_class in _READERS:
        read_extensions.extend(reader_class.SUPPORTED_EXTENSIONS)

    write_extensions = []
    for writer_class in _WRITERS:
        write_extensions.extend(writer_class.SUPPORTED_EXTENSIONS)

    return {
        "read": sorted(set(read_extensions)),
        "write": sorted(set(write_extensions)),
    }
