"""Video frame extraction service using ffmpeg scene detection."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


class VideoFrameExtractionError(Exception):
    pass


def _run_ffmpeg_frames(
    video_path: str,
    vf_filter: str,
    num_frames: int,
    output_pattern: str,
) -> list[bytes]:
    """Run ffmpeg with an arbitrary filter and collect output JPEGs."""
    Path(output_pattern).parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vf", vf_filter,
        "-vsync", "vfr",
        "-qscale:v", "3",
        "-frames:v", str(num_frames),
        "-y",
        output_pattern,
    ]

    logger.debug("ffmpeg frame extraction: %s", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

    if result.returncode != 0:
        logger.error("ffmpeg failed: %s", result.stderr[:500])
        raise VideoFrameExtractionError(result.stderr[:500])

    frame_paths = sorted(Path(output_pattern).parent.glob("frame_*.jpg"))
    logger.info("Extracted %d frames from video", len(frame_paths))

    frames: list[bytes] = []
    for fp in frame_paths:
        frames.append(fp.read_bytes())
        fp.unlink(missing_ok=True)

    try:
        Path(output_pattern).parent.rmdir()
    except OSError:
        pass

    return frames


def extract_frames(
    video_path: str,
    num_frames: int,
    output_dir: str,
) -> list[bytes]:
    """Extract semantically meaningful frames from video.

    Uses scene detection to find frames at natural scene boundaries
    (slide changes, topic transitions, visual demonstrations) rather
    than evenly-spaced snapshots. Falls back to mpdecimate dedup if
    scene detection yields too few frames.
    """
    if num_frames < 1:
        return []

    if not Path(video_path).exists():
        raise VideoFrameExtractionError(f"Video file not found: {video_path}")

    Path(output_dir).mkdir(parents=True, exist_ok=True)

    frames_dir = Path(output_dir) / "frames"
    frames_dir.mkdir(exist_ok=True)
    for f in frames_dir.glob("frame_*.jpg"):
        f.unlink(missing_ok=True)

    output_pattern = str(frames_dir / "frame_%03d.jpg")

    min_acceptable = max(1, num_frames // 2)

    # ---- Attempt 1: scene-detection ----
    # select='gt(scene\,0.3)' picks frames where >30% of the image changed vs
    # the previous one. This catches slide transitions, topic switches, etc.
    # blackframe filter skips near-black transition frames.
    scene_filter = (
        "blackframe=amount=98:threshold=32,"
        f"select='gt(scene\\,0.25)',"
        "scale=1280:-2,"
        "setpts=N/FRAME_RATE/TB"
    )

    try:
        frames = _run_ffmpeg_frames(
            video_path, scene_filter, num_frames, output_pattern,
        )
        if len(frames) >= min_acceptable:
            return frames[:num_frames]
        logger.info("Scene detection gave only %d frames, trying mpdecimate", len(frames))
        # Clean up partial results
        for f in frames_dir.glob("frame_*.jpg"):
            f.unlink(missing_ok=True)
    except VideoFrameExtractionError:
        logger.warning("Scene detection failed, trying mpdecimate", exc_info=True)
        for f in frames_dir.glob("frame_*.jpg"):
            f.unlink(missing_ok=True)

    # ---- Attempt 2: fps + mpdecimate dedup ----
    # Extract 2x the needed frames at low fps, then mpdecimate removes
    # near-duplicates (same streamer face, static scenes), keeping only
    # frames that differ visually from their predecessor.
    dedup_filter = (
        "fps=fps=2/15,"
        "mpdecimate=hi=256,"
        "scale=1280:-2,"
        "setpts=N/FRAME_RATE/TB"
    )

    try:
        frames = _run_ffmpeg_frames(
            video_path, dedup_filter, num_frames * 3, output_pattern,
        )
        if len(frames) >= min_acceptable:
            return frames[:num_frames]
        logger.info("mpdecimate gave only %d frames", len(frames))
        for f in frames_dir.glob("frame_*.jpg"):
            f.unlink(missing_ok=True)
    except VideoFrameExtractionError:
        logger.warning("mpdecimate failed, using simple fps", exc_info=True)
        for f in frames_dir.glob("frame_*.jpg"):
            f.unlink(missing_ok=True)

    # ---- Attempt 3: simple fps-based fallback ----
    simple_filter = "fps=fps=1/30,scale=1280:-2,setpts=N/FRAME_RATE/TB"
    try:
        frames = _run_ffmpeg_frames(
            video_path, simple_filter, num_frames, output_pattern,
        )
        return frames[:num_frames]
    except VideoFrameExtractionError:
        logger.warning("All frame extraction methods failed", exc_info=True)
        return []


def extract_frames_at_timestamps(
    video_path: str,
    timestamps: list[float],
    output_dir: str,
) -> list[bytes]:
    """Extract single frames at exact timestamps from a video.

    Each timestamp (in seconds) produces one JPEG frame. Used to align
    video frames with transcript segments — the slide covers topic X,
    and the frame comes from the moment topic X is spoken.

    Returns list of JPEG bytes in the same order as timestamps.
    Missing frames (beyond video duration or extraction failures) are
    returned as empty bytes.
    """
    if not timestamps:
        return []

    if not Path(video_path).exists():
        raise VideoFrameExtractionError(f"Video file not found: {video_path}")

    Path(output_dir).mkdir(parents=True, exist_ok=True)

    frames: list[bytes] = []
    for i, ts in enumerate(timestamps):
        out_path = str(Path(output_dir) / f"tsframe_{i:03d}.jpg")

        cmd = [
            "ffmpeg",
            "-ss", str(ts),
            "-i", video_path,
            "-vframes", "1",
            "-qscale:v", "3",
            "-y",
            out_path,
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode == 0 and Path(out_path).exists():
            frames.append(Path(out_path).read_bytes())
            Path(out_path).unlink(missing_ok=True)
        else:
            logger.warning("Frame extraction at %.1fs failed, using empty", ts)
            frames.append(b"")

    logger.info("Extracted %d/%d timestamped frames", sum(1 for f in frames if f), len(timestamps))
    return frames
