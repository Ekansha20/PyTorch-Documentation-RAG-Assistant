
import html
import uuid
import streamlit as st

# ============================================================
# IMPORTS
# ============================================================

try:
    from workspace_common import (
        init_state,
        render_nav,
        render_sidebar,
        ensure_conversation,
        set_title,
        render_sources,
        render_evaluation_button,
        render_evaluation_panel,
    )

    from upload_utils import extract_uploaded_file, validate_file

    try:
        from src.failure_analyzer import analyze_failure
    except ImportError:
        from failure_analyzer import analyze_failure

    IMPORT_ERROR = None

except Exception as exc:
    IMPORT_ERROR = f"{type(exc).__name__}: {exc}"
    analyze_failure = None


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Debug | PyTorch Knowledge Studio",
    page_icon="⌘",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# INITIALIZE WORKSPACE
# ============================================================

init_state()
render_nav("debug")
render_sidebar("debug")

conversation = ensure_conversation("debug")


st.markdown(
    """
    <div class="page-eyebrow">INVESTIGATE · UNDERSTAND · FIX</div>
    <div class="hero-title">Debugging Studio</div>
    <p class="hero-copy">
        Investigate PyTorch errors using failure detection,
        retrieved documentation, and evidence-based corrections.
        Suggested fixes are not automatically executed.
    </p>
    """,
    unsafe_allow_html=True,
)


if analyze_failure is None:
    st.error("The failure analyzer could not be imported.")
    st.code(IMPORT_ERROR or "Unknown import error.")
    st.stop()


# ============================================================
# HELPERS
# ============================================================

def normalize_sources(sources):
    if not sources:
        return []

    if isinstance(sources, dict):
        return [sources]

    if isinstance(sources, str):
        return [{"source": sources}]

    if isinstance(sources, (list, tuple)):
        return list(sources)

    return []


def get_active_message(messages, message_id):
    return next(
        (
            message
            for message in messages
            if message.get("message_id") == message_id
            and message.get("role") == "assistant"
        ),
        None,
    )


def render_debug_result(result):
    """Display the structured failure analyzer output."""

    if not isinstance(result, dict):
        st.error("Unexpected failure analyzer result.")
        st.write(result)
        return

    status = result.get("status", "unknown")

    if status == "potential_failure":
        st.warning("Potential failure identified")
    elif status == "needs_more_evidence":
        st.info("More evidence is needed")
    elif status == "error":
        st.error("Analysis error")
    else:
        st.info(status.replace("_", " ").title())

    st.markdown("### Likely cause")
    st.write(result.get("diagnosis", "No diagnosis returned."))

    explanation = result.get("explanation")
    if explanation:
        st.markdown("### Assessment")
        st.write(explanation)

    st.markdown("### Evidence")
    evidence = result.get("evidence") or []

    if isinstance(evidence, str):
        evidence = [evidence]

    if evidence:
        for item in evidence:
            st.markdown(f"- {item}")
    else:
        st.caption("No supporting evidence was returned.")

    findings = result.get("static_findings") or []

    if findings:
        with st.expander(f"Static findings ({len(findings)})"):
            for index, finding in enumerate(findings, start=1):
                if not isinstance(finding, dict):
                    st.write(finding)
                    continue

                st.markdown(
                    f"**{index}. "
                    f"{finding.get('type', 'Finding').replace('_', ' ').title()}**"
                )
                st.write(finding.get("evidence", "No evidence description."))

                if finding.get("confidence") is not None:
                    st.caption(f"Confidence: {finding['confidence']}")

                if finding.get("basis"):
                    st.caption(f"Basis: {finding['basis']}")

                if finding.get("limitation"):
                    st.caption(f"Limitation: {finding['limitation']}")

    st.markdown("### Suggested correction")

    suggested_fix = result.get("suggested_fix")

    if isinstance(suggested_fix, dict):
        if suggested_fix.get("text"):
            st.write(suggested_fix["text"])

        if suggested_fix.get("code"):
            st.code(suggested_fix["code"], language="python")

        syntax_check = suggested_fix.get("syntax_check") or {}

        if syntax_check:
            syntax_status = syntax_check.get("syntax", "not_available")
            syntax_message = syntax_check.get("message", "No details returned.")

            if syntax_status == "valid":
                st.success(syntax_message)
            elif syntax_status == "invalid":
                st.error(syntax_message)
            else:
                st.info(syntax_message)

    elif suggested_fix:
        st.write(suggested_fix)

    else:
        st.info("No actionable correction was returned.")

    st.markdown("### Verification")
    st.info(
        str(result.get("verification_status", "not_run"))
        .replace("_", " ")
        .capitalize()
    )

    st.caption(
        "The analyzer does not execute the submitted code or guarantee "
        "that the proposed correction works."
    )

    limitations = result.get("limitations") or []

    if limitations:
        with st.expander("Limitations and assumptions"):
            for limitation in limitations:
                st.markdown(f"- {limitation}")

    rewritten_query = result.get("rewritten_query")

    if rewritten_query:
        with st.expander("Retrieval query"):
            st.write(rewritten_query)


