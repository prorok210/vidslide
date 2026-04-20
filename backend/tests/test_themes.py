from __future__ import annotations

import pytest

from app.services.themes import (
    ACADEMIC_THEME,
    CORPORATE_THEME,
    CREATIVE_THEME,
    DARK_THEME,
    MINIMAL_THEME,
    get_theme,
    list_themes,
)


def test_get_theme_corporate():
    """Verify CORPORATE theme has expected colors and fonts."""
    theme = get_theme("corporate")
    assert theme.primary_color == (0, 51, 102)
    assert theme.title_font == "Calibri"
    assert theme.name == "corporate"


def test_get_theme_creative():
    """Verify CREATIVE theme has expected colors and fonts."""
    theme = get_theme("creative")
    assert theme.primary_color == (255, 107, 53)
    assert theme.title_font == "Arial"
    assert theme.name == "creative"


def test_get_theme_minimal():
    """Verify MINIMAL theme has expected colors and fonts."""
    theme = get_theme("minimal")
    assert theme.primary_color == (26, 26, 26)
    assert theme.title_font == "Georgia"
    assert theme.name == "minimal"


def test_get_theme_dark():
    """Verify DARK theme has expected colors."""
    theme = get_theme("dark")
    assert theme.primary_color == (30, 30, 46)
    assert theme.accent_color == (187, 134, 252)
    assert theme.name == "dark"


def test_get_theme_academic():
    """Verify ACADEMIC theme has expected colors."""
    theme = get_theme("academic")
    assert theme.primary_color == (27, 42, 74)
    assert theme.secondary_color == (139, 26, 26)
    assert theme.name == "academic"


def test_get_theme_case_insensitive():
    """Verify get_theme is case-insensitive."""
    theme_lower = get_theme("dark")
    theme_upper = get_theme("DARK")
    theme_mixed = get_theme("DaRk")
    assert theme_lower == theme_upper == theme_mixed


def test_get_theme_fallback():
    """Verify get_theme falls back to CORPORATE for unknown themes."""
    theme = get_theme("nonexistent")
    assert theme == CORPORATE_THEME
    assert theme.primary_color == (0, 51, 102)


def test_list_themes_returns_five():
    """Verify list_themes returns exactly 5 themes."""
    themes = list_themes()
    assert len(themes) == 5


def test_list_themes_values():
    """Verify list_themes returns expected theme names."""
    themes = list_themes()
    expected = ["corporate", "creative", "minimal", "dark", "academic"]
    assert sorted(themes) == sorted(expected)


def test_themes_have_distinct_colors():
    """Verify all 5 themes have unique primary colors."""
    themes = [CORPORATE_THEME, CREATIVE_THEME, MINIMAL_THEME, DARK_THEME, ACADEMIC_THEME]
    primary_colors = [theme.primary_color for theme in themes]
    assert len(primary_colors) == len(set(primary_colors))
