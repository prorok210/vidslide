"""Shared pytest fixtures for VidSlide tests."""

from __future__ import annotations

import os

# Set required env vars BEFORE any app imports trigger Settings() instantiation
os.environ.setdefault("VIDSLIDE_OPENAI_API_KEY", "sk-test-key-for-testing")
os.environ.setdefault("VIDSLIDE_REDIS_URL", "redis://localhost:6379/0")

import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fakeredis import aioredis
from pydub import AudioSegment

from app.models import Slide, SlideContent


@pytest.fixture
def fake_redis():
    """Fake async Redis instance for testing without a real Redis server."""
    return aioredis.FakeRedis()


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client for testing transcription and summarization."""
    client = MagicMock()
    
    # Mock transcription response
    transcription = MagicMock()
    transcription.text = "This is a sample transcription from the audio file."
    transcription.segments = [
        {"start": 0.0, "end": 2.5, "text": "This is a sample"},
        {"start": 2.5, "end": 5.0, "text": "transcription from the audio file."},
    ]
    client.audio.transcriptions.create.return_value = transcription
    
    # Mock completion response
    completion = MagicMock()
    completion.choices = [
        MagicMock(message=MagicMock(content="This is a comprehensive summary of the content."))
    ]
    client.chat.completions.create.return_value = completion
    
    return client


@pytest.fixture
def sample_transcript():
    """Realistic sample transcript text (~500 words)."""
    return """
    Welcome to this comprehensive tutorial on machine learning fundamentals.
    In this video, we will explore the key concepts that form the foundation
    of modern artificial intelligence and data science applications.
    
    First, let's discuss what machine learning actually is. Machine learning
    is a subset of artificial intelligence that focuses on creating systems
    that can learn from data and improve their performance over time without
    being explicitly programmed for every task. This is fundamentally different
    from traditional programming where we write explicit rules and logic.
    
    There are three main types of machine learning: supervised learning,
    unsupervised learning, and reinforcement learning. Supervised learning
    involves training a model on labeled data, where each example has an
    associated correct answer. The model learns to map inputs to outputs
    based on these examples. Common applications include image classification,
    spam detection, and price prediction.
    
    Unsupervised learning, on the other hand, works with unlabeled data.
    The algorithm tries to find patterns and structures in the data without
    any predefined categories or labels. Clustering and dimensionality reduction
    are typical examples of unsupervised learning techniques. These methods
    are particularly useful for exploratory data analysis and feature extraction.
    
    Reinforcement learning is quite different from the previous two approaches.
    Here, an agent learns to make decisions by interacting with an environment.
    The agent receives rewards or penalties based on its actions and learns
    to maximize cumulative rewards over time. This approach has been incredibly
    successful in game playing, robotics, and autonomous systems.
    
    Now, let's talk about the typical machine learning workflow. It usually
    starts with data collection and preparation, which is often the most
    time-consuming part of any machine learning project. You need to gather
    relevant data, clean it, handle missing values, and transform it into
    a format suitable for your chosen algorithms.
    
    The next step is feature engineering, where you create meaningful features
    from raw data that will help your model learn better. This requires domain
    knowledge and creativity. Good features can make a huge difference in
    model performance, sometimes more than the choice of algorithm itself.
    
    After preparing your data and features, you split your dataset into training,
    validation, and test sets. The training set is used to train your model,
    the validation set helps you tune hyperparameters and prevent overfitting,
    and the test set provides an unbiased evaluation of your final model.
    
    Model selection and training come next. You choose appropriate algorithms
    based on your problem type, data characteristics, and computational resources.
    You train multiple models, compare their performance, and select the best one.
    Cross-validation is commonly used to ensure your model generalizes well.
    
    Finally, you evaluate your model on the test set and deploy it to production
    if the performance meets your requirements. But the work doesn't end there.
    You need to monitor your model's performance over time and retrain it
    periodically as new data becomes available or as the underlying patterns change.
    
    Thank you for watching this introduction to machine learning fundamentals.
    We've covered the basic types of machine learning, the typical workflow,
    and some best practices to keep in mind as you start your journey in this
    exciting field.
    """ * 1  # ~500 words


@pytest.fixture
def sample_slide_content():
    """Sample SlideContent with 5 slides, each with 3-4 bullet points."""
    slides = [
        Slide(
            title="Introduction to Machine Learning",
            bullet_points=[
                "Overview of AI and ML fundamentals",
                "Difference from traditional programming",
                "Key applications in modern technology",
            ]
        ),
        Slide(
            title="Types of Machine Learning",
            bullet_points=[
                "Supervised Learning: labeled data and predictions",
                "Unsupervised Learning: pattern discovery",
                "Reinforcement Learning: agent-environment interaction",
                "Use cases for each approach",
            ]
        ),
        Slide(
            title="Machine Learning Workflow",
            bullet_points=[
                "Data collection and preparation",
                "Feature engineering and selection",
                "Dataset splitting: train, validation, test",
            ]
        ),
        Slide(
            title="Model Development",
            bullet_points=[
                "Algorithm selection based on problem type",
                "Training and hyperparameter tuning",
                "Cross-validation for generalization",
                "Performance evaluation metrics",
            ]
        ),
        Slide(
            title="Deployment and Monitoring",
            bullet_points=[
                "Production deployment strategies",
                "Continuous performance monitoring",
                "Model retraining and updates",
            ]
        ),
    ]
    return SlideContent(title="Machine Learning Fundamentals", slides=slides)


@pytest.fixture
def tmp_audio_file():
    """Creates a tiny valid MP3 file using pydub for testing."""
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        # Create 1 second of silence
        audio = AudioSegment.silent(duration=1000)
        audio.export(tmp.name, format="mp3", bitrate="64k")
        yield tmp.name
        # Cleanup after test
        Path(tmp.name).unlink(missing_ok=True)


@pytest.fixture
def tmp_video_file():
    """Creates a minimal dummy video file for testing (ffmpeg will be mocked)."""
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        # Write minimal bytes (ffmpeg will be mocked anyway)
        tmp.write(b"fake video data for testing")
        tmp.flush()
        yield tmp.name
        # Cleanup after test
        Path(tmp.name).unlink(missing_ok=True)
