"""
Conservative PyTorch failure detection and correction.

This module:
- Detects recognizable error signatures and weak code-pattern clues.
- Retrieves PyTorch documentation through improved_retrieval.
- Uses Ollama to produce an evidence-based diagnosis and minimal correction.
- Checks proposed Python syntax only; it does not execute user code.
"""

import ast
import re
import requests

try:
    from .improved_retrieval import run_retrieval_methods
except ImportError:
    # Supports running with src/ directly on sys.path.
    from improved_retrieval import run_retrieval_methods


OLLAMA_URL = "http://localhost:11434/api/generate"
LLM_MODEL = "llama3.2:3b"
REQUEST_TIMEOUT = 240


# ---------------------------------------------------------------------
# 1. Failure detection
# ---------------------------------------------------------------------

def _finding(failure_type, evidence, confidence, limitation, basis):
    """Create a consistent detection finding."""
    return {
        "type": failure_type,
        "evidence": evidence,
        "confidence": confidence,
        "basis": basis,
        "limitation": limitation,
    }


def detect_known_patterns(code, error_message=""):
    """
    Detect recognizable PyTorch failure signals.

    Explicit error-message matches are stronger evidence than code-only
    heuristics. Findings are clues, not proof that the entire program is
    incorrect. This function deliberately does not execute supplied code.
    """
    code = code or ""
    error_message = error_message or ""

    compact = re.sub(r"\s+", "", code).lower()
    error = error_message.lower()

    findings = []

    # --- Autograd / gradient tracking ---

    grad_error_patterns = (
        "does not require grad",
        "doesn't require grad",
        "does not have a grad_fn",
        "doesn't have a grad_fn",
        "no grad_fn",
        "element 0 of tensors does not require grad",
    )

    if any(pattern in error for pattern in grad_error_patterns):
        findings.append(_finding(
            "gradient_tracking_issue",
            "The supplied error explicitly indicates that the tensor or "
            "output is not connected to a gradient-tracking graph.",
            "high",
            "Inspect the tensor used for backward(), where it was created, "
            "and whether computation occurred under no_grad/inference mode "
            "or after detach().",
            "error_message",
        ))

    elif (
        ".backward(" in compact
        and (
            "torch.tensor(" in compact
            or ".detach(" in compact
        )
        and "requires_grad=true" not in compact
    ):
        findings.append(_finding(
            "possible_gradient_tracking_issue",
            "backward() appears with tensor construction or detach(), but "
            "requires_grad=True does not appear in the supplied code.",
            "low",
            "The relevant tensor may have been created elsewhere; the "
            "snippet alone cannot establish that gradient tracking is the cause.",
            "code_heuristic",
        ))

    # --- Reusing an autograd graph ---

    if "backward through the graph a second time" in error:
        findings.append(_finding(
            "autograd_graph_reuse_issue",
            "The error indicates that a computation graph may be reused "
            "after saved intermediates were freed.",
            "high",
            "Confirm whether the same graph is backpropagated through more "
            "than once and whether retain_graph=True is actually required.",
            "error_message",
        ))

    # --- In-place autograd modifications ---

    if (
        "inplace operation" in error
        or "modified by an inplace operation" in error
    ):
        findings.append(_finding(
            "autograd_inplace_modification_issue",
            "The error refers to an in-place operation that may have "
            "modified a tensor needed for gradient computation.",
            "high",
            "Identify the operation and tensor version named in the complete "
            "traceback before changing the operation.",
            "error_message",
        ))

    # --- Tensor shape / dimension errors ---

    shape_error_patterns = (
        "sizes of tensors must match",
        "size of tensor a",
        "must match the size",
        "expected size",
        "dimension out of range",
        "mat1 and mat2 shapes cannot be multiplied",
        "shapes cannot be multiplied",
        "size mismatch",
        "the size of tensor",
        "invalid shape",
        "shape mismatch",
    )

    has_shape_error = any(
        pattern in error for pattern in shape_error_patterns
    )

    shape_operations = (
        "torch.cat(",
        "torch.stack(",
        "torch.mm(",
        "torch.matmul(",
        "torch.bmm(",
        "linear(",
        ".view(",
        ".reshape(",
    )

    has_shape_operation = any(
        token in compact for token in shape_operations
    )

    if has_shape_error:
        findings.append(_finding(
            "tensor_shape_or_dimension_issue",
            "The supplied error message explicitly indicates incompatible "
            "tensor sizes, dimensions, or matrix shapes.",
            "high",
            "The exact failing operation and runtime tensor shapes are needed "
            "to identify the dimension that must change.",
            "error_message",
        ))

    elif has_shape_operation:
        findings.append(_finding(
            "possible_tensor_shape_issue",
            "The code contains an operation that commonly requires "
            "compatible tensor shapes; no matching shape error was supplied.",
            "low",
            "The presence of a shape-sensitive operation alone does not mean "
            "the shapes are incompatible.",
            "code_heuristic",
        ))

    # --- CPU / GPU device mismatch ---

    device_error_patterns = (
        "tensors are on different devices",
        "expected all tensors to be on the same device",
        "found at least two devices",
        "device type",
        "same device",
        "cuda and cpu",
        "cpu and cuda",
    )

    if any(pattern in error for pattern in device_error_patterns):
        findings.append(_finding(
            "device_mismatch",
            "The error message indicates that an operation received tensors "
            "or parameters on incompatible devices.",
            "high",
            "Check the devices of the input, target, model parameters, and "
            "any newly created tensors at the failing operation.",
            "error_message",
        ))

    # --- Data type mismatch ---

    dtype_error_patterns = (
        "expected scalar type",
        "mat1 and mat2 must have the same dtype",
        "found dtype",
        "same dtype",
        "dtype mismatch",
        "not implemented for",
        "cannot cast",
    )

    if any(pattern in error for pattern in dtype_error_patterns):
        findings.append(_finding(
            "dtype_or_operation_type_issue",
            "The error message indicates incompatible data types or an "
            "operation unsupported for the supplied type.",
            "medium",
            "The exact operands and operation determine whether conversion "
            "is appropriate; avoid blindly casting every tensor.",
            "error_message",
        ))

    # --- Loss / target / label errors ---

    loss_error_patterns = (
        "target size",
        "target and input",
        "expected input batch_size",
        "batch_size",
        "out of bounds",
        "target is out of bounds",
        "multi-target not supported",
        "only batches of spatial targets supported",
    )

    if any(pattern in error for pattern in loss_error_patterns):
        findings.append(_finding(
            "loss_or_target_format_issue",
            "The error may involve loss-function inputs, target shape, batch "
            "dimensions, or target labels.",
            "medium",
            "Check the selected loss function's documented input and target "
            "formats, class-index range, and tensor shapes.",
            "error_message",
        ))

    # --- Missing gradients / optimizer configuration ---
    # Avoid duplicating a more specific autograd finding for the same error.

    if (
        ("grad is none" in error or "does not have a grad" in error)
        and not any(
            finding["type"] in {
                "gradient_tracking_issue",
                "autograd_graph_reuse_issue",
                "autograd_inplace_modification_issue",
            }
            for finding in findings
        )
    ):
        findings.append(_finding(
            "missing_gradient_issue",
            "The error or message refers to a missing gradient.",
            "medium",
            "A missing gradient may be expected for unused or frozen parameters; "
            "inspect the graph and optimizer parameter groups.",
            "error_message",
        ))

    return findings


