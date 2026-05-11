"""Storage tools for file operations with extensible backend architecture."""

from abc import ABC, abstractmethod
from typing import List

from crewai.tools import tool


class StorageBackend(ABC):
    """Abstract base class for storage backends."""

    @abstractmethod
    def save_file(self, path: str, content: str) -> str:
        """Save content to a file at the specified path."""
        pass

    @abstractmethod
    def read_file(self, path: str) -> str:
        """Read content from a file at the specified path."""
        pass

    @abstractmethod
    def list_files(self, directory: str) -> List[str]:
        """List files in the specified directory."""
        pass

    @abstractmethod
    def delete_file(self, path: str) -> str:
        """Delete the file at the specified path."""
        pass

    @abstractmethod
    def file_exists(self, path: str) -> bool:
        """Check if a file exists at the specified path."""
        pass

    @abstractmethod
    def ensure_directory(self, path: str) -> str:
        """Ensure the directory exists at the specified path."""
        pass


class LocalStorageBackend(StorageBackend):
    """Local filesystem storage backend implementation."""

    def save_file(self, path: str, content: str) -> str:
        """Save content to a file at the specified path."""
        try:
            # Ensure directory exists
            import os
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            return f"File saved successfully to {path}"
        except Exception as e:
            return f"Error saving file to {path}: {str(e)}"

    def read_file(self, path: str) -> str:
        """Read content from a file at the specified path."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f"Error reading file from {path}: {str(e)}"

    def list_files(self, directory: str) -> List[str]:
        """List files in the specified directory."""
        try:
            import os
            if not os.path.exists(directory):
                return []
            return [f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]
        except Exception as e:
            return [f"Error listing files in {directory}: {str(e)}"]

    def delete_file(self, path: str) -> str:
        """Delete the file at the specified path."""
        try:
            import os
            if os.path.exists(path):
                os.remove(path)
                return f"File {path} deleted successfully"
            else:
                return f"File {path} does not exist"
        except Exception as e:
            return f"Error deleting file {path}: {str(e)}"

    def file_exists(self, path: str) -> bool:
        """Check if a file exists at the specified path."""
        import os
        return os.path.exists(path)

    def ensure_directory(self, path: str) -> str:
        """Ensure the directory exists at the specified path."""
        try:
            import os
            os.makedirs(path, exist_ok=True)
            return f"Directory ensured: {path}"
        except Exception as e:
            return f"Error creating directory {path}: {str(e)}"


class StorageTool:
    """Reusable storage tool class with pluggable backends."""

    def __init__(self, backend: StorageBackend = None):
        """Initialize with a storage backend (defaults to local filesystem)."""
        self.backend = backend or LocalStorageBackend()

    def save_file(self, path: str, content: str) -> str:
        """Save content to a file."""
        return self.backend.save_file(path, content)

    def read_file(self, path: str) -> str:
        """Read content from a file."""
        return self.backend.read_file(path)

    def list_files(self, directory: str) -> List[str]:
        """List files in a directory."""
        return self.backend.list_files(directory)

    def delete_file(self, path: str) -> str:
        """Delete a file."""
        return self.backend.delete_file(path)


# Global instance for tool functions
_storage_tool = StorageTool()


@tool("Save File")
def save_file(path: str, content: str) -> str:
    """Save content to a file at the specified path.

    Args:
        path: The file path where to save the content
        content: The content to save to the file
    """
    return _storage_tool.save_file(path, content)


@tool("Read File")
def read_file(path: str) -> str:
    """Read content from a file at the specified path.

    Args:
        path: The file path to read from
    """
    return _storage_tool.read_file(path)


@tool("List Files")
def list_files(directory: str) -> str:
    """List files in the specified directory.

    Args:
        directory: The directory path to list files from
    """
    files = _storage_tool.list_files(directory)
    if files and not files[0].startswith("Error"):
        return "\n".join(files)
    else:
        return files[0] if files else "No files found"


@tool("Delete File")
def delete_file(path: str) -> str:
    """Delete the file at the specified path.

    Args:
        path: The file path to delete
    """
    return _storage_tool.delete_file(path)