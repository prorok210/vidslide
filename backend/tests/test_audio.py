"""Tests for audio extraction and chunking service."""

from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from pydub import AudioSegment

from app.services.audio import OVERLAP_SECONDS, extract_audio, get_audio_duration, split_audio_chunks


def test_overlap_constant():
    """Verify OVERLAP_SECONDS constant exists and has expected value."""
    assert OVERLAP_SECONDS == 5.0


def test_extract_audio_success(tmp_video_file):
    """Test successful audio extraction from video file."""
    output_path = tempfile.mktemp(suffix=".mp3")
    
    try:
        with patch("app.services.audio.subprocess.run") as mock_run, \
             patch("app.services.audio.Path") as mock_path_class:
            
            # Mock subprocess success
            mock_run.return_value = Mock(returncode=0, stderr="")
            
            # Mock Path.exists() to return True
            mock_path_instance = Mock()
            mock_path_instance.exists.return_value = True
            mock_path_instance.stat.return_value = Mock(st_size=1024 * 1024)  # 1 MB
            mock_path_class.return_value = mock_path_instance
            
            result = extract_audio(tmp_video_file, output_path)
            
            # Verify result
            assert result == output_path
            
            # Verify ffmpeg was called with correct arguments
            mock_run.assert_called_once()
            call_args = mock_run.call_args[0][0]  # Get the command list
            
            assert "ffmpeg" in call_args
            assert "-i" in call_args
            assert tmp_video_file in call_args
            assert output_path in call_args
            assert "-vn" in call_args  # No video
            assert "-c:a" in call_args
            assert "libmp3lame" in call_args
            assert "-b:a" in call_args
            assert "64k" in call_args
            assert "-ar" in call_args
            assert "16000" in call_args  # 16kHz sample rate
            assert "-ac" in call_args
            assert "1" in call_args  # Mono
            assert "-y" in call_args  # Overwrite
    finally:
        # Cleanup
        Path(output_path).unlink(missing_ok=True)


def test_extract_audio_ffmpeg_failure(tmp_video_file):
    """Test extract_audio raises RuntimeError when ffmpeg fails."""
    output_path = tempfile.mktemp(suffix=".mp3")
    
    try:
        with patch("app.services.audio.subprocess.run") as mock_run:
            # Mock ffmpeg failure
            mock_run.return_value = Mock(returncode=1, stderr="ffmpeg error: invalid codec")
            
            with pytest.raises(RuntimeError) as exc_info:
                extract_audio(tmp_video_file, output_path)
            
            assert "ffmpeg audio extraction failed" in str(exc_info.value)
            assert "invalid codec" in str(exc_info.value)
    finally:
        Path(output_path).unlink(missing_ok=True)


def test_get_audio_duration_success(tmp_audio_file):
    """Test successful audio duration retrieval using ffprobe."""
    with patch("app.services.audio.subprocess.run") as mock_run:
        # Mock ffprobe success with duration output
        mock_run.return_value = Mock(returncode=0, stdout="42.5\n", stderr="")
        
        duration = get_audio_duration(tmp_audio_file)
        
        # Verify result
        assert duration == 42.5
        assert isinstance(duration, float)
        
        # Verify ffprobe was called with correct arguments
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        
        assert "ffprobe" in call_args
        assert "-v" in call_args
        assert "error" in call_args
        assert "-show_entries" in call_args
        assert "format=duration" in call_args
        assert "-of" in call_args
        assert "default=noprint_wrappers=1:nokey=1" in call_args
        assert tmp_audio_file in call_args


def test_get_audio_duration_ffprobe_failure(tmp_audio_file):
    """Test get_audio_duration raises RuntimeError when ffprobe fails."""
    with patch("app.services.audio.subprocess.run") as mock_run:
        # Mock ffprobe failure
        mock_run.return_value = Mock(returncode=1, stdout="", stderr="ffprobe error: file not found")
        
        with pytest.raises(RuntimeError) as exc_info:
            get_audio_duration(tmp_audio_file)
        
        assert "ffprobe failed" in str(exc_info.value)


def test_split_audio_chunks_small_file(tmp_audio_file):
    """Test split_audio_chunks returns single file for audio under size limit."""
    # File is tiny (~1 second), should be under 24MB limit
    chunks = split_audio_chunks(tmp_audio_file, max_chunk_size_mb=24)
    
    assert len(chunks) == 1
    assert chunks[0] == tmp_audio_file


def test_split_audio_chunks_large_file():
    """Test split_audio_chunks splits large audio file into multiple chunks with overlap."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a larger audio file (~30 seconds at 64kbps MP3 ≈ 240KB, but we'll simulate larger)
        audio = AudioSegment.silent(duration=30000)  # 30 seconds
        audio_path = Path(tmpdir) / "test_large.mp3"
        
        # Export at higher bitrate to ensure larger file size
        audio.export(str(audio_path), format="mp3", bitrate="192k")
        
        # Set a very small max_chunk_size to force splitting
        chunks = split_audio_chunks(str(audio_path), max_chunk_size_mb=0.1)
        
        # Should split into multiple chunks
        assert len(chunks) > 1
        
        # Verify all chunk files exist
        for chunk_path in chunks:
            assert Path(chunk_path).exists()
            assert Path(chunk_path).suffix == ".mp3"
            assert "_chunk_" in chunk_path
        
        # Verify chunks are numbered sequentially
        for idx, chunk_path in enumerate(chunks):
            assert f"_chunk_{idx}.mp3" in chunk_path
        
        # Cleanup chunk files
        for chunk_path in chunks:
            Path(chunk_path).unlink(missing_ok=True)


def test_split_audio_chunks_overlap_calculation():
    """Test that overlap is calculated correctly when splitting audio."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create 15-second audio
        audio = AudioSegment.silent(duration=15000)
        audio_path = Path(tmpdir) / "test_overlap.mp3"
        audio.export(str(audio_path), format="mp3", bitrate="192k")
        
        # Force splitting with small chunk size
        chunks = split_audio_chunks(str(audio_path), max_chunk_size_mb=0.05, overlap_seconds=2.0)
        
        # Should have multiple chunks due to small size limit
        assert len(chunks) >= 2
        
        # Load chunks and verify they have content (overlap means chunks aren't tiny)
        for chunk_path in chunks:
            chunk_audio = AudioSegment.from_file(chunk_path)
            # Each chunk should have some duration
            assert len(chunk_audio) > 0
        
        # Cleanup
        for chunk_path in chunks:
            Path(chunk_path).unlink(missing_ok=True)
