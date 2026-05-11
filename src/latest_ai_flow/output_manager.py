"""
Output management and persistence for generated reports.

Handles:
- Organizing reports by query type
- Timestamp-based file naming
- Automatic directory creation
- Report index generation
- Configurable storage backend (local or cloud)
"""

from pathlib import Path
from datetime import datetime
from typing import Optional
import json
import logging

from latest_ai_flow.config import Config

logger = logging.getLogger(__name__)


class OutputManager:
    """Manages report organization and persistence with configurable storage backends."""

    def __init__(self, base_dir: Optional[str] = None, use_storage_backend: bool = True):
        """
        Initialize output manager.
        
        Args:
            base_dir: Base output directory (defaults to Config.OUTPUT_DIR)
            use_storage_backend: If True, use configurable storage backend from config.
                                If False, always use local filesystem.
        """
        self.base_dir = Path(base_dir or Config.OUTPUT_DIR)
        self.use_storage_backend = use_storage_backend
        self.storage_backend = None
        
        # Initialize storage backend if requested
        if use_storage_backend:
            self._initialize_storage_backend()
        
        # Always ensure base directory exists for local operations
        if not self.storage_backend:
            self.base_dir.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Output manager initialized with base directory: {self.base_dir}")
        else:
            logger.info(f"Output manager initialized with {Config.get_storage_mode()} storage backend")

    def _initialize_storage_backend(self) -> None:
        """
        Initialize the configured storage backend.
        
        Attempts to load the storage backend based on Config.STORAGE_MODE.
        Falls back gracefully to local filesystem if backend initialization fails.
        """
        try:
            from latest_ai_flow.tools.storage_factory import get_storage_backend
            
            self.storage_backend = get_storage_backend()
            mode = Config.get_storage_mode()
            logger.info(f"Storage backend initialized: {mode}")
        except Exception as e:
            logger.warning(f"Failed to initialize storage backend: {e}. Using local filesystem.")
            self.storage_backend = None

    def get_query_type_dir(self, query_type: str) -> Path:
        """
        Get or create directory for a specific query type.
        
        Args:
            query_type: Type of query (e.g., "stock_ticker", "sector_analysis")
            
        Returns:
            Path to query type directory (for local storage)
        """
        # Normalize query type to directory name
        dir_name = query_type.lower().replace(" ", "_")
        query_dir = self.base_dir / dir_name
        if not self.storage_backend:
            query_dir.mkdir(parents=True, exist_ok=True)
        return query_dir

    def save_report(
        self,
        report_content: str,
        query_type: str,
        topic: str,
        timestamp: Optional[datetime] = None,
    ) -> Path:
        """
        Save a report with automatic organization by query type.
        
        Supports both local filesystem and configurable storage backends.
        Automatically falls back to local storage if configured backend is unavailable.
        
        Args:
            report_content: Markdown content of the report
            query_type: Type of query (used for directory organization)
            topic: Topic/query that was analyzed (used in metadata)
            timestamp: Custom timestamp (defaults to now)
            
        Returns:
            Path where report was saved
        """
        if timestamp is None:
            timestamp = datetime.now()

        # Get query-type-specific directory
        query_dir = self.get_query_type_dir(query_type)

        # Create timestamped filename
        timestamp_str = timestamp.strftime("%Y_%m_%d_%H_%M_%S")
        report_filename = f"{timestamp_str}.md"
        report_path = query_dir / report_filename

        # Handle filename collision (unlikely but possible)
        counter = 1
        while report_path.exists():
            report_path = query_dir / f"{timestamp_str}_{counter}.md"
            counter += 1

        # Save report using appropriate backend
        if self.storage_backend:
            try:
                self.storage_backend.save_file(str(report_path), report_content)
                logger.info(f"Report saved using {Config.get_storage_mode()} backend: {report_path}")
            except Exception as e:
                logger.error(f"Error saving to {Config.get_storage_mode()} backend: {e}. Falling back to local storage.")
                # Fallback to local storage
                with report_path.open("w", encoding="utf-8") as f:
                    f.write(report_content)
        else:
            # Use local storage directly
            with report_path.open("w", encoding="utf-8") as f:
                f.write(report_content)

        # Update index
        self._update_report_index(query_type, report_path, topic, timestamp)

        return report_path

    def _update_report_index(
        self,
        query_type: str,
        report_path: Path,
        topic: str,
        timestamp: datetime,
    ) -> None:
        """
        Update the report index with metadata about the saved report.
        
        Args:
            query_type: Type of query
            report_path: Path to saved report
            topic: Original query topic
            timestamp: Report generation timestamp
        """
        index_file = self.base_dir / "index.json"

        # Load existing index
        if index_file.exists():
            try:
                with index_file.open("r", encoding="utf-8") as f:
                    index = json.load(f)
            except (json.JSONDecodeError, IOError):
                index = {"reports": []}
        else:
            index = {"reports": []}

        # Add report entry
        entry = {
            "query_type": query_type,
            "topic": topic,
            "timestamp": timestamp.isoformat(),
            "filename": report_path.name,
            "path": str(report_path.relative_to(self.base_dir)),
            "size_bytes": 0,  # Will be updated when file exists
        }

        # Update file size if file exists
        if report_path.exists():
            entry["size_bytes"] = report_path.stat().st_size

        index["reports"].append(entry)

        # Keep only last 100 reports in index
        if len(index["reports"]) > 100:
            index["reports"] = index["reports"][-100:]

        # Save updated index
        with index_file.open("w", encoding="utf-8") as f:
            json.dump(index, f, indent=2)

    def get_reports_summary(self, limit: int = 10) -> str:
        """
        Generate a summary of recent reports.
        
        Args:
            limit: Number of recent reports to include
        Update the report index with metadata about the saved report.
        
        Args:
            query_type: Type of query
            report_path: Path to saved report
            topic: Original query topic
            timestamp: Report generation timestamp
        """
        index_file = self.base_dir / "index.json"

        # Load existing index
        if index_file.exists():
            try:
                with index_file.open("r", encoding="utf-8") as f:
                    index = json.load(f)
            except (json.JSONDecodeError, IOError):
                index = {"reports": []}
        else:
            index = {"reports": []}

        # Add report entry
        entry = {
            "query_type": query_type,
            "topic": topic,
            "timestamp": timestamp.isoformat(),
            "filename": report_path.name,
            "path": str(report_path.relative_to(self.base_dir)),
            "size_bytes": 0,  # Will be updated when file exists
        }

        # Update file size if file exists
        if report_path.exists():
            entry["size_bytes"] = report_path.stat().st_size

        index["reports"].append(entry)

        # Keep only last 100 reports in index
        if len(index["reports"]) > 100:
            index["reports"] = index["reports"][-100:]

        # Save updated index
        with index_file.open("w", encoding="utf-8") as f:
            json.dump(index, f, indent=2)

    def get_reports_summary(self, limit: int = 10) -> str:
        """
        Generate a summary of recent reports.
        
        Args:
            limit: Number of recent reports to include
            
        Returns:
            Formatted summary string
        """
        index_file = self.base_dir / "index.json"

        if not index_file.exists():
            return "No reports generated yet."

        try:
            with index_file.open("r", encoding="utf-8") as f:
                index = json.load(f)
        except (json.JSONDecodeError, IOError):
            return "Unable to read reports index."

        reports = index.get("reports", [])
        if not reports:
            return "No reports generated yet."

        # Get latest reports
        recent = reports[-limit:]
        recent.reverse()

        lines = [
            "Recent Reports:",
            "─" * 60,
        ]

        for i, report in enumerate(recent, 1):
            timestamp = report.get("timestamp", "unknown")
            query_type = report.get("query_type", "unknown")
            topic = report.get("topic", "unknown")
            size = report.get("size_bytes", 0)

            # Format timestamp
            try:
                dt = datetime.fromisoformat(timestamp)
                time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
            except (ValueError, TypeError):
                time_str = timestamp

            size_kb = size / 1024 if size > 0 else 0
            lines.append(f"{i}. [{query_type}] {time_str}")
            lines.append(f"   Topic: {topic[:60]}{'...' if len(topic) > 60 else ''}")
            lines.append(f"   Size: {size_kb:.1f} KB")
            lines.append("")

        return "\n".join(lines)

    def get_directory_structure(self) -> str:
        """
        Generate a visual representation of the output directory structure.
        
        Returns:
            Formatted directory tree
        """
        if not self.base_dir.exists():
            return f"Output directory does not exist: {self.base_dir}"

        lines = [
            f"Output Directory: {self.base_dir}",
            "─" * 60,
        ]

        # Get all subdirectories (query types)
        query_dirs = sorted(
            [d for d in self.base_dir.iterdir() if d.is_dir()],
            key=lambda x: x.name,
        )

        for query_dir in query_dirs:
            # Count reports in this directory
            report_files = list(query_dir.glob("*.md"))
            count = len(report_files)

            lines.append(f"📁 {query_dir.name}/ ({count} reports)")

            # Show latest 3 reports in each directory
            if report_files:
                latest = sorted(report_files, key=lambda x: x.stat().st_mtime, reverse=True)[:3]
                for report in latest:
                    size_kb = report.stat().st_size / 1024
                    lines.append(f"   📄 {report.name} ({size_kb:.1f} KB)")

        # Show index file if it exists
        index_file = self.base_dir / "index.json"
        if index_file.exists():
            size_kb = index_file.stat().st_size / 1024
            lines.append(f"📄 index.json ({size_kb:.1f} KB)")

        return "\n".join(lines)

    def cleanup_old_reports(self, keep_per_type: int = 50) -> dict:
        """
        Remove old reports, keeping only the most recent N per query type.
        
        Args:
            keep_per_type: Number of recent reports to keep per query type
            
        Returns:
            Dictionary with cleanup statistics
        """
        stats = {
            "files_deleted": 0,
            "space_freed_bytes": 0,
            "query_types_cleaned": [],
        }

        query_dirs = [d for d in self.base_dir.iterdir() if d.is_dir()]

        for query_dir in query_dirs:
            report_files = sorted(
                query_dir.glob("*.md"),
                key=lambda x: x.stat().st_mtime,
                reverse=True,
            )

            # Delete old reports
            for report in report_files[keep_per_type:]:
                space = report.stat().st_size
                report.unlink()
                stats["files_deleted"] += 1
                stats["space_freed_bytes"] += space

            if len(report_files) > keep_per_type:
                stats["query_types_cleaned"].append(query_dir.name)

        # Regenerate index after cleanup
        if stats["files_deleted"] > 0:
            self._regenerate_index()

        return stats

    def _regenerate_index(self) -> None:
        """Regenerate the report index from filesystem."""
        index = {"reports": []}

        query_dirs = [d for d in self.base_dir.iterdir() if d.is_dir()]

        for query_dir in sorted(query_dirs):
            report_files = sorted(query_dir.glob("*.md"), key=lambda x: x.stat().st_mtime)

            for report_file in report_files:
                try:
                    # Try to parse timestamp from filename
                    filename = report_file.stem
                    timestamp_str = filename.split("_")[0:3]  # YYYY_MM_DD
                    if len(timestamp_str) == 3:
                        date_part = f"{timestamp_str[0]}-{timestamp_str[1]}-{timestamp_str[2]}"
                    else:
                        date_part = datetime.fromtimestamp(
                            report_file.stat().st_mtime
                        ).isoformat()
                except (ValueError, IndexError):
                    date_part = datetime.fromtimestamp(
                        report_file.stat().st_mtime
                    ).isoformat()

                entry = {
                    "query_type": query_dir.name,
                    "topic": "(Unknown topic)",
                    "timestamp": date_part,
                    "filename": report_file.name,
                    "path": str(report_file.relative_to(self.base_dir)),
                    "size_bytes": report_file.stat().st_size,
                }

                index["reports"].append(entry)

        # Save regenerated index
        index_file = self.base_dir / "index.json"
        with index_file.open("w", encoding="utf-8") as f:
            json.dump(index, f, indent=2)
