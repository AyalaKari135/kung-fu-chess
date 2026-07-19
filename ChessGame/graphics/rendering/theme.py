from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    # Background — dark charcoal, not pure black
    bg_color:             tuple = (40, 40, 45, 255)

    # Board labels
    label_color:          tuple = (190, 190, 190, 255)
    label_font:           float = 0.50
    label_thick:          int   = 1

    # Player name
    player_name_color:    tuple = (255, 255, 255, 255)
    player_name_font:     float = 0.70
    player_name_thick:    int   = 2

    # Selection — gold
    selection_color:      tuple = (0, 185, 255, 100)
    selection_border:     tuple = (0, 210, 255, 220)
    selection_border_px:  int   = 3

    # Side panels
    panel_bg_dim:         float = 0.55
    panel_header_color:   tuple = (212, 175, 55, 255)   # gold
    panel_header_font:    float = 0.62
    panel_text_color:     tuple = (170, 170, 170, 255)
    panel_score_color:    tuple = (212, 175, 55, 255)   # gold — same as header
    panel_font:           float = 0.43
    panel_thick:          int   = 1
    panel_log_lines:      int   = 14
    score_big_font:       float = 0.85
    divider_color:        tuple = (90, 90, 90, 255)

    # Rest overlay
    rest_color:           tuple = (50, 100, 220, 110)

    # Game-over
    game_over_color:      tuple = (212, 175, 55, 255)
    game_over_font:       float = 1.8
    game_over_thick:      int   = 4


DEFAULT_THEME = Theme()
