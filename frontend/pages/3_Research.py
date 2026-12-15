import pandas as pd
import streamlit as st
import altair as alt

from workspace_common import init_state, render_nav, render_sidebar


st.set_page_config(
    page_title="Research | PyTorch Knowledge Studio",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_state()
render_nav("research")
render_sidebar("research")

st.markdown(
    """
    <div class="page-eyebrow">EXPERIMENTS · EVIDENCE · NEXT STEPS</div>
    <div class="hero-title">Research & Evaluation</div>
    <p class="hero-copy">
        Review the recorded retrieval experiments and their limitations.
    </p>
    """,
    unsafe_allow_html=True,
)

st.info(
    "These are previously recorded results from an eight-question evaluation "
    "set. This page displays the recorded results; it does not rerun "
    "experiments or establish general answer correctness."
)

results = pd.DataFrame([
    {"Method": "Baseline retrieval", "Correct Top-3": 7, "Total": 8},
    {"Method": "Query rewriting only", "Correct Top-3": 7, "Total": 8},
    {"Method": "Reranking only", "Correct Top-3": 7, "Total": 8},
    {"Method": "Combined retrieval pipeline", "Correct Top-3": 8, "Total": 8},
])

results["Top-3 accuracy (%)"] = results["Correct Top-3"] / results["Total"] * 100

a, b, c = st.columns(3)

a.metric("Recorded test questions", "8")
b.metric("Baseline Top-3", "87.5%")
c.metric("Combined pipeline Top-3", "100%")

st.caption(
    "The 100% result means 8 of 8 questions met the recorded retrieval "
    "criterion. It is not a general-purpose accuracy estimate."
)

st.subheader("Recorded retrieval performance")

chart = (
    alt.Chart(results)
    .mark_bar(cornerRadiusTopLeft=7, cornerRadiusTopRight=7)
    .encode(
        x=alt.X(
            "Method:N",
            title=None,
            sort=None,
            axis=alt.Axis(labelAngle=-15, labelLimit=250),
        ),
        y=alt.Y(
            "Top-3 accuracy (%):Q",
            title="Top-3 accuracy (%)",
            scale=alt.Scale(domain=[0, 100], nice=False),
        ),
        tooltip=[
            "Method",
            "Correct Top-3",
            "Total",
            alt.Tooltip("Top-3 accuracy (%):Q", format=".1f"),
        ],
    )
    .properties(height=350)
)

st.altair_chart(chart, use_container_width=True)

st.subheader("Results table")
display_results = results.copy()
display_results["Top-3 accuracy (%)"] = display_results[
    "Top-3 accuracy (%)"
].round(1)
st.dataframe(display_results, use_container_width=True, hide_index=True)

st.divider()
st.subheader("System workflow")

workflow = [
    (
        "01 · Documentation collection",
        "Collect PyTorch documentation pages and text for processing.",
    ),
    (
        "02 · Cleaning and chunking",
        "Clean the collected text and divide it into retrievable chunks.",
    ),
    (
        "03 · Embeddings and vector storage",
        "Represent chunks as vectors and store them in the existing ChromaDB "
        "collection.",
    ),
    (
        "04 · Retrieval improvements",
        "Compare baseline retrieval, query rewriting, reranking, and their "
        "combined configuration.",
    ),
    (
        "05 · Answer generation",
        "Pass retrieved context to the local Ollama language model.",
    ),
    (
        "06 · Evidence inspection",
        "Expose available source metadata so users can inspect the retrieved "
        "evidence.",
    ),
]

for title, description in workflow:
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.write(description)

st.divider()
st.subheader("Limitations")

st.markdown(
    """
    - The recorded evaluation contains only eight questions.
    - Results may not generalize to other PyTorch topics or query styles.
    - Retrieval accuracy does not measure generated-answer faithfulness,
      completeness, or factual correctness.
    - More controlled experiments are needed to isolate the contribution
      of each retrieval component.
    """
)

st.subheader("Next steps")

st.markdown(
    """
    - Expand the evaluation set across autograd, tensors, `torch.nn`,
      optimizers, data loading, and training workflows.
    - Record per-question results and retrieval failure cases.
    - Evaluate answer faithfulness and source support separately.
    - Record model versions, retrieval settings, and experimental conditions.
    - Preserve the experiment logs for the research paper.
    """
)

st.caption("Recorded results only · No live evaluation was performed.")