# ---------------------------------------------------------------------
# 2. Normalize retrieved documentation
# ---------------------------------------------------------------------

def get_chunk_text(chunk):
    """Read document text from supported retrieval result formats."""
    if isinstance(chunk, str):
        return chunk.strip()

    if isinstance(chunk, dict):
        for key in ("text", "content", "document", "chunk"):
            value = chunk.get(key)

            if isinstance(value, str) and value.strip():
                return value.strip()

    return ""


def get_sources(chunks):
    """Return source metadata without assuming every result has metadata."""
    sources = []

    if not isinstance(chunks, (list, tuple)):
        return sources

    for chunk in chunks:
        if isinstance(chunk, dict):
            sources.append({
                "source": chunk.get("source", "unknown"),
                "chunk_id": chunk.get("chunk_id"),
                "rerank_score": chunk.get("rerank_score"),
            })

    return sources


# ---------------------------------------------------------------------
# 3. Consistent result format
# ---------------------------------------------------------------------

def make_result(
    status,
    diagnosis,
    evidence=None,
    suggested_fix=None,
    explanation="",
    limitations=None,
    findings=None,
    sources=None,
    rewritten_query=None,
):
    """Return a consistent result dictionary for the Debug interface."""
    return {
        "status": status,
        "diagnosis": diagnosis,
        "evidence": evidence or [],
        "suggested_fix": suggested_fix,
        "explanation": explanation,
        "verification_status": "not_run",
        "static_findings": findings or [],
        "sources": sources or [],
        "rewritten_query": rewritten_query,
        "limitations": limitations or [],
    }


