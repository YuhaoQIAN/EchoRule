"""
EchoRule - Theme Configuration Module
Supports Dark and Light mode switching.
"""


# Color palettes
DARK_COLORS = {
    "bg_page": "#0F172A",
    "bg_card": "rgba(30, 41, 59, 0.6)",
    "bg_card_inner": "rgba(30, 41, 59, 0.5)",
    "bg_card_light": "rgba(30, 41, 59, 0.4)",
    "bg_card_lighter": "rgba(30, 41, 59, 0.3)",
    "bg_input": "#1E293B",
    "text_primary": "#F8FAFC",
    "text_secondary": "#E5E7EB",
    "text_muted": "#94A3B8",
    "text_dim": "#64748B",
    "border": "rgba(148, 163, 184, 0.2)",
    "border_light": "rgba(148, 163, 184, 0.15)",
    "accent_primary": "#4F46E5",
    "accent_secondary": "#06B6D4",
    "accent_success": "#10B981",
    "rule_card_bg": "rgba(79, 70, 229, 0.08)",
    "rule_card_border": "rgba(79, 70, 229, 0.25)",
    "header_bg": "rgba(30, 41, 59, 0.4)",
    "badge_bg": "rgba(148, 163, 184, 0.12)",
    "badge_border": "rgba(148, 163, 184, 0.2)",
    "ai_avatar_gradient": "linear-gradient(135deg, #4F46E5, #06B6D4)",
    "user_avatar_gradient": "linear-gradient(135deg, #10B981, #059669)",
    "empty_state_bg": "rgba(30, 41, 59, 0.5)",
}

LIGHT_COLORS = {
    "bg_page": "#F0F2F5",
    "bg_card": "#FFFFFF",
    "bg_card_inner": "#F8F9FC",
    "bg_card_light": "#F5F6FA",
    "bg_card_lighter": "#F0F1F5",
    "bg_input": "#FFFFFF",
    "text_primary": "#111317",
    "text_secondary": "#1E2128",
    "text_muted": "#4A5060",
    "text_dim": "#8A919E",
    "border": "rgba(0, 0, 0, 0.08)",
    "border_light": "rgba(0, 0, 0, 0.05)",
    "accent_primary": "#4F46E5",
    "accent_secondary": "#06B6D4",
    "accent_success": "#10B981",
    "rule_card_bg": "rgba(79, 70, 229, 0.05)",
    "rule_card_border": "rgba(79, 70, 229, 0.18)",
    "header_bg": "#FFFFFF",
    "badge_bg": "rgba(0, 0, 0, 0.04)",
    "badge_border": "rgba(0, 0, 0, 0.10)",
    "ai_avatar_gradient": "linear-gradient(135deg, #4F46E5, #06B6D4)",
    "user_avatar_gradient": "linear-gradient(135deg, #10B981, #059669)",
    "empty_state_bg": "#F5F6FA",
    "card_shadow": "0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)",
    "card_shadow_hover": "0 4px 12px rgba(0,0,0,0.08), 0 2px 4px rgba(0,0,0,0.04)",
}


def get_colors(theme: str) -> dict:
    """Get color palette for the given theme."""
    return DARK_COLORS if theme == "dark" else LIGHT_COLORS


def _get_theme_specific_css(theme: str, c: dict) -> str:
    """Generate theme-specific CSS rules."""
    if theme == "light":
        return f"""
        /* Light theme - card shadows for depth */
        .output-card {{
            box-shadow: {c.get('card_shadow', '0 1px 3px rgba(0,0,0,0.06)')};
        }}
        .rule-card {{
            box-shadow: {c.get('card_shadow', '0 1px 3px rgba(0,0,0,0.06)')};
        }}
        .empty-state {{
            box-shadow: {c.get('card_shadow', '0 1px 3px rgba(0,0,0,0.06)')};
        }}
        /* Light theme - header shadow */
        .compact-header {{
            box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        }}
        /* Light theme - input styling */
        .stTextArea textarea, .stTextInput input {{
            background: #FFFFFF !important;
            border: 1px solid rgba(0,0,0,0.10) !important;
            box-shadow: inset 0 1px 2px rgba(0,0,0,0.03) !important;
        }}
        .stTextArea textarea:focus, .stTextInput input:focus {{
            border-color: {c['accent_primary']} !important;
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.08), inset 0 1px 2px rgba(0,0,0,0.03) !important;
        }}
        /* Light theme - button secondary */
        .stButton button[kind="secondary"] {{
            background: #FFFFFF !important;
            border: 1px solid rgba(0,0,0,0.10) !important;
            color: {c['text_secondary']} !important;
        }}
        .stButton button[kind="secondary"]:hover {{
            background: #F8F9FC !important;
            border-color: rgba(0,0,0,0.15) !important;
        }}
        /* Light theme - tab active indicator */
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: {c['accent_primary']} !important;
        }}
        /* Light theme - divider */
        hr {{
            border-color: rgba(0,0,0,0.06) !important;
        }}
        """
    else:
        return f"""
        /* Dark theme - subtle glow instead of shadow */
        .output-card {{
            box-shadow: 0 0 0 1px rgba(148, 163, 184, 0.08);
        }}
        .rule-card {{
            box-shadow: 0 0 0 1px rgba(79, 70, 229, 0.10);
        }}
        /* Dark theme - input styling */
        .stTextArea textarea, .stTextInput input {{
            background: {c['bg_input']} !important;
            border: 1px solid rgba(148, 163, 184, 0.15) !important;
        }}
        .stTextArea textarea:focus, .stTextInput input:focus {{
            border-color: {c['accent_primary']} !important;
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.15) !important;
        }}
        """


