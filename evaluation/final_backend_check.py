
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from improved_retrieval import run_retrieval_methods
from failure_analyzer import analyze_failure

QUESTIONS_FILE = ROOT / "evaluation" / "questions.json"
OUTPUT_FILE = ROOT / "evaluation" / "final_backend_results.json"

METHODS = ["baseline", "query_rewriting", "reranking", "combined"]

FAILURE_TESTS = [
    {
        "name": "Missing gradient tracking",
        "code": (
            "import torch; x = torch.tensor(3.0); "
            "y = x * 2; y.backward(); print(x.grad)"
        ),
        "error": (
            "RuntimeError: element 0 of tensors does not require grad"
        )
    },
    {
        "name": "Gradient tracking enabled",
        "code": (
            "import torch; x = torch.tensor(3.0, requires_grad=True); "
            "y = x * 2; y.backward(); print(x.grad)"
        ),
        "error": ""
    },
    {
        "name": "Tensor concatenation mismatch",
        "code": (
            "import torch; a = torch.ones(2, 3); "
            "b = torch.ones(2, 4); "
            "c = torch.cat((a, b), dim=0)"
        ),
        "error": (
            "RuntimeError: Sizes of tensors must match except in dimension 0"
        )
    }
]


def parse_question(item):
    question = item.get("question") or item.get("query")
    expected = (
        item.get("expected_source")
        or item.get("expected")
        or item.get("source")
    )
    if not question or not expected:
        raise ValueError(f"Unexpected question format: {item}")
    if isinstance(expected, str):
        expected = [expected]
    return question, expected


def main():
    with open(QUESTIONS_FILE, encoding="utf-8") as file:
        questions = json.load(file)

    if isinstance(questions, dict):
        questions = questions.get("questions", [])

    retrieval_counts = {
        method: {"correct": 0, "total": 0}
        for method in METHODS
    }
    retrieval_details = []

    print("\n========== RETRIEVAL EVALUATION ==========")

    for index, item in enumerate(questions, start=1):
        question, expected_sources = parse_question(item)
        print(f"\nQ{index}/{len(questions)}: {question}")

        result = run_retrieval_methods(question)
        detail = {
            "question": question,
            "expected_sources": expected_sources,
            "rewritten_query": result["rewritten_query"],
            "methods": {}
        }

        for method in METHODS:
            retrieved = [
                chunk["source"] for chunk in result[method]
            ]
            passed = any(
                expected in retrieved for expected in expected_sources
            )

            retrieval_counts[method]["total"] += 1
            retrieval_counts[method]["correct"] += int(passed)

            detail["methods"][method] = {
                "sources": retrieved,
                "pass": passed
            }
            print(
                f"  {method}: {'PASS' if passed else 'FAIL'} "
                f"{retrieved}"
            )

        retrieval_details.append(detail)

    retrieval_summary = {}
    print("\n========== RETRIEVAL SUMMARY ==========")

    for method, values in retrieval_counts.items():
        total = values["total"]
        correct = values["correct"]
        accuracy = 100 * correct / total if total else 0
        retrieval_summary[method] = {
            "correct": correct,
            "total": total,
            "top_3_accuracy_percent": round(accuracy, 2)
        }
        print(f"{method}: {correct}/{total} = {accuracy:.2f}%")

    print("\n========== INTEGRATED FAILURE ANALYSIS ==========")
    failure_results = []

    for test in FAILURE_TESTS:
        print(f"\nTest: {test['name']}")
        try:
            result = analyze_failure(test["code"], test["error"])
            print("Status:", result["status"])
            print(result["analysis"])
            print("Sources:", result["sources"])

            failure_results.append({
                "test": test["name"],
                "status": result["status"],
                "analysis": result["analysis"],
                "sources": result["sources"],
                "static_findings": result["static_findings"],
                "rewritten_query": result["rewritten_query"]
            })
        except Exception as exc:
            print("ERROR:", exc)
            failure_results.append({
                "test": test["name"],
                "error": str(exc)
            })

    report = {
        "retrieval_summary": retrieval_summary,
        "retrieval_details": retrieval_details,
        "failure_analysis": failure_results,
        "limitations": [
            "Only eight retrieval questions were evaluated.",
            "Source-level Top-3 accuracy does not measure answer correctness.",
            "The CrossEncoder is pretrained, not fine-tuned.",
            "Suggested fixes were not automatically executed or verified."
        ]
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\n========== FINAL RUN COMPLETE ==========")
    print("Saved results to:", OUTPUT_FILE)
    print("Review the diagnoses and fixes manually before claiming correctness.")


if __name__ == "__main__":
    main()
