import streamlit as st

from workspace_common import init_state, render_nav, render_sidebar


st.set_page_config(
    page_title="PyTorch Knowledge Studio",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_state()
render_nav("home")
render_sidebar("home")

st.markdown(
    """
    <div class="page-eyebrow">YOUR DOCUMENTATION WORKSPACE</div>
    <div class="home-hero">
        <div class="home-typewriter">
            <span>Understand PyTorch,</span>
            <span>one question at a time.</span>
        </div>
        <p class="hero-copy">
            Explore concepts, investigate errors, and review retrieval
            experiments in one documentation-focused workspace.
        </p>
        <div class="hero-tags">
            <span class="hero-tag">LOCAL RAG</span>
            <span class="hero-tag">CHROMADB</span>
            <span class="hero-tag">OLLAMA</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("")
st.markdown('<div class="section-title">Choose your workspace</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-subtitle">Three ways to explore your PyTorch documentation.</div>',
    unsafe_allow_html=True,
)

chat_col, debug_col, research_col = st.columns(3, gap="large")

cards = [
    (
        chat_col,
        "01",
        "◌",
        "Documentation Chat",
        "Ask about tensors, autograd, optimizers, neural networks, and training workflows.",
        "Open Chat →",
        "home_open_chat",
        "pages/1_Chat.py",
    ),
    (
        debug_col,
        "02",
        "⌘",
        "Debugging Studio",
        "Investigate tracebacks and code snippets with retrieval-grounded suggestions.",
        "Open Debug →",
        "home_open_debug",
        "pages/2_Debug.py",
    ),
    (
        research_col,
        "03",
        "▥",
        "Research & Evaluation",
        "Review recorded retrieval experiments, limitations, and future work.",
        "Explore Research →",
        "home_open_research",
        "pages/3_Research.py",
    ),
]

for col, number, icon, title, description, label, key, page in cards:
    with col:
        st.markdown(
            f"""
            <div class="feature-card">
                <div class="feature-label">WORKSPACE {number}</div>
                <div class="feature-icon">{icon}</div>
                <div class="feature-title">{title}</div>
                <div class="feature-copy">{description}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(
            label,
            key=key,
            type="primary",
            use_container_width=True,
        ):
            st.switch_page(page)

st.write("")
st.markdown('<div class="section-title">From question to understanding</div>', unsafe_allow_html=True)

step1, step2, step3 = st.columns(3)

for col, number, title, text in [
    (step1, "01", "Ask", "Describe a concept or a problem."),
    (step2, "02", "Retrieve", "Find relevant documentation chunks."),
    (step3, "03", "Inspect", "Review the answer and available evidence."),
]:
    with col:
        st.markdown(
            f"""
            <div class="workflow-card">
                <div class="workflow-number">{number}</div>
                <div class="workflow-title">{title}</div>
                <div class="workflow-copy">{text}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown(
    """
    <div class="studio-footer">
        PYTORCH KNOWLEDGE STUDIO · DOCUMENTATION-FOCUSED RAG
    </div>
    """,
    unsafe_allow_html=True,
)