"""Version tracking for strategies and responses."""

import json
import shutil
from datetime import datetime
from pathlib import Path


class VersionManager:
    def __init__(self, versions_dir: Path | str = "workspace/versions"):
        self.versions_dir = Path(versions_dir)
        self.versions_dir.mkdir(parents=True, exist_ok=True)

    def save_version(self, type_name: str, source_path: Path, version: int):
        """Copy a file to versions/ with a version number and timestamp."""
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_name = f"{type_name}_v{version}_{ts}{source_path.suffix}"
        dest = self.versions_dir / dest_name
        shutil.copy2(source_path, dest)
        return dest

    def list_versions(self, type_name: str) -> list[dict]:
        """List all versions of a given type."""
        versions = []
        for f in sorted(self.versions_dir.glob(f"{type_name}_v*")):
            parts = f.stem.split("_")
            # type_v1_20240101_120000
            v_str = parts[1] if len(parts) > 1 else "v0"
            version_num = int(v_str.replace("v", ""))
            versions.append({
                "version": version_num,
                "file": str(f),
                "timestamp": f.stat().st_mtime,
            })
        return versions

    def get_version(self, type_name: str, version: int) -> Path | None:
        """Get the file path for a specific version."""
        for f in self.versions_dir.glob(f"{type_name}_v{version}_*"):
            return f
        return None
