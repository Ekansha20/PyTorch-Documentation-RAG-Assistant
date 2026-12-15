from functools import lru_cache

import requests

from improved_retrieval import retrieve_documents


# ============================================================
# CONFIGURATION
# ============================================================

OLLAMA_URL = "http://localhost:11434/api/generate"
LLM_MODEL = "llama3.2:3b"

REQUEST_TIMEOUT = 180

TOP_K = 3


# ============================================================
# OLLAMA GENERATION
# ============================================================

def _ask_ollama(prompt):
    """
    Send a prompt to the local Ollama model.

    Raises an informative exception if the request fails.
    """

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": LLM_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.2,
                },
            },
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        payload = response.json()

        answer = payload.get(
            "response", ""
        ).strip()

        if not answer:
            raise RuntimeError(
                "Ollama returned an empty response."
            )

        return answer

    except requests.Timeout as exc:
        raise RuntimeError(
            "Ollama timed out. Check whether the model is running "
            "and whether your computer has enough resources."
        ) from exc

    except requests.ConnectionError as exc:
        raise RuntimeError(
            "Could not connect to Ollama at "
            f"{OLLAMA_URL}. Start Ollama and verify that "
            f"the model '{LLM_MODEL}' is available."
        ) from exc

    except requests.HTTPError as exc:
        raise RuntimeError(
            f"Ollama returned an HTTP error: {exc}"
        ) from exc

    except ValueError as exc:
        raise RuntimeError(
            "Ollama returned an invalid JSON response."
        ) from exc


# ============================================================
# SOURCE RETRIEVAL
# ============================================================

def retrieve_context(question, top_k=TOP_K):
    """
    Retrieve documentation through the improved retrieval pipeline.

    Returns:
        context: formatted documentation context
        sources: list of source metadata dictionaries
    """

    question = (question or "").strip()

    if not question:
        return "", []

    documents = retrieve_documents(
        question,
        top_k=top_k,
    )

    context_parts = []
    sources = []

    for index, document in enumerate(documents, start=1):

        text = (
            document.get("text", "")
            if isinstance(document, dict)
            else ""
        )

        if not text.strip():
            continue

        source_name = document.get(
            "source", "Unknown"
        )

        chunk_id = document.get(
            "chunk_id", "Unknown"
        )

        source_item = {
            "source": source_name,
            "chunk_id": chunk_id,
        }

        if document.get("distance") is not None:
            source_item["distance"] = document["distance"]

        if document.get("rerank_score") is not None:
            source_item["rerank_score"] = document["rerank_score"]

        sources.append(source_item)

        context_parts.append(
            f"DOCUMENT {index}\n"
            f"Source: {source_name}\n"
            f"Chunk: {chunk_id}\n"
            f"Content:\n{text}"
        )

    context = "\n\n---\n\n".join(context_parts)

    return context, sources


# ============================================================
# NORMAL CHAT
# ============================================================

def generate_answer(question):
    """
    Answer a PyTorch documentation question.

    Returns:
        answer: generated response string
        sources: list of retrieved source metadata
    """

    question = (question or "").strip()

    if not question:
        raise ValueError(
            "Please enter a question."
        )

    context, sources = retrieve_context(question)

    if context:
        documentation_context = context

        evidence_instruction = """
Use the retrieved documentation when it directly supports the answer.

Do not claim that the documentation says something it does not say.
If the retrieved passages are insufficient, clearly acknowledge
the limitation and distinguish general PyTorch knowledge from
information established by the retrieved passages.
"""

    else:
        documentation_context = (
            "No documentation chunks were retrieved."
        )

        evidence_instruction = """
No documentation passages were retrieved.

You may provide a general PyTorch explanation if you know the answer,
but explicitly state that it was not verified against retrieved
project documentation. Do not invent documentation citations.
"""

    prompt = f"""
You are the conversational assistant for PyTorch Knowledge Studio.

Your purpose is to explain PyTorch clearly and accurately.

INSTRUCTIONS:
1. Answer the user's actual question.
2. Use concise explanations with examples when helpful.
3. Explain code step by step when requested.
4. Never invent source names or documentation citations.
5. Do not claim to have executed code.
6. Do not invent experimental results.
7. Distinguish retrieved evidence from general knowledge.
8. If the question is ambiguous, explain the ambiguity.

{evidence_instruction}

RETRIEVED PYTORCH DOCUMENTATION:
{documentation_context}

USER QUESTION:
{question}

ANSWER:
"""

    answer = _ask_ollama(prompt)

    return answer, sources


# ============================================================
# DEBUGGING ASSISTANT
# ============================================================