def extract_attachments(uploaded_files):
    """Validate and extract supporting file content."""

    contexts = []
    metadata = []

    for uploaded_file in uploaded_files or []:
        filename = uploaded_file.name

        valid, error = validate_file(uploaded_file)

        if not valid:
            st.warning(f"{filename}: {error}")
            metadata.append({
                "name": filename,
                "status": "rejected",
                "message": error,
            })
            continue

        extracted = extract_uploaded_file(uploaded_file)

        if not isinstance(extracted, dict):
            metadata.append({
                "name": filename,
                "status": "failed",
                "message": "Unexpected extraction result.",
            })
            continue

        text = extracted.get("text")
        extraction_error = extracted.get("error")

        if text and text.strip():
            max_chars = 12000
            truncated = len(text) > max_chars
            text = text[:max_chars]

            contexts.append(f"FILE: {filename}\n{text}")

            metadata.append({
                "name": filename,
                "status": "extracted",
                "truncated": truncated,
                "characters_included": len(text),
            })

            st.success(f"Extracted: {filename}")

        else:
            message = extraction_error or "No readable text was extracted."
            metadata.append({
                "name": filename,
                "status": "failed",
                "message": message,
            })
            st.warning(f"{filename}: {message}")

    return contexts, metadata


# ============================================================
# SELECTED QUERY EVALUATION
# ============================================================

selected_id = st.session_state.get("selected_evaluation_id")
selected_kind = st.session_state.get("selected_evaluation_kind")

selected_message = (
    get_active_message(conversation["messages"], selected_id)
    if selected_kind == "debug"
    else None
)

if selected_message:
    history_col, evidence_col = st.columns([2.1, 1], gap="large")
else:
    history_col = st.container()
    evidence_col = None


# ============================================================
# DEBUG HISTORY
# ============================================================

with history_col:

    st.subheader("Debugging conversation")

    if not conversation["messages"]:
        st.info(
            "Share an error message, relevant PyTorch code, "
            "environment details, and expected behavior."
        )

    for message in conversation["messages"]:

        role = message.get("role")
        content = str(message.get("content", ""))

        if role == "user":
            st.markdown("### Debug request")
            st.markdown(content)
            continue

        st.markdown("### Debug assistant")
        st.markdown(content)

        status = message.get("status", "unknown")

        if status == "potential_failure":
            st.caption("Potential failure identified · Not runtime-verified")
        elif status == "needs_more_evidence":
            st.caption("More evidence needed")
        elif status == "error":
            st.caption("Analysis failed")
        else:
            st.caption("Suggested diagnosis · Not runtime-verified")

        source_col, evaluation_col = st.columns([1, 2])

        with source_col:
            sources = message.get("sources", [])

            with st.popover(
                f"📚 Sources ({len(sources)})",
                use_container_width=True,
            ):
                render_sources(sources)

        with evaluation_col:
            render_evaluation_button(message, "debug")


# ============================================================
# NEW DEBUG REQUEST
# ============================================================

with history_col:

    st.divider()
    st.subheader("New debugging request")

    with st.form(
        key=f"debug_request_form_{conversation['id']}",
        clear_on_submit=True,
    ):

        error_text = st.text_area(
            "1 · Error message or traceback",
            placeholder="Paste the complete traceback...",
            height=130,
        )

        code_text = st.text_area(
            "2 · Relevant PyTorch code",
            placeholder="Paste the code around the failing line...",
            height=170,
        )

        context_text = st.text_area(
            "3 · Environment and expected behavior",
            placeholder=(
                "PyTorch/Python version, CPU/GPU, expected output, "
                "actual behavior, or additional context..."
            ),
            height=100,
        )

        uploaded_files = st.file_uploader(
            "4 · Supporting files",
            type=["txt", "md", "py", "csv", "log", "pdf"],
            accept_multiple_files=True,
            key=f"debug_files_{conversation['id']}",
        )

        submitted = st.form_submit_button(
            "⌘ Analyze problem",
            type="primary",
            use_container_width=True,
        )


# ============================================================
# PROCESS DEBUG REQUEST
# ============================================================

