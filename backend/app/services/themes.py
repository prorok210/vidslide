from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ThemeConfig:
    name: str
    primary_color: tuple[int, int, int]
    secondary_color: tuple[int, int, int]
    accent_color: tuple[int, int, int]
    text_color: tuple[int, int, int]
    text_light_color: tuple[int, int, int]
    background_color: tuple[int, int, int]
    title_font: str
    body_font: str
    title_size_pt: int
    body_size_pt: int
    bullet_size_pt: int


CORPORATE_THEME = ThemeConfig(
    name="corporate",
    primary_color=(0, 51, 102),
    secondary_color=(51, 102, 153),
    accent_color=(0, 120, 215),
    text_color=(51, 51, 51),
    text_light_color=(128, 128, 128),
    background_color=(245, 245, 245),
    title_font="Calibri",
    body_font="Calibri",
    title_size_pt=32,
    body_size_pt=18,
    bullet_size_pt=16,
)

CREATIVE_THEME = ThemeConfig(
    name="creative",
    primary_color=(255, 107, 53),
    secondary_color=(0, 191, 166),
    accent_color=(255, 193, 7),
    text_color=(51, 51, 51),
    text_light_color=(128, 128, 128),
    background_color=(255, 248, 240),
    title_font="Arial",
    body_font="Arial",
    title_size_pt=36,
    body_size_pt=18,
    bullet_size_pt=16,
)

MINIMAL_THEME = ThemeConfig(
    name="minimal",
    primary_color=(26, 26, 26),
    secondary_color=(100, 100, 100),
    accent_color=(0, 122, 204),
    text_color=(51, 51, 51),
    text_light_color=(150, 150, 150),
    background_color=(255, 255, 255),
    title_font="Georgia",
    body_font="Calibri",
    title_size_pt=30,
    body_size_pt=16,
    bullet_size_pt=14,
)

DARK_THEME = ThemeConfig(
    name="dark",
    primary_color=(30, 30, 46),
    secondary_color=(69, 71, 90),
    accent_color=(187, 134, 252),
    text_color=(224, 224, 224),
    text_light_color=(160, 160, 160),
    background_color=(18, 18, 18),
    title_font="Calibri",
    body_font="Calibri",
    title_size_pt=32,
    body_size_pt=18,
    bullet_size_pt=16,
)

ACADEMIC_THEME = ThemeConfig(
    name="academic",
    primary_color=(27, 42, 74),
    secondary_color=(139, 26, 26),
    accent_color=(184, 134, 11),
    text_color=(51, 51, 51),
    text_light_color=(100, 100, 100),
    background_color=(255, 255, 240),
    title_font="Georgia",
    body_font="Georgia",
    title_size_pt=28,
    body_size_pt=16,
    bullet_size_pt=14,
)

_THEMES: dict[str, ThemeConfig] = {
    "corporate": CORPORATE_THEME,
    "creative": CREATIVE_THEME,
    "minimal": MINIMAL_THEME,
    "dark": DARK_THEME,
    "academic": ACADEMIC_THEME,
}


def get_theme(name: str) -> ThemeConfig:
    """Return theme by name (case-insensitive). Falls back to CORPORATE."""
    return _THEMES.get(name.lower(), CORPORATE_THEME)


def list_themes() -> list[str]:
    """Return all theme names."""
    return list(_THEMES.keys())
