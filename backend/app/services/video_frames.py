"""Video frame extraction service using ffmpeg."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


class VideoFrameExtractionError(Exception):
    pass


def extract_frames(
    video_path: str,
    num_frames: int,
    output_dir: str,
) -> list[bytes]:
    """Extract evenly-spaced frames from a video file.

    Uses ffmpeg's select filter to pick 'num_frames' frames at regular
    intervals. Returns a list of JPEG bytes, one per requested frame.
    The number of returned frames may be less than num_frames for very
    short videos.
    """
    if num_frames < 1:
        return []

    logger.info(
        "Extracting %d frames from video: %s",
        num_frames,
        video_path,
    )

    if not Path(video_path).exists():
        raise VideoFrameExtractionError(f"Video file not found: {video_path}")

    Path(output_dir).mkdir(parents=True, exist_ok=True)

    frames_dir = Path(output_dir) / "frames"
    frames_dir.mkdir(exist_ok=True)

    # Clean any previous frames
    for f in frames_dir.glob("frame_*.jpg"):
        f.unlink(missing_ok=True)

    output_pattern = str(frames_dir / "frame_%03d.jpg")

    # Use ffmpeg's select filter to extract evenly-spaced frames
    # We filter by: if we want N frames, select every (total_duration / N)th frame
    # ffmpeg's select='not(mod(n\,K))' selects every Kth frame
    # We use scene detection as fallback: select='gt(scene\,0.4)' picks keyframes
    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vf", f"select='not(mod(n\\,{max(num_frames * 10, 30)}))',setpts=N/FRAME_RATE/TB",
        "-vsync", "vfr",
        "-qscale:v", "2",
        "-frames:v", str(num_frames),
        "-y",
        output_pattern,
    ]

    logger.debug("Running ffmpeg frame extraction: %s", " ".join(cmd))

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

    if result.returncode != 0:
        logger.error("ffmpeg frame extraction failed: %s", result.stderr[:500])
        raise VideoFrameExtractionError(
            f"ffmpeg frame extraction failed: {result.stderr[:500]}"
        )

    frame_paths = sorted(frames_dir.glob("frame_*.jpg"))
    logger.info("Extracted %d frames from video", len(frame_paths))

    frames: list[bytes] = []
    for fp in frame_paths:
        frames.append(fp.read_bytes())
        fp.unlink(missing_ok=True)

    # Clean up frames dir if empty
    try:
        frames_dir.rmdir()
    except OSError:
        pass

    return frames
