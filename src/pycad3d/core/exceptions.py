"""Custom exceptions for PyCAD3D."""


class PyCAD3DError(Exception):
    """Base exception for all PyCAD3D errors."""

    pass


class ShapeError(PyCAD3DError):
    """Error related to shape operations."""

    pass


class FileLoadError(PyCAD3DError):
    """Error loading CAD files."""

    def __init__(self, filepath: str, message: str = ""):
        self.filepath = filepath
        super().__init__(f"Failed to load '{filepath}': {message}" if message else f"Failed to load '{filepath}'")


class InvalidGeometryError(PyCAD3DError):
    """Error for invalid geometry operations."""

    pass


class FeatureDetectionError(PyCAD3DError):
    """Error during feature detection."""

    pass


class UnsupportedFormatError(FileLoadError):
    """Unsupported file format."""

    def __init__(self, filepath: str, format: str):
        self.format = format
        super().__init__(filepath, f"Unsupported format: {format}")