def generate_css(theme: str) -> str:
    """Generate complete CSS for the given theme."""
    c = get_colors(theme)
    theme_css = _get_theme_specific_css(theme, c)
    return f"""
    <style>
    /* Main container */
    .main .block-container {{
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        max-width: 1400px;
    }}
    
    /* Hide sidebar and footer */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    
    /* Compact header */
    .compact-header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 16px 24px;
        margin-bottom: 24px;
        background: {c['header_bg']};
        border: 1px solid {c['border_light']};
        border-radius: 16px;
    }}
    
    .header-title {{
        font-size: 1.6rem;
        font-weight: 700;
        margin: 0;
        color: {c['text_primary']};
    }}
    
    .header-subtitle {{
        font-size: 0.9rem;
        margin: 4px 0 0 0;
        color: {c['text_muted']};
    }}
    
    .header-badge {{
        background: {c['badge_bg']};
        border: 1px solid {c['badge_border']};
        border-radius: 999px;
        padding: 6px 14px;
        font-size: 0.75rem;
        color: {c['text_muted']};
    }}
    
    /* Workspace title */
    .workspace-title {{
        font-size: 1.05rem;
        font-weight: 600;
        margin: 0 0 16px 0;
        color: {c['text_secondary']};
        letter-spacing: -0.01em;
    }}
    
    /* Output section title */
    .output-title {{
        font-size: 1.05rem;
        font-weight: 600;
        margin: 0 0 16px 0;
        color: {c['text_secondary']};
        letter-spacing: -0.01em;
    }}
    
    /* Empty state */
    .empty-state {{
        background: {c['empty_state_bg']};
        border: 1px solid {c['border_light']};
        border-radius: 16px;
        padding: 40px 32px;
        text-align: center;
    }}
    
    .empty-state-text {{
        font-size: 1.05rem;
        color: {c['text_muted']};
        line-height: 1.7;
        margin: 0;
    }}
    
    .empty-state-subtext {{
        font-size: 0.9rem;
        color: {c['text_dim']};
        margin: 12px 0 0 0;
    }}
    
    /* Output cards */
    .output-card {{
        background: {c['bg_card']};
        border: 1px solid {c['border']};
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 16px;
    }}
    
    .output-card-title {{
        font-size: 1.05rem;
        font-weight: 600;
        margin: 0 0 12px 0;
        color: {c['text_primary']};
        letter-spacing: -0.01em;
    }}
    
    .output-card-content {{
        font-size: 0.92rem;
        color: {c['text_secondary']};
        line-height: 1.6;
    }}
    
    /* Rule card */
    .rule-card {{
        background: {c['rule_card_bg']};
        border: 1px solid {c['rule_card_border']};
        border-radius: 12px;
        padding: 16px 18px;
        margin-bottom: 12px;
    }}
    
    .rule-card-name {{
        font-size: 0.95rem;
        font-weight: 600;
        margin: 0 0 8px 0;
        color: {c['text_secondary']};
    }}
    
    .rule-card-detail {{
        font-size: 0.85rem;
        color: {c['text_muted']};
        margin: 4px 0;
        line-height: 1.5;
    }}
    
    .muted {{
        color: {c['text_dim']};
        font-size: 0.85rem;
    }}
    
    /* Button styling */
    .stButton button[kind="primary"] {{
        border-radius: 12px !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        padding: 12px 24px !important;
    }}
    
    /* Text area styling */
    .stTextArea textarea {{
        border-radius: 12px !important;
    }}
    
    /* Tabs */
    button[data-baseweb="tab"] {{
        font-size: 0.95rem !important;
        font-weight: 500 !important;
    }}
    
    /* Expander */
    .streamlit-expanderHeader {{
        font-weight: 600 !important;
        border-radius: 12px !important;
    }}
    
    /* Theme toggle button */
    .theme-toggle-btn {{
        cursor: pointer;
        padding: 6px 12px;
        border-radius: 8px;
        border: 1px solid {c['border']};
        background: {c['bg_card_lighter']};
        color: {c['text_muted']};
        font-size: 0.8rem;
        transition: all 0.2s;
    }}
    
    .theme-toggle-btn:hover {{
        background: {c['bg_card_inner']};
        color: {c['text_secondary']};
    }}
    
    {theme_css}
    </style>
    """


def get_message_card_style(theme: str) -> str:
    """Get inline style for AI/Human message cards."""
    c = get_colors(theme)
    return f"background: {c['bg_card_inner']}; border: 1px solid {c['border']}; border-radius: 16px; padding: 18px;"


def get_empty_state_inline_style(theme: str) -> str:
    """Get inline style for empty state divs."""
    c = get_colors(theme)
    return f"background: {c['bg_card_light']}; border: 1px solid {c['border_light']}; border-radius: 12px; padding: 20px; text-align: center;"
