"""Application appearance presets; document paper and formatting stay independent."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Theme:
    name: str
    dark: bool
    bg: str
    panel: str
    raised: str
    border: str
    text: str
    muted: str
    accent: str
    selected: str
    primary: str
    primary_end: str
    desk: str
    ruler: str
    margin: str

THEMES = (
    Theme("Midnight Sapphire", True, "#101827", "#192537", "#22334a", "#34465c",
          "#ecf3fa", "#9fb0c8", "#79baff", "#274b77", "#275cb9", "#266a9b",
          "#202b3d", "#182437", "#30445d"),
    Theme("Emerald Aurora", True, "#071d20", "#102d30", "#1a3a3b", "#315653",
          "#e6faf3", "#a0c8bd", "#74e6b7", "#24554b", "#147552", "#116778",
          "#173537", "#10282a", "#2b5150"),
    Theme("Royal Amethyst", True, "#1b142e", "#28213e", "#382d50", "#534469",
          "#f6efff", "#c5b3db", "#d6a7ff", "#523976", "#7751b8", "#5e4199",
          "#302841", "#262038", "#48395d"),
    Theme("Solar Bronze", True, "#231b19", "#302420", "#44332a", "#654a39",
          "#fff2e2", "#ceb8a2", "#ffc685", "#664529", "#9b5425", "#815033",
          "#3c2e28", "#2d231f", "#5c4435"),
    Theme("Graphite Noir", True, "#141619", "#202328", "#2c3037", "#444b54",
          "#eef1f4", "#b7c0c9", "#b7d9ef", "#344c5d", "#41687e", "#315d73",
          "#292d33", "#20242a", "#424b56"),
    Theme("Crimson Velvet", True, "#26131e", "#351f2a", "#482c38", "#6c4854",
          "#fff1f4", "#d6b1be", "#ff9eab", "#663546", "#a23951", "#873a64",
          "#402830", "#321e28", "#633e4c"),
    Theme("Polar Pearl", False, "#eef2f8", "#ffffff", "#e5ecf6", "#c8d3e2",
          "#24334a", "#52627a", "#235eac", "#dbeaff", "#2b61b4", "#236b9e",
          "#dbe2ed", "#e8edf5", "#c4d2e5"),
    Theme("Sage & Ivory", False, "#f2efe7", "#fffdf5", "#e9ede1", "#c5cebd",
          "#23362e", "#50695d", "#24674e", "#d6ead8", "#30684c", "#2e665b",
          "#d8dfd0", "#e9ede1", "#bfd2bc"),
)
THEME_BY_NAME = {theme.name:theme for theme in THEMES}
LEGACY_NAMES = {"Dark":"Midnight Sapphire", "Light":"Polar Pearl"}

def get_theme(name):
    return THEME_BY_NAME.get(LEGACY_NAMES.get(name,name),THEMES[0])