def generate_debug_answer(
    error_text,
    code_text,
    context_text="",
):
    """
    Diagnose a PyTorch issue using the supplied error, code,
    environment details, and retrieved documentation.

    Returns:
        answer: structured debugging response
        sources: list of retrieved source metadata
    """

    error_text = (error_text or "").strip()
    code_text = (code_text or "").strip()
    context_text = (context_text or "").strip()

    if not error_text and not code_text:
        raise ValueError(
            "Provide an error message or code before requesting analysis."
        )

    # Build the retrieval query from actual problem details.
    retrieval_parts = [
        part
        for part in (
            error_text,
            code_text,
            context_text,
        )
        if part
    ]

    retrieval_query = "\n\n".join(retrieval_parts)

    documentation, sources = retrieve_context(
        retrieval_query
    )

    if documentation:
        documentation_context = documentation

        documentation_instruction = """
Use retrieved documentation only when it is relevant to the
specific error or code.

If the documents do not directly support the diagnosis, say so.
Do not force unrelated PyTorch documentation into the answer.
"""

    else:
        documentation_context = (
            "No relevant documentation chunks were retrieved."
        )

        documentation_instruction = """
No documentation chunks were retrieved.

You may reason from the supplied code and error message, but distinguish
your technical inference from documentation-supported conclusions.
If the evidence is insufficient, ask a focused follow-up question.
"""

    prompt = f"""
You are a careful PyTorch debugging assistant.

Analyze the specific problem supplied by the user.
Do not invent an error, traceback, variable value, tensor shape,
environment detail, or execution result.

USER'S ERROR OR TRACEBACK:
{error_text or "Not provided."}

USER'S CODE:
{code_text or "Not provided."}

USER'S ENVIRONMENT AND EXPECTED BEHAVIOR:
{context_text or "Not provided."}

RETRIEVED PYTORCH DOCUMENTATION:
{documentation_context}

RULES:
1. Read the actual error and code before drawing conclusions.
2. Explain the likely cause and connect it to the supplied evidence.
3. Distinguish confirmed facts from hypotheses.
4. Give a minimal corrected code snippet when justified.
5. Explain why the proposed correction should address the problem.
6. If critical information is missing, ask for it.
7. Never claim to have executed or tested the code.
8. Never claim a fix is verified unless actual verification occurred.
9. Do not invent documentation citations.
10. If multiple causes are possible, state the leading possibilities.
11. If the supplied code is incomplete, explain what is missing.

{documentation_instruction}

Use the following response structure:

### Likely cause
State the most likely cause and your confidence in that conclusion.

### Evidence
Identify the relevant error text, code, or documented behavior.

### Explanation
Explain why the issue occurs.

### Suggested fix
Provide corrected code when the available evidence supports it.
Otherwise, explain what additional information is required.

### How to verify
Give steps the user can perform to test the proposed fix.
Do not say that these steps have already been performed.

### Documentation notes
Explain whether the retrieved documentation directly supports
the diagnosis or whether the available evidence is incomplete.

Now analyze the supplied problem.
"""

    answer = _ask_ollama(prompt)

    return answer, sources


# ============================================================
# COMMAND-LINE TEST
# ============================================================

if __name__ == "__main__":

    print("PyTorch Knowledge Studio - Backend Test")
    print("---------------------------------------")

    print("\n1. Normal documentation question")
    print("2. Debugging question")

    choice = input("\nChoose 1 or 2: ").strip()

    try:

        if choice == "1":

            question = input(
                "\nEnter your PyTorch question: "
            ).strip()

            answer, sources = generate_answer(question)

        elif choice == "2":

            error_text = input(
                "\nEnter the error or traceback: "
            ).strip()

            print(
                "\nPaste your code below. "
                "Enter END on a separate line when finished."
            )

            code_lines = []

            while True:
                line = input()

                if line.strip() == "END":
                    break

                code_lines.append(line)

            code_text = "\n".join(code_lines)

            context_text = input(
                "\nEnter environment details (optional): "
            ).strip()

            answer, sources = generate_debug_answer(
                error_text=error_text,
                code_text=code_text,
                context_text=context_text,
            )

        else:
            raise ValueError(
                "Invalid choice. Enter 1 or 2."
            )

        print("\n===== ANSWER =====")
        print(answer)

        print("\n===== SOURCES =====")

        if not sources:
            print("No documentation sources were retrieved.")

        for source in sources:
            print(
                f"- {source['source']} "
                f"| Chunk: {source['chunk_id']}"
            )

    except Exception as exc:
        print(f"\nBackend error: {exc}")