def abstain(message, **kwargs):
    """Return a safe result when evidence or a dependency is unavailable."""
    defaults = {
        "status": "needs_more_evidence",
        "diagnosis": message,
        "explanation": message,
        "suggested_fix": None,
        "limitations": [
            "No correction has been executed or verified."
        ],
    }

    defaults.update(kwargs)

    return make_result(**defaults)


# ---------------------------------------------------------------------
# 4. Parse structured LLM output and inspect proposed code
# ---------------------------------------------------------------------

def parse_model_response(raw):
    """
    Parse labelled sections from plain-text or Markdown LLM responses.

    Supports headings such as:
        Assessment:
        **Assessment**
        ### Assessment
        **Likely cause:**
    """
    headings = [
        "Assessment",
        "Evidence",
        "Likely cause",
        "Suggested correction",
        "Limitations",
    ]

    sections = {heading: [] for heading in headings}
    current = None

    heading_pattern = re.compile(
        r"^\s{0,3}(?:#{1,6}\s*)?"
        r"\**\s*(Assessment|Evidence|Likely cause|"
        r"Suggested correction|Limitations)\s*:?\s*\**\s*$",
        flags=re.IGNORECASE,
    )

    inline_pattern = re.compile(
        r"^\s{0,3}(?:#{1,6}\s*)?\**\s*"
        r"(Assessment|Evidence|Likely cause|"
        r"Suggested correction|Limitations)\s*:\s*\**\s*(.*)$",
        flags=re.IGNORECASE,
    )

    for line in (raw or "").splitlines():
        stripped = line.strip()

        match = heading_pattern.match(stripped)

        if match:
            matched_heading = match.group(1).lower()

            current = next(
                heading
                for heading in headings
                if heading.lower() == matched_heading
            )
            continue

        inline_match = inline_pattern.match(stripped)

        if inline_match:
            matched_heading = inline_match.group(1).lower()

            current = next(
                heading
                for heading in headings
                if heading.lower() == matched_heading
            )

            content = inline_match.group(2).strip()

            if content:
                sections[current].append(content)

            continue

        if current and stripped:
            sections[current].append(stripped)

    return {
        heading: "\n".join(lines).strip()
        for heading, lines in sections.items()
    }


