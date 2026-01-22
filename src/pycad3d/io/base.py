"""Abstract base classes for CAD file I/O."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, Union

if TYPE_CHECKING:
    from pycad3d.core.shape import Shape


class CADReader(ABC):
    """Abstract base class for CAD file readers."""

    SUPPORTED_EXTENSIONS: tuple[str, ...] = ()

    @abstractmethod
    def read(self, filepath: Union[str, Path]) -> "Shape":
        """
        Read a CAD file and return a Shape.

        Args:
            filepath: Path to the CAD file.

        Returns:
            Shape object containing the loaded geometry.

        Raises:
            FileLoadError: If the file cannot be read.
        """
        pass

    @classmethod
    def supports(cls, filepath: Union[str, Path]) -> bool:
        """
        Check if this reader supports the given file.

        Args:
            filepath: Path to check.

        Returns:
            True if this reader can handle the file.
        """
        path = Path(filepath)
        return path.suffix.lower() in cls.SUPPORTED_EXTENSIONS


class CADWriter(ABC):
    """Abstract base class for CAD file writers."""

    SUPPORTED_EXTENSIONS: tuple[str, ...] = ()

    @abstractmethod
    def write(self, shape: "Shape", filepath: Union[str, Path]) -> None:
        """
        Write a Shape to a CAD file.

        Args:
            shape: Shape object to write.
            filepath: Output file path.

        Raises:
            ShapeError: If the shape cannot be written.
        """
        pass

    @classmethod
    def supports(cls, filepath: Union[str, Path]) -> bool:
        """
        Check if this writer supports the given file format.

        Args:
            filepath: Path to check.

        Returns:
            True if this writer can handle the format.
        """
        path = Path(filepath)
        return path.suffix.lower() in cls.SUPPORTED_EXTENSIONS
