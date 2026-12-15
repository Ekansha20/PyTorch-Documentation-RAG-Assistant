
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from failure_analyzer import analyze_failure, detect_known_patterns


TESTS = [
    {
        "name": "Missing gradient tracking",
        "code": (
            "import torch; x = torch.tensor(3.0); "
            "y = x * 2; y.backward(); print(x.grad)"
        ),
        "error": (
            "RuntimeError: element 0 of tensors does not require grad"
        ),
        "expect_static_finding": True,
        "expected_term": "requires_grad",
    },
    {
        "name": "Gradient tracking enabled",
        "code": (
            "import torch; x = torch.tensor(3.0, requires_grad=True); "
            "y = x * 2; y.backward(); print(x.grad)"
        ),
        "error": "",
        "expect_static_finding": False,
        "expected_term": "gradient",
    },
    {
        "name": "Tensor concatenation shape issue",
        "code": (
            "import torch; a = torch.ones(2, 3); "
            "b = torch.ones(2, 4); "
            "c = torch.cat((a, b), dim=0)"
        ),
        "error": (
            "RuntimeError: Sizes of tensors must match except in "
            "dimension 0"
        ),
        "expect_static_finding": True,
        "expected_term": "shape",
    },
]


def main():
    report = []

    for number, test in enumerate(TESTS, start=1):
        print("\n" + "=" * 60)
        print(f"Test {number}: {test['name']}")

        findings = detect_known_patterns(test["code"])
        static_pass = (
            bool(findings) == test["expect_static_finding"]
        )
        print(f"Static check: {'PASS' if static_pass else 'FAIL'}")

        for finding in findings:
            print("-", finding["message"])

        try:
            result = analyze_failure(test["code"], test["error"])
            answer = result["analysis"]

            print("\nDetection status:", result["status"])
            print("\nAnalysis:\n", answer)

            # This is only a keyword indicator, not a correctness score.
            indicator_pass = (
                test["expected_term"].lower() in answer.lower()
            )
            print(
                "\nKeyword indicator:",
                "PASS" if indicator_pass else "REVIEW"
            )

            print("\nSources:", result["sources"])

            report.append({
                "test": test["name"],
                "static_check_pass": static_pass,
                "status": result["status"],
                "keyword_indicator_pass": indicator_pass,
                "analysis": answer,
                "sources": result["sources"]
            })

        except Exception as exc:
            print("TEST ERROR:", exc)
            report.append({
                "test": test["name"],
                "error": str(exc)
            })

    output_file = PROJECT_ROOT / "evaluation" / "detection_results.json"
    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("Saved test report to:", output_file)
    print(
        "Review the actual diagnoses manually. Passing static checks "
        "or keyword indicators does not establish diagnostic accuracy."
    )


if __name__ == "__main__":
    main()
