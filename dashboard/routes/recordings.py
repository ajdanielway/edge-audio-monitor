"""REST API endpoints for audio event recordings."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter()

_recordings_path: Path | None = None


def set_recordings_path(path: Path) -> None:
    """Set the recordings directory path."""
    global _recordings_path
    _recordings_path = path


@router.get("/recordings")
async def list_recordings(limit: int = 50):
    """List saved audio recordings, newest first."""
    if _recordings_path is None or not _recordings_path.exists():
        return {"recordings": []}

    files = sorted(_recordings_path.glob("*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)
    recordings = []
    for f in files[:limit]:
        # Parse filename: {timestamp}_{event_type}_{confidence}.wav
        parts = f.stem.rsplit("_", 1)
        if len(parts) == 2:
            name_part, confidence_str = parts
            # Split name_part into timestamp and event_type
            # Format: 20260317_143022_glass_break
            segments = name_part.split("_", 2)
            if len(segments) >= 3:
                event_type = segments[2]
            else:
                event_type = "unknown"
            try:
                confidence = float(confidence_str)
            except ValueError:
                confidence = 0.0
        else:
            event_type = "unknown"
            confidence = 0.0

        recordings.append({
            "filename": f.name,
            "event_type": event_type,
            "confidence": confidence,
            "size_bytes": f.stat().st_size,
            "timestamp": f.stat().st_mtime,
        })

    return {"recordings": recordings}


@router.get("/recordings/{filename}")
async def get_recording(filename: str):
    """Serve a specific recording WAV file."""
    if _recordings_path is None:
        raise HTTPException(status_code=404, detail="Recordings not configured")

    # Prevent path traversal
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    filepath = _recordings_path / filename
    if not filepath.exists() or not filepath.suffix == ".wav":
        raise HTTPException(status_code=404, detail="Recording not found")

    return FileResponse(filepath, media_type="audio/wav", filename=filename)
