
import html
import uuid
import streamlit as st

from workspace_common import (
    init_state,
    render_nav,
    render_sidebar,
    ensure_conversation,
    set_title,
    render_sources,
    render_evaluation_button,
    render_evaluation_panel,
    render_attachment_menu,
    consume_attachment_context,
)

# ============================================================
# IMPORT ANSWER GENERATION
# ============================================================

try:
    from generate_answer import generate_answer
    IMPORT_ERROR = None
except Exception as exc:
    generate_answer = None
    IMPORT_ERROR = f"{type(exc).__name__}: {exc}"


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Chat | PyTorch Knowledge Studio",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# INITIALIZE WORKSPACE
# ============================================================

init_state()
render_nav("chat")
render_sidebar("chat")

conversation = ensure_conversation("chat")


# ============================================================
# HEADER
# ============================================================

st.markdown(
    """
    <div class="page-eyebrow">YOUR PYTORCH COMPANION</div>
    <div class="hero-title">Chat with PyTorch Documentation</div>
    <p class="hero-copy">
        Explore tensors, autograd, neural networks, optimizers,
        and training using the project's retrieval pipeline.
    </p>
    """,
    unsafe_allow_html=True,
)


if generate_answer is None:
    st.error("The answer-generation module could not be imported.")
    st.code(IMPORT_ERROR)
    st.stop()


# ============================================================
# HELPERS
# ============================================================

def normalize_sources(sources):
    """Normalize different backend source formats."""

    if not sources:
        return []

    if isinstance(sources, list):
        return sources

    if isinstance(sources, tuple):
        return list(sources)

    if isinstance(sources, dict):
        return [sources]

    if isinstance(sources, str):
        return [{"source": sources}]

    return []


def queue_question(question):
    """Queue one question for processing."""

    question = (question or "").strip()

    if not question:
        return

    if st.session_state.get("chat_pending_prompt"):
        return

    if st.session_state.get("chat_processing", False):
        return

    st.session_state["chat_pending_prompt"] = question


def submit_chat():
    """
    Streamlit callback.

    The callback executes before the next script run, so clearing
    the widget value here avoids the widget-state exception.
    """

    question = (
        st.session_state.get("chat_prompt") or ""
    ).strip()

    if not question:
        st.session_state["chat_input_warning"] = True
        return

    st.session_state["chat_input_warning"] = False
    queue_question(question)

    # Safe inside the callback, before the next script run.
    st.session_state["chat_prompt"] = ""


def process_chat_question(question, conversation):
    """Generate an answer and link it to its specific query."""

    question = (question or "").strip()

    if not question:
        return

    if st.session_state.get("chat_processing", False):
        return

    st.session_state["chat_processing"] = True

    query_message_id = str(uuid.uuid4())

    try:
        attachment_context = consume_attachment_context("chat")

        full_prompt = question

        if attachment_context:
            full_prompt += (
                "\n\nAttached context:\n"
                + attachment_context
            )

        user_message = {
            "role": "user",
            "content": question,
            "message_id": query_message_id,
            "query_id": query_message_id,
        }

        if attachment_context:
            user_message["attachment_context"] = attachment_context

        conversation["messages"].append(user_message)
        set_title("chat", conversation, question)

        with st.spinner(
            "Searching documentation and generating an answer..."
        ):
            result = generate_answer(full_prompt)

        # Support tuple, dictionary, and string return formats.
        if isinstance(result, tuple):
            answer = result[0] if len(result) > 0 else ""
            sources = result[1] if len(result) > 1 else []
            status = "answered"
            explanation = None
            metrics = {}

        elif isinstance(result, dict):
            answer = result.get(
                "answer",
                result.get("response", ""),
            )
            sources = result.get("sources", [])
            status = result.get("status", "answered")
            explanation = result.get("assessment_explanation")
            metrics = result.get("evaluation", result.get("metrics", {}))

        else:
            answer = str(result) if result is not None else ""
            sources = []
            status = "answered"
            explanation = None
            metrics = {}

        answer = str(answer or "").strip()

        if not answer:
            answer = (
                "The answer-generation pipeline returned an empty answer. "
                "Check Ollama, retrieval, and the terminal logs."
            )
            status = "error"

        assistant_message = {
            "role": "assistant",
            "content": answer,
            "message_id": str(uuid.uuid4()),

            # Query-wise association
            "query": question,
            "query_id": query_message_id,
            "query_message_id": query_message_id,
            "evaluation_scope": "single_query",

            # Existing response information
            "sources": normalize_sources(sources),
            "status": status,
            "assessment_explanation": explanation,

            # Only metrics actually returned by the backend
            "evaluation": metrics if isinstance(metrics, dict) else {},
        }

        conversation["messages"].append(assistant_message)

    except Exception as exc:
        error_details = f"{type(exc).__name__}: {exc}"

        conversation["messages"].append({
            "role": "assistant",
            "content": (
                "The request could not be completed.\n\n"
                f"**Error:** `{error_details}`\n\n"
                "Check that Ollama is running, the configured model "
                "is available, and retrieval can access ChromaDB."
            ),
            "message_id": str(uuid.uuid4()),
            "query": question,
            "query_id": query_message_id,
            "query_message_id": query_message_id,
            "evaluation_scope": "single_query",
            "sources": [],
            "status": "error",
            "evaluation": {},
        })

    finally:
        st.session_state["chat_processing"] = False


# ============================================================
# SELECTED QUERY EVALUATION
# ============================================================

selected_id = st.session_state.get("selected_evaluation_id")
selected_kind = st.session_state.get("selected_evaluation_kind")

selected_message = None

if selected_kind == "chat" and selected_id:
    selected_message = next(
        (
            message
            for message in conversation["messages"]
            if message.get("message_id") == selected_id
            and message.get("role") == "assistant"
        ),
        None,
    )

if selected_message:
    main_col, evidence_col = st.columns([2.1, 1], gap="large")
else:
    main_col = st.container()
    evidence_col = None


# ============================================================
# MAIN CHAT
# ============================================================

with main_col:

    if not conversation["messages"]:

        st.markdown(
            """
            <div class="soft-card">
                <div class="page-eyebrow">START EXPLORING</div>
                <div class="soft-card-title">
                    What would you like to understand?
                </div>
                <div class="soft-card-copy">
                    Ask about tensors, autograd, torch.nn, optimizers,
                    data loaders, gradient descent, or training loops.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        suggestions = [
            "How does autograd work?",
            "Explain torch.nn.Module",
            "What is an optimizer?",
        ]

        cols = st.columns(3)

        for index, suggestion in enumerate(suggestions):
            with cols[index]:
                if st.button(
                    suggestion,
                    key=f"chat_suggestion_{index}",
                    use_container_width=True,
                    disabled=st.session_state.get(
                        "chat_processing", False
                    ),
                ):
                    queue_question(suggestion)
                    st.rerun()

    # Display messages
    for message in conversation["messages"]:

        role = message.get("role")
        content = str(message.get("content", ""))

        if role == "user":
            safe_content = html.escape(content).replace("\n", "<br>")

            st.markdown(
                f"""
                <div class="message-row user-row">
                    <div class="message-user">
                        <div class="message-label">YOU</div>
                        {safe_content}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if message.get("attachment_context"):
                st.caption("Supporting attachment context was included.")

            continue

        st.markdown(
            """
            <div class="message-row assistant-row">
                <div class="assistant-avatar">✦</div>
                <div class="message-assistant">
                    <div class="message-label">PYTORCH ASSISTANT</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(content)

        if message.get("status") == "error":
            st.caption("Answer generation failed.")
        else:
            st.caption("Generated using the project's answer pipeline.")

        source_col, evaluation_col = st.columns([1, 2])

        with source_col:
            sources = message.get("sources", [])

            with st.popover(
                f"📚 Sources ({len(sources)})",
                use_container_width=True,
            ):
                render_sources(sources)

        with evaluation_col:
            render_evaluation_button(message, "chat")

    # Input area
    st.divider()
    st.markdown("#### Your message")

    attachment_col, prompt_col, send_col = st.columns([1.2, 7, 0.9])

    with attachment_col:
        render_attachment_menu("chat")

    with prompt_col:
        st.text_input(
            "Ask a PyTorch question",
            key="chat_prompt",
            placeholder="Ask about PyTorch...",
            label_visibility="collapsed",
            disabled=st.session_state.get("chat_processing", False),
        )

    with send_col:
        st.button(
            "➤",
            key="chat_send",
            type="primary",
            use_container_width=True,
            disabled=st.session_state.get("chat_processing", False),
            on_click=submit_chat,
        )

    if st.session_state.pop("chat_input_warning", False):
        st.warning("Please enter a question first.")

    # Process a queued query
    pending_prompt = st.session_state.pop("chat_pending_prompt", "")

    if pending_prompt:
        process_chat_question(pending_prompt, conversation)
        st.rerun()


# ============================================================
# EVALUATION PANEL
# ============================================================

if evidence_col and selected_message:
    with evidence_col:
        with st.container(border=True):
            render_evaluation_panel(selected_message, "chat")


st.caption(
    "Conversation history is stored in the current Streamlit session only."
)

