from pathlib import Path
from datetime import datetime
import sys
import uuid
import streamlit as st

FRONTEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = FRONTEND_DIR.parent
SRC_DIR = PROJECT_ROOT / "src"

for path in (PROJECT_ROOT, SRC_DIR, FRONTEND_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


def init_state():
    defaults = {
        "theme": "light",
        "chat_conversations": [],
        "debug_conversations": [],
        "chat_folders": ["Autograd & Gradients", "Neural Networks", "Optimizers"],
        "debug_folders": ["Runtime Errors", "Tensor Errors"],
        "active_chat_id": None,
        "active_debug_id": None,
        "selected_evaluation_id": None,
        "selected_evaluation_kind": None,
        "pending_attachments": {"chat": [], "debug": []},
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    from styles import apply_styles
    apply_styles(st.session_state.theme)


def toggle_theme():
    st.session_state.theme = (
        "dark" if st.session_state.theme == "light" else "light"
    )


def get_config(kind):
    prefix = "debug" if kind == "debug" else "chat"
    return {
        "conversations": f"{prefix}_conversations",
        "folders": f"{prefix}_folders",
        "active": f"active_{prefix}_id",
        "label": prefix.title(),
    }


def get_conversations(kind):
    return st.session_state[get_config(kind)["conversations"]]


def get_active_conversation(kind):
    cfg = get_config(kind)
    active_id = st.session_state.get(cfg["active"])
    return next(
        (c for c in get_conversations(kind) if c["id"] == active_id),
        None,
    )


def new_conversation(kind):
    cfg = get_config(kind)
    conversation = {
        "id": str(uuid.uuid4()),
        "title": "New conversation",
        "messages": [],
        "folder": None,
        "created_at": datetime.now().strftime("%d %b %Y, %I:%M %p"),
    }

    st.session_state[cfg["conversations"]].insert(0, conversation)
    st.session_state[cfg["active"]] = conversation["id"]
    st.session_state["selected_evaluation_id"] = None
    st.session_state["selected_evaluation_kind"] = None
    return conversation


def ensure_conversation(kind):
    return get_active_conversation(kind) or new_conversation(kind)


def set_title(kind, conversation, title):
    if len(conversation["messages"]) <= 2 and title.strip():
        conversation["title"] = " ".join(title.split())[:55]


def delete_conversation(kind, conversation_id):
    cfg = get_config(kind)
    st.session_state[cfg["conversations"]] = [
        c for c in get_conversations(kind) if c["id"] != conversation_id
    ]

    if st.session_state[cfg["active"]] == conversation_id:
        st.session_state[cfg["active"]] = None

    st.session_state["selected_evaluation_id"] = None
    st.session_state["selected_evaluation_kind"] = None


def render_nav(kind):
    st.markdown(
        """
        <div class="workspace-brand">
            <span class="workspace-brand-mark">✦</span>
            <span>PyTorch Knowledge Studio</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, home, chat, debug, research, theme = st.columns(
        [3.2, 1, 1, 1, 1.25, 0.7]
    )

    with home:
        if st.button("⌂ Home", key=f"{kind}_nav_home", use_container_width=True):
            st.switch_page("app.py")

    with chat:
        if st.button(
            "◌ Chat",
            key=f"{kind}_nav_chat",
            type="primary" if kind == "chat" else "secondary",
            use_container_width=True,
        ):
            st.switch_page("pages/1_Chat.py")

    with debug:
        if st.button(
            "⌘ Debug",
            key=f"{kind}_nav_debug",
            type="primary" if kind == "debug" else "secondary",
            use_container_width=True,
        ):
            st.switch_page("pages/2_Debug.py")

    with research:
        if st.button(
            "▥ Research",
            key=f"{kind}_nav_research",
            type="primary" if kind == "research" else "secondary",
            use_container_width=True,
        ):
            st.switch_page("pages/3_Research.py")

    with theme:
        if st.button(
            "☾" if st.session_state.theme == "light" else "☀",
            key=f"{kind}_nav_theme",
            help="Toggle light and dark themes",
            use_container_width=True,
        ):
            toggle_theme()
            st.rerun()

    st.divider()


def render_sidebar(kind):
    cfg = get_config(kind)
    conversations = get_conversations(kind)

    with st.sidebar:
        st.markdown("### ◈ PyTorch Studio")
        st.caption(f"{cfg['label']} workspace")

        if st.button(
            "＋  New conversation",
            key=f"{kind}_new",
            use_container_width=True,
            type="primary",
        ):
            new_conversation(kind)
            st.rerun()

        search = st.text_input(
            "Search history",
            key=f"{kind}_history_search",
            placeholder="Search conversations...",
        ).strip().lower()

        matching = [
            c for c in conversations
            if search in c["title"].lower()
            or any(
                search in str(m.get("content", "")).lower()
                for m in c["messages"]
            )
        ]

        st.caption("CONVERSATIONS")

        if not matching:
            st.caption("No matching conversations.")

        for item in matching:
            with st.container():
                active = item["id"] == st.session_state[cfg["active"]]
                left, right = st.columns([5, 1])

                with left:
                    if st.button(
                        ("● " if active else "○ ") + item["title"][:29],
                        key=f"{kind}_open_{item['id']}",
                        use_container_width=True,
                        help=item["created_at"],
                        type="primary" if active else "secondary",
                    ):
                        st.session_state[cfg["active"]] = item["id"]
                        st.session_state["selected_evaluation_id"] = None
                        st.session_state["selected_evaluation_kind"] = None
                        st.rerun()

                with right:
                    if st.button("×", key=f"{kind}_delete_{item['id']}"):
                        delete_conversation(kind, item["id"])
                        st.rerun()

        st.divider()
        st.markdown("#### Projects")

        folders = st.session_state[cfg["folders"]]

        with st.form(f"{kind}_new_folder_form"):
            folder_name = st.text_input(
                "Create project",
                placeholder="Project name...",
            )
            create_folder = st.form_submit_button(
                "＋ Create",
                use_container_width=True,
            )

        if create_folder:
            folder_name = folder_name.strip()
            if folder_name and folder_name not in folders:
                folders.append(folder_name)
                st.rerun()

        for folder in list(folders):
            with st.expander(f"▰ {folder}"):
                items = [c for c in conversations if c["folder"] == folder]

                for item in items:
                    if st.button(
                        item["title"][:32],
                        key=f"{kind}_{folder}_{item['id']}",
                        use_container_width=True,
                    ):
                        st.session_state[cfg["active"]] = item["id"]
                        st.rerun()

                if not items:
                    st.caption("Move conversations here to organize them.")

                if st.button(
                    "Remove project",
                    key=f"{kind}_remove_{folder}",
                ):
                    folders.remove(folder)
                    for item in conversations:
                        if item["folder"] == folder:
                            item["folder"] = None
                    st.rerun()

        active = get_active_conversation(kind)

        if active and folders:
            st.divider()
            with st.expander("Organize active conversation"):
                selected_folder = st.selectbox(
                    "Project",
                    ["No project"] + folders,
                    index=(
                        folders.index(active["folder"]) + 1
                        if active["folder"] in folders else 0
                    ),
                    key=f"{kind}_move_folder",
                )

                if st.button(
                    "Move conversation",
                    key=f"{kind}_move_button",
                    use_container_width=True,
                ):
                    active["folder"] = (
                        None if selected_folder == "No project"
                        else selected_folder
                    )
                    st.rerun()


def render_sources(sources):
    if not sources:
        st.caption("No source metadata was returned.")
        return

    if isinstance(sources, (str, dict)):
        sources = [sources]

    with st.expander(f"📚 Retrieved sources · {len(sources)}"):
        for i, source in enumerate(sources, 1):
            if isinstance(source, dict):
                name = (
                    source.get("source")
                    or source.get("file")
                    or source.get("document")
                    or f"Source {i}"
                )
                st.markdown(f"**{i}. {name}**")

                if source.get("chunk_id") is not None:
                    st.caption(f"Chunk: {source['chunk_id']}")

                if source.get("rerank_score") is not None:
                    st.caption(f"Rerank score: {source['rerank_score']}")

                if source.get("content") or source.get("text"):
                    with st.expander("View retrieved text"):
                        st.write(source.get("content") or source.get("text"))
            else:
                st.write(f"{i}. {source}")


def render_evaluation_button(message, kind):
    message_id = message.get("message_id")
    if not message_id:
        return

    selected = (
        st.session_state.get("selected_evaluation_id") == message_id
        and st.session_state.get("selected_evaluation_kind") == kind
    )

    if st.button(
        "✕ Close evaluation" if selected else "◎ Inspect evidence",
        key=f"{kind}_evaluate_{message_id}",
        use_container_width=True,
    ):
        st.session_state["selected_evaluation_id"] = (
            None if selected else message_id
        )
        st.session_state["selected_evaluation_kind"] = (
            None if selected else kind
        )
        st.rerun()


def render_evaluation_panel(message, kind):
    """Inspect evaluation evidence for one selected Chat/Debug response.

    This panel intentionally reports only stored metadata. It does not invent
    numeric quality scores when the backend has not calculated them.
    """
    title_col, close_col = st.columns([5, 1])

    with title_col:
        st.markdown("### Query-wise evidence & evaluation")

    with close_col:
        if st.button("× Close", key=f"{kind}_eval_close"):
            st.session_state["selected_evaluation_id"] = None
            st.session_state["selected_evaluation_kind"] = None
            st.rerun()

    # Scope and identity: each panel is tied to the selected assistant message.
    st.caption(f"Workspace: {kind.title()} · Evaluation scope: single query")
    st.caption(f"Response ID: {message.get('message_id', 'not recorded')}")
    if message.get("query_message_id"):
        st.caption(f"Request ID: {message['query_message_id']}")

    query = message.get("query") or message.get("original_query")
    if query:
        st.markdown("#### Original query / debugging request")
        st.write(query)
    else:
        st.info(
            "This older response has no stored query field. Its response and "
            "available source metadata can still be inspected below."
        )

    status = message.get("status", "not recorded")
    st.markdown("#### Response status")
    st.info(str(status).replace("_", " ").title())

    sources = message.get("sources") or []
    if isinstance(sources, (str, dict)):
        sources = [sources]
    st.metric("Retrieved sources", len(sources))
    render_sources(sources)

    explanation = message.get("assessment_explanation")
    if explanation:
        st.markdown("#### Assessment notes")
        st.write(explanation)

    # Display measured timings/metrics only when the backend actually stored them.
    metrics = message.get("evaluation_metrics") or message.get("metrics") or {}
    if isinstance(metrics, dict) and metrics:
        st.markdown("#### Recorded metrics")
        for key, value in metrics.items():
            if isinstance(value, (int, float, str, bool)) or value is None:
                label = str(key).replace("_", " ").title()
                st.write(f"**{label}:** {value}")

    if kind == "debug":
        debug_error = message.get("debug_error")
        debug_code = message.get("debug_code")
        debug_context = message.get("debug_context")
        if debug_error:
            st.markdown("#### Submitted error")
            st.code(str(debug_error))
        if debug_code:
            st.markdown("#### Submitted code")
            st.code(str(debug_code), language="python")
        if debug_context:
            st.markdown("#### Environment / expected behavior")
            st.write(str(debug_context))

        debug_result = message.get("debug_result")
        if isinstance(debug_result, dict):
            st.markdown("#### Failure-analysis evidence")
            diagnosis = debug_result.get("diagnosis")
            if diagnosis:
                st.write(f"**Diagnosis:** {diagnosis}")
            findings = debug_result.get("static_findings") or []
            if findings:
                st.write("**Static findings:**")
                for finding in findings:
                    if isinstance(finding, dict):
                        finding_type = str(finding.get("type", "Finding")).replace("_", " ").title()
                        st.write(f"- **{finding_type}:** {finding.get('evidence', 'No evidence description.')}")
                    else:
                        st.write(f"- {finding}")
            verification = debug_result.get("verification_status", "not_run")
            st.caption(
                "Verification status: " + str(verification).replace("_", " ").capitalize()
            )
            st.caption("The analyzer does not execute the submitted code or prove that a fix works.")

    st.divider()
    st.caption(
        "This panel is query-specific and displays stored evidence/metadata. "
        "It does not currently calculate independent relevance, factuality, "
        "faithfulness, or correctness scores unless those metrics are explicitly "
        "provided by the backend. Retrieved sources alone do not prove correctness."
    )


def render_attachment_menu(kind):
    from upload_utils import extract_uploaded_file, validate_file

    with st.popover("＋ Attach", help="Attach documents or images"):
        st.caption("Text extraction is attempted locally.")

        files = st.file_uploader(
            "Files",
            type=["txt", "md", "py", "pdf", "csv", "log", "png", "jpg", "jpeg"],
            accept_multiple_files=True,
            key=f"{kind}_attachments",
        )

        processed = []

        for file in files or []:
            valid, error = validate_file(file)

            if not valid:
                st.error(f"{file.name}: {error}")
                continue

            result = extract_uploaded_file(file)

            if result.get("text"):
                processed.append(
                    f"FILE: {result['name']}\n{result['text'][:12000]}"
                )
                st.success(f"Extracted: {file.name}")
            else:
                st.warning(f"{file.name}: {result.get('error')}")

        st.session_state["pending_attachments"][kind] = processed


def consume_attachment_context(kind):
    attachments = st.session_state["pending_attachments"].get(kind, [])
    st.session_state["pending_attachments"][kind] = []
    return "\n\n".join(attachments)