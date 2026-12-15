
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from improved_retrieval import run_retrieval_methods

QUESTIONS_FILE = PROJECT_ROOT / "evaluation" / "questions.json"
OUTPUT_FILE = (
    PROJECT_ROOT / "evaluation" / "comparison_results.json"
)

METHODS = [
    "baseline",
    "query_rewriting",
    "reranking",
    "combined"
]


def get_question(item):
    question = item.get("question") or item.get("query")
    expected = (
        item.get("expected_source")
        or item.get("expected")
        or item.get("source")
    )

    if not question or not expected:
        raise ValueError(
            "Could not find question and expected source fields. "
            f"Found this item: {item}"
        )

    # Handle an expected source represented as a list.
    if isinstance(expected, str):
        expected = [expected]

    return question, expected


def main():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as file:
        questions = json.load(file)

    # Support either a list or a {"questions": [...]} structure.
    if isinstance(questions, dict):
        questions = questions.get("questions", [])

    totals = {
        method: {"correct": 0, "total": 0}
        for method in METHODS
    }
    details = []

    for index, item in enumerate(questions, start=1):
        question, expected_sources = get_question(item)

        print("\n" + "=" * 65)
        print(f"Question {index}/{len(questions)}: {question}")
        print("Expected source(s):", expected_sources)

        output = run_retrieval_methods(question)
        row = {
            "question": question,
            "expected_sources": expected_sources,
            "rewritten_query": output["rewritten_query"],
            "methods": {}
        }

        for method in METHODS:
            retrieved = [
                result["source"] for result in output[method]
            ]
            passed = any(
                source in retrieved for source in expected_sources
            )

            totals[method]["total"] += 1
            totals[method]["correct"] += int(passed)

            row["methods"][method] = {
                "retrieved_sources": retrieved,
                "top_3_pass": passed
            }

            print(
                f"{method:16s}: "
                f"{'PASS' if passed else 'FAIL'} | {retrieved}"
            )

        details.append(row)

    summary = {}
    print("\n\n========== FINAL COMPARISON ==========")

    for method in METHODS:
        correct = totals[method]["correct"]
        total = totals[method]["total"]
        accuracy = 100 * correct / total if total else 0.0

        summary[method] = {
            "correct": correct,
            "total": total,
            "top_3_accuracy_percent": round(accuracy, 2)
        }

        print(f"{method:16s}: {correct}/{total} = {accuracy:.2f}%")

    report = {
        "metric": (
            "Top-3 source accuracy: expected source appears among "
            "the three retrieved chunks."
        ),
        "summary": summary,
        "details": details
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\nDetailed results saved to:")
    print(OUTPUT_FILE)
    print("\nReview the per-question results, not just the percentages.")


if __name__ == "__main__":
    main()