def extract_python_code(text):
    """Extract a Python code block, if one is supplied."""
    if not text:
        return None

    match = re.search(
        r"```(?:python|py)?[ \t]*\n(.*?)```",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if match:
        candidate = match.group(1).strip()
        return candidate or None

    return None


def syntax_check(code):
    """
    Check syntax only.

    This does not establish correctness, safety, runtime success,
    or preservation of intended behavior.
    """
    if not code:
        return {
            "syntax": "not_available",
            "message": "No Python code block was supplied to check.",
        }

    try:
        ast.parse(code)

        return {
            "syntax": "valid",
            "message": "The proposed code passed Python syntax parsing only.",
        }

    except SyntaxError as exc:
        return {
            "syntax": "invalid",
            "message": (
                f"Python syntax parsing failed on line {exc.lineno}: "
                f"{exc.msg}"
            ),
        }


def _model_says_no_fix(text):
    """Avoid treating explicit no-fix responses as actionable corrections."""
    normalized = (text or "").strip().lower()

    if not normalized:
        return True

    no_fix_phrases = (
        "none",
        "no correction",
        "no fix",
        "not enough evidence",
        "unable to determine",
        "not applicable",
        "cannot determine",
        "insufficient evidence",
    )

    return any(
        normalized.startswith(phrase)
        for phrase in no_fix_phrases
    )


# ---------------------------------------------------------------------
# 5. Main detection, retrieval, diagnosis, and correction pipeline
# ---------------------------------------------------------------------

def analyze_failure(code, error_message=""):
    """
    Analyze supplied PyTorch code and error text.

    The function does not execute the submitted code or the suggested fix.
    """
    code = (code or "").strip()
    error_message = (error_message or "").strip()

    if not code:
        return abstain("Please provide the PyTorch code to analyze.")

    findings = detect_known_patterns(code, error_message)

    # Without an error report or a recognizable heuristic, do not ask the
    # model to invent a failure.
    if not error_message and not findings:
        return abstain(
            "No recognized failure signal was found. This does not prove "
            "the code is correct. Provide the exact error message or describe "
            "the unexpected behavior.",
            findings=findings,
        )

    question = (
        "Diagnose this reported PyTorch problem using the supplied code, "
        "error message, and retrieved documentation.\n\n"
        f"CODE:\n{code}\n\n"
        f"ERROR MESSAGE:\n{error_message or 'Not provided'}"
    )

    sources = []
    rewritten_query = None

    try:
        retrieval = run_retrieval_methods(question)

        if not isinstance(retrieval, dict):
            return abstain(
                "The retrieval system returned an unexpected result format.",
                findings=findings,
            )

        chunks = retrieval.get("combined", [])
        rewritten_query = retrieval.get("rewritten_query")

        if not isinstance(chunks, (list, tuple)):
            return abstain(
                "The retrieval system returned chunks in an unexpected format.",
                findings=findings,
                rewritten_query=rewritten_query,
            )

        sources = get_sources(chunks)

        if not chunks:
            return abstain(
                "No documentation chunks were retrieved. A grounded diagnosis "
                "cannot be provided.",
                findings=findings,
                sources=sources,
                rewritten_query=rewritten_query,
            )

        context_parts = []

        for index, chunk in enumerate(chunks, start=1):
            text = get_chunk_text(chunk)

            if not text:
                continue

            source = (
                chunk.get("source", "unknown")
                if isinstance(chunk, dict)
                else "unknown"
            )

            context_parts.append(
                f"[Document {index}; source: {source}]\n{text}"
            )

        if not context_parts:
            return abstain(
                "Retrieved chunks did not contain readable document text.",
                findings=findings,
                sources=sources,
                rewritten_query=rewritten_query,
            )

        context = "\n\n".join(context_parts)

        prompt = f"""
You are a conservative PyTorch debugging assistant. Investigate a reported
problem; do not invent a failure or claim that code was executed.

USER CODE:
{code}

USER ERROR:
{error_message or "Not supplied"}

STATIC DETECTION FINDINGS:
{findings}

RETRIEVED PYTORCH DOCUMENTATION:
{context}

REQUIREMENTS:
- Treat code-pattern findings as clues, not proof.
- Treat an explicit error message as evidence, but verify that it fits the code.
- Ground claims in the supplied code, error, and retrieved documentation.
- Separate observed evidence from hypotheses.
- Do not invent tensor shapes, values, execution results, or error messages.
- If evidence is insufficient, say what information is missing.
- If justified, suggest the smallest correction that addresses the likely cause.
- Explain why the correction addresses the cause and mention any behavior change.
- Do not recommend requires_grad=True blindly; identify which tensor needs gradients.
- Do not recommend retain_graph=True blindly; explain when it is necessary.
- Do not claim the correction was run, tested, or verified.
- If no correction is justified, write "None" under Suggested correction.
- Do not reproduce the whole program unless a complete replacement is necessary.
- If providing code, put the corrected Python code in a ```python code block.

Return exactly these labelled sections:

Assessment:
Evidence:
Likely cause:
Suggested correction:
Limitations:
"""

        response = requests.post(
            OLLAMA_URL,
            json={
                "model": LLM_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.0},
            },
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        response_payload = response.json()
        raw = response_payload.get("response", "").strip()

        if not raw:
            return abstain(
                "The language model returned an empty response.",
                findings=findings,
                sources=sources,
                rewritten_query=rewritten_query,
            )

        parsed = parse_model_response(raw)

        assessment = parsed["Assessment"]
        evidence_text = parsed["Evidence"]
        cause = parsed["Likely cause"]
        correction_text = parsed["Suggested correction"]
        limitation_text = parsed["Limitations"]

        # Require a cause and evidence before presenting a diagnosis.
        if not cause or not evidence_text:
            return make_result(
                status="needs_more_evidence",
                diagnosis=(
                    "The model did not provide both a likely cause and "
                    "supporting evidence. No actionable diagnosis is established."
                ),
                evidence=[evidence_text] if evidence_text else [],
                suggested_fix=None,
                explanation=assessment or raw,
                limitations=[
                    limitation_text
                    or "The response did not meet the required evidence format.",
                    "No correction has been executed or verified.",
                ],
                findings=findings,
                sources=sources,
                rewritten_query=rewritten_query,
            )

        has_fix = not _model_says_no_fix(correction_text)

        proposed_code = (
            extract_python_code(correction_text)
            if has_fix
            else None
        )

        validation = syntax_check(proposed_code)

        limitations = [
            limitation_text
            or "The model supplied no explicit limitations.",
            (
                "Syntax parsing checks Python grammar only; it does not prove "
                "that the correction is logically or semantically correct."
            ),
            (
                "The supplied code was not executed. Runtime behavior, tensor "
                "shapes, device compatibility, and intended behavior remain "
                "unverified."
            ),
        ]

        return make_result(
            status="potential_failure",
            diagnosis=cause,
            evidence=[evidence_text],
            suggested_fix=(
                {
                    "text": correction_text,
                    "code": proposed_code,
                    "syntax_check": validation,
                    "code_available": proposed_code is not None,
                }
                if has_fix
                else None
            ),
            explanation=assessment,
            limitations=limitations,
            findings=findings,
            sources=sources,
            rewritten_query=rewritten_query,
        )

    except requests.Timeout:
        return abstain(
            "The local language model timed out. No diagnosis was verified.",
            findings=findings,
            sources=sources,
            rewritten_query=rewritten_query,
        )

    except requests.RequestException:
        return abstain(
            "The local language model could not be reached. Check that Ollama "
            "is running and the configured model is available.",
            findings=findings,
            sources=sources,
            rewritten_query=rewritten_query,
        )

    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        return abstain(
            "The analyzer encountered an unexpected retrieval or response "
            f"format ({type(exc).__name__}). No correction has been verified.",
            findings=findings,
            sources=sources,
            rewritten_query=rewritten_query,
        )

    except Exception as exc:
        # Keep unexpected integration errors from crashing the Debug page.
        return abstain(
            "The analyzer encountered an unexpected internal error "
            f"({type(exc).__name__}). Check the application logs for details.",
            findings=findings,
            sources=sources,
            rewritten_query=rewritten_query,
        )


# ---------------------------------------------------------------------
# 6. Command-line entry point
# ---------------------------------------------------------------------

if __name__ == "__main__":
    print("PyTorch Failure Analyzer")
    print("-----------------------")

    code_input = input("Enter PyTorch code: ").strip()
    error_input = input("Enter error message (optional): ").strip()

    result = analyze_failure(code_input, error_input)

    print("\nStatus:", result["status"])
    print("\nDiagnosis:", result["diagnosis"])
    print("\nEvidence:", result["evidence"])
    print("\nExplanation:", result["explanation"])
    print("\nSuggested fix:", result["suggested_fix"])
    print("\nVerification:", result["verification_status"])
    print("\nStatic findings:", result["static_findings"])
    print("\nSources:", result["sources"])
    print("\nLimitations:", result["limitations"])