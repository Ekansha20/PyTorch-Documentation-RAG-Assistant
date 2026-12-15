import streamlit as st


PALETTES = {
    "light": {
        "page": "#F5F2F8",
        "surface": "#FFFFFF",
        "surface_alt": "#EEE9F5",
        "sidebar": "#302E3D",
        "sidebar_text": "#F7F4FC",
        "text": "#302D3D",
        "muted": "#817B91",
        "primary": "#A995CE",
        "primary_hover": "#9881C0",
        "accent": "#D99591",
        "teal": "#75B9B1",
        "border": "#E2DCEA",
        "code": "#292633",
        "shadow": "rgba(54,43,75,.08)",
    },
    "dark": {
        "page": "#24232D",
        "surface": "#302F3B",
        "surface_alt": "#3A3847",
        "sidebar": "#1D1C25",
        "sidebar_text": "#F7F4FC",
        "text": "#F2EFF8",
        "muted": "#B4AEC4",
        "primary": "#B8A6DB",
        "primary_hover": "#C6B8E4",
        "accent": "#E7A09A",
        "teal": "#8DD0C7",
        "border": "#494656",
        "code": "#1C1C26",
        "shadow": "rgba(0,0,0,.18)",
    },
}


def apply_styles(theme="light"):
    palette = PALETTES.get(theme, PALETTES["light"])

    variables = "\n".join(
        f"--{key.replace('_', '-')}: {value};"
        for key, value in palette.items()
    )

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

        :root {{
            {variables}
        }}

        /* GLOBAL */
        html, body, [data-testid="stAppViewContainer"] {{
            background: var(--page);
            color: var(--text);
            font-family: 'DM Sans', sans-serif;
        }}

        [data-testid="stHeader"] {{
            background: transparent;
        }}

        [data-testid="stMain"] .block-container {{
            max-width: 1550px;
            padding: 1.1rem clamp(1rem, 3vw, 2.8rem) 2.4rem;
        }}

        h1, h2, h3, h4 {{
            color: var(--text) !important;
            font-family: 'Manrope', sans-serif !important;
            letter-spacing: -.035em;
        }}

        p, li, label, [data-testid="stMarkdownContainer"] {{
            color: var(--text);
        }}

        [data-testid="stCaptionContainer"] {{
            color: var(--muted) !important;
        }}

        hr {{
            border-color: var(--border);
        }}

        /* BRAND */
        .workspace-brand {{
            display: flex;
            align-items: center;
            gap: 11px;
            padding: .25rem 0 .8rem;
            font: 800 1rem 'Manrope', sans-serif;
            color: var(--text);
        }}

        .workspace-brand-mark {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 35px;
            height: 35px;
            border-radius: 12px;
            background: var(--primary);
            color: #FFFFFF;
            box-shadow: 0 4px 14px var(--shadow);
        }}

        /* SIDEBAR */
        [data-testid="stSidebar"] {{
            background: var(--sidebar);
            border-right: 1px solid var(--border);
            min-width: 260px;
        }}

        [data-testid="stSidebar"] > div:first-child {{
            padding-top: 1rem;
        }}

        [data-testid="stSidebar"] * {{
            color: var(--sidebar-text);
        }}

        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{
            color: #C7C1D3 !important;
        }}

        [data-testid="stSidebar"] [data-testid="stExpander"] {{
            background: rgba(255,255,255,.035);
            border: 1px solid rgba(255,255,255,.12);
            border-radius: 12px;
        }}

        [data-testid="stSidebar"] div[data-testid="stButton"] button {{
            background: transparent;
            border-color: transparent;
            color: var(--sidebar-text);
            border-radius: 10px;
            text-align: left;
        }}

        [data-testid="stSidebar"] div[data-testid="stButton"] button:hover {{
            background: rgba(255,255,255,.09);
            border-color: rgba(255,255,255,.12);
        }}

        /* BUTTONS */
        div[data-testid="stButton"] button,
        div[data-testid="stFormSubmitButton"] button {{
            min-height: 2.65rem;
            border-radius: 11px;
            font-weight: 600;
            transition: transform .16s ease, box-shadow .16s ease,
                        background .16s ease;
        }}

        div[data-testid="stButton"] button:hover,
        div[data-testid="stFormSubmitButton"] button:hover {{
            transform: translateY(-1px);
            box-shadow: 0 5px 16px var(--shadow);
        }}

        div[data-testid="stButton"] button[kind="primary"],
        div[data-testid="stFormSubmitButton"] button[kind="primary"] {{
            background: var(--primary);
            color: #FFFFFF;
            border-color: var(--primary);
        }}

        div[data-testid="stButton"] button[kind="primary"]:hover {{
            background: var(--primary-hover);
            border-color: var(--primary-hover);
        }}

        /* INPUTS */
        input, textarea, [data-baseweb="select"] > div {{
            border-radius: 10px !important;
        }}

        [data-testid="stTextInput"] input,
        [data-testid="stTextArea"] textarea {{
            background: var(--surface);
            color: var(--text);
            border-color: var(--border);
        }}

        [data-testid="stFileUploader"] {{
            background: var(--surface);
            border: 1px dashed var(--border);
            border-radius: 13px;
            padding: .35rem;
        }}

        /* TITLES */
        .page-eyebrow {{
            font-size: .72rem;
            letter-spacing: .15em;
            text-transform: uppercase;
            color: var(--primary);
            font-weight: 700;
            margin-bottom: .55rem;
        }}

        .hero-title {{
            font: 800 clamp(2rem, 4vw, 3.1rem)/1.12 'Manrope', sans-serif;
            letter-spacing: -.055em;
            color: var(--text);
            margin: .2rem 0 .65rem;
        }}

        .hero-copy {{
            color: var(--muted);
            line-height: 1.75;
            max-width: 790px;
            margin-bottom: 1.3rem;
        }}

        .home-hero {{
            padding: 1.5rem 0 1.3rem;
        }}

        .home-typewriter {{
            display: flex;
            flex-direction: column;
            align-items: flex-start;
            gap: .06em;
            margin: .35rem 0 .8rem;
            font: 800 clamp(2.3rem, 5vw, 4.1rem)/1.1 'Manrope', sans-serif;
            letter-spacing: -.06em;
            color: var(--text);
        }}

        .home-typewriter span {{
            overflow: hidden;
            white-space: normal;
            animation: revealText .8s ease both;
        }}

        .home-typewriter span:nth-child(2) {{
            animation-delay: .18s;
            color: var(--primary-hover);
        }}

        @keyframes revealText {{
            from {{ opacity: 0; transform: translateY(12px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        .type-cursor::after {{
            content: "▍";
            color: var(--primary);
            margin-left: 4px;
            animation: blinkCursor 1s steps(2, start) infinite;
        }}

        @keyframes blinkCursor {{
            to {{ visibility: hidden; }}
        }}

        /* HERO TAGS */
        .hero-tags {{
            display: flex;
            flex-wrap: wrap;
            gap: .55rem;
            margin: 1.2rem 0 1.7rem;
        }}

        .hero-tag {{
            display: inline-flex;
            align-items: center;
            padding: .4rem .75rem;
            border: 1px solid var(--border);
            border-radius: 999px;
            background: var(--surface);
            color: var(--muted);
            font-size: .7rem;
            font-weight: 700;
            letter-spacing: .08em;
        }}

        .section-title {{
            font: 800 1.55rem 'Manrope', sans-serif;
            color: var(--text);
            margin: 1.5rem 0 .3rem;
            letter-spacing: -.04em;
        }}

        .section-subtitle {{
            color: var(--muted);
            margin-bottom: 1.1rem;
        }}

        /* HOME CARDS */
        .feature-card {{
            min-height: 245px;
            height: 100%;
            padding: 1.35rem;
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 19px;
            box-shadow: 0 6px 24px var(--shadow);
            transition: transform .2s ease, box-shadow .2s ease;
        }}

        .feature-card:hover {{
            transform: translateY(-3px);
            box-shadow: 0 12px 30px var(--shadow);
        }}

        .feature-label {{
            font-size: .68rem;
            font-weight: 700;
            letter-spacing: .12em;
            color: var(--muted);
        }}

        .feature-icon {{
            display: flex;
            align-items: center;
            justify-content: center;
            width: 47px;
            height: 47px;
            margin: 1.2rem 0;
            border-radius: 15px;
            background: var(--surface-alt);
            color: var(--primary-hover);
            font-size: 1.45rem;
        }}

        .feature-title {{
            font: 700 1.12rem 'Manrope', sans-serif;
            color: var(--text);
            margin-bottom: .5rem;
        }}

        .feature-copy {{
            color: var(--muted);
            line-height: 1.65;
            font-size: .91rem;
        }}

        .workflow-card {{
            height: 100%;
            padding: 1.2rem;
            border: 1px solid var(--border);
            background: var(--surface);
            border-radius: 15px;
        }}

        .workflow-number {{
            color: var(--primary-hover);
            font: 800 1.35rem 'Manrope', sans-serif;
            margin-bottom: .6rem;
        }}

        .workflow-title {{
            font: 700 1.05rem 'Manrope', sans-serif;
            margin-bottom: .3rem;
        }}

        .workflow-copy {{
            color: var(--muted);
            line-height: 1.6;
        }}

        .studio-footer {{
            margin-top: 3rem;
            padding-top: 1.2rem;
            border-top: 1px solid var(--border);
            color: var(--muted);
            font-size: .68rem;
            font-weight: 700;
            letter-spacing: .12em;
            text-align: center;
        }}

        /* SOFT INTRO CARDS */
        .soft-card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 19px;
            padding: 1.5rem;
            margin: .7rem 0 1.3rem;
            box-shadow: 0 7px 25px var(--shadow);
        }}

        .soft-card-title {{
            font: 800 clamp(1.4rem, 3vw, 2rem) 'Manrope', sans-serif;
            letter-spacing: -.04em;
            margin: .35rem 0 .65rem;
            color: var(--text);
        }}

        .soft-card-copy {{
            color: var(--muted);
            line-height: 1.75;
        }}

        /* CHAT BUBBLES */
        .message-row {{
            display: flex;
            width: 100%;
            margin: 1rem 0 .25rem;
        }}

        .user-row {{
            justify-content: flex-end;
        }}

        .assistant-row {{
            justify-content: flex-start;
            align-items: flex-start;
            gap: .6rem;
        }}

        .message-user {{
            max-width: min(82%, 760px);
            padding: .9rem 1.05rem;
            border: 1px solid var(--border);
            border-radius: 17px 17px 4px 17px;
            background: var(--surface-alt);
            color: var(--text);
            line-height: 1.7;
            overflow-wrap: anywhere;
            box-shadow: 0 3px 12px var(--shadow);
        }}

        .message-assistant {{
            width: 100%;
            padding: .1rem 0;
            color: var(--text);
            line-height: 1.8;
        }}

        .message-label {{
            font-size: .67rem;
            font-weight: 700;
            letter-spacing: .12em;
            color: var(--muted);
            margin-bottom: .45rem;
        }}

        .assistant-avatar {{
            display: flex;
            align-items: center;
            justify-content: center;
            flex: 0 0 32px;
            height: 32px;
            border-radius: 11px;
            background: var(--surface-alt);
            color: var(--primary-hover);
            font-weight: 800;
        }}

        /* CONTAINERS */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            border-color: var(--border);
            border-radius: 15px;
        }}

        [data-testid="stExpander"] {{
            border-color: var(--border);
            border-radius: 12px;
        }}

        [data-testid="stMetric"] {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: .9rem 1rem;
        }}

        [data-testid="stAlert"] {{
            border-radius: 12px;
        }}

        pre, code {{
            border-radius: 9px;
        }}

        /* MOBILE */
        @media (max-width: 850px) {{
            [data-testid="stMain"] .block-container {{
                padding-left: 1rem;
                padding-right: 1rem;
            }}

            .home-typewriter {{
                font-size: clamp(2rem, 8vw, 3rem);
            }}

            .message-user {{
                max-width: 94%;
            }}

            .feature-card {{
                min-height: auto;
            }}
        }}

        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                animation-duration: .01ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: .01ms !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )