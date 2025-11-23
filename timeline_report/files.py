from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Union

class FileProvider(ABC):
    """Abstract base class for providing file paths for the report."""
    
    @property
    @abstractmethod
    def har_file(self) -> Path:
        """Return the path to the HAR file."""
        pass

    @property
    @abstractmethod
    def backend_file(self) -> Path:
        """Return the path to the backend CSV file."""
        pass

    @property
    @abstractmethod
    def react_file(self) -> Optional[Path]:
        """Return the path to the React JSON file, if available."""
        pass


class FolderFileProvider(FileProvider):
    """Finds files in a specific folder by extension."""
    
    def __init__(self, folder: Union[str, Path]):
        self.folder = Path(folder)
        if not self.folder.exists():
            raise FileNotFoundError(f"Folder not found: {self.folder}")

    def _find_file(self, ext: str) -> Optional[Path]:
        # Simple glob for the extension
        files = list(self.folder.glob(f"*{ext}"))
        return files[0] if files else None

    @property
    def har_file(self) -> Path:
        f = self._find_file(".har")
        if not f:
            raise FileNotFoundError(f"No .har file found in {self.folder}")
        return f

    @property
    def backend_file(self) -> Path:
        f = self._find_file(".csv")
        if not f:
            raise FileNotFoundError(f"No .csv file found in {self.folder}")
        return f

    @property
    def react_file(self) -> Optional[Path]:
        return self._find_file(".json")


class ExplicitFileProvider(FileProvider):
    """Uses explicitly provided file paths."""
    
    def __init__(self, har: Union[str, Path], backend: Union[str, Path], react: Optional[Union[str, Path]] = None):
        self._har = Path(har)
        self._backend = Path(backend)
        self._react = Path(react) if react else None

    @property
    def har_file(self) -> Path:
        if not self._har.exists():
             raise FileNotFoundError(f"HAR file not found: {self._har}")
        return self._har

    @property
    def backend_file(self) -> Path:
        if not self._backend.exists():
             raise FileNotFoundError(f"Backend file not found: {self._backend}")
        return self._backend

    @property
    def react_file(self) -> Optional[Path]:
        if self._react and not self._react.exists():
            return None
        return self._react