if submitted:

    error_value = (error_text or "").strip()
    code_value = (code_text or "").strip()
    context_value = (context_text or "").strip()

    if not error_value and not code_value:
        st.warning("Enter an error message or relevant code.")
        st.stop()

    with st.spinner("Validating attachments and preparing context..."):
        attachment_contexts, attachment_metadata = extract_attachments(
            uploaded_files
        )

    attachment_names = [
        item.get("name", "Unknown file")
        for item in attachment_metadata
    ]

    context_parts = []

    if context_value:
        context_parts.append(
            "ENVIRONMENT AND EXPECTED BEHAVIOR:\n" + context_value
        )

    if attachment_contexts:
        context_parts.append(
            "ATTACHED FILE CONTENTS:\n" + "\n\n".join(attachment_contexts)
        )

    full_context = "\n\n".join(context_parts).strip()

    analyzer_code = code_value or "# No code snippet was supplied."

    if full_context:
        analyzer_code += (
            "\n\n# Additional debugging context follows.\n"
            '"""\n'
            f"{full_context}\n"
            '"""\n'
        )

    query_message_id = str(uuid.uuid4())

    request_content = (
        "ERROR / TRACEBACK\n"
        f"{error_value or 'Not provided'}\n\n"
        "CODE\n"
        f"{code_value or 'Not provided'}\n\n"
        "ENVIRONMENT / EXPECTED BEHAVIOR\n"
        f"{context_value or 'Not provided'}"
    )

    if attachment_names:
        request_content += "\n\nATTACHMENTS\n" + "\n".join(attachment_names)

    user_message = {
        "role": "user",
        "content": request_content,
        "message_id": query_message_id,
        "query_id": query_message_id,
        "debug_request": {
            "error": error_value,
            "code": code_value,
            "context": context_value,
            "attachments": attachment_names,
            "attachment_metadata": attachment_metadata,
            "extracted_context": full_context,
        },
    }

    conversation["messages"].append(user_message)

    set_title(
        "debug",
        conversation,
        error_value or code_value or "Debugging request",
    )

    try:
        with st.spinner(
            "Detecting failure patterns, retrieving documentation, "
            "and generating a diagnosis..."
        ):
            result = analyze_failure(
                code=analyzer_code,
                error_message=error_value,
            )

        if not isinstance(result, dict):
            raise TypeError(
                "analyze_failure() did not return a result dictionary."
            )

        status = result.get("status", "unknown")
        diagnosis = result.get(
            "diagnosis",
            "The analyzer did not return a diagnosis.",
        )
        explanation = result.get("explanation")

        answer_parts = [
            f"### Status\n{status.replace('_', ' ').title()}",
            f"### Likely cause\n{diagnosis}",
        ]

        if explanation:
            answer_parts.append(f"### Assessment\n{explanation}")

        evidence = result.get("evidence") or []

        if isinstance(evidence, str):
            evidence = [evidence]

        if evidence:
            answer_parts.append(
                "### Evidence\n" + "\n".join(f"- {item}" for item in evidence)
            )

        suggested_fix = result.get("suggested_fix")

        if isinstance(suggested_fix, dict):
            if suggested_fix.get("text"):
                answer_parts.append(
                    f"### Suggested fix\n{suggested_fix['text']}"
                )

            if suggested_fix.get("code"):
                answer_parts.append(
                    "### Corrected code\n```python\n"
                    f"{suggested_fix['code']}\n```"
                )

        elif suggested_fix:
            answer_parts.append(f"### Suggested fix\n{suggested_fix}")

        else:
            answer_parts.append(
                "### Suggested fix\nNo actionable correction was returned."
            )

        answer_parts.append(
            "### Verification\n"
            f"{result.get('verification_status', 'not_run')}\n\n"
            "The submitted code and proposed correction were not "
            "runtime-verified by this analyzer."
        )

        metrics = result.get("evaluation", result.get("metrics", {}))

        assistant_message = {
            "role": "assistant",
            "content": "\n\n".join(answer_parts),
            "message_id": str(uuid.uuid4()),

            # Query-wise association
            "query": request_content,
            "query_id": query_message_id,
            "query_message_id": query_message_id,
            "evaluation_scope": "single_query",

            # Structured debugging information
            "sources": normalize_sources(result.get("sources")),
            "status": status,
            "assessment_explanation": explanation,
            "debug_result": result,
            "evaluation": metrics if isinstance(metrics, dict) else {},
        }

        conversation["messages"].append(assistant_message)

    except Exception as exc:
        conversation["messages"].append({
            "role": "assistant",
            "content": (
                "The debugging analysis could not be completed.\n\n"
                f"**Error:** `{type(exc).__name__}: {exc}`"
            ),
            "message_id": str(uuid.uuid4()),
            "query": request_content,
            "query_id": query_message_id,
            "query_message_id": query_message_id,
            "evaluation_scope": "single_query",
            "sources": [],
            "status": "error",
            "evaluation": {},
        })

    st.rerun()


# ============================================================
# EVIDENCE AND EVALUATION PANEL
# ============================================================

if evidence_col and selected_message:

    with evidence_col:
        with st.container(border=True):

            render_evaluation_panel(selected_message, "debug")

            structured_result = selected_message.get("debug_result")

            if structured_result:
                st.divider()
                st.markdown("### Full analysis details")
                render_debug_result(structured_result)


st.caption(
    "PyTorch Knowledge Studio provides debugging suggestions. "
    "It does not execute submitted code or guarantee a proposed fix."
)

