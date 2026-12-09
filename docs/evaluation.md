# Offline evaluation (v0.5)

The dataset is a JSON array of records with unique id, grader and expected fields. The outputs file is a JSON array of id and actual (text). Supported deterministic graders are exact, contains (case-sensitive nonempty substring), and json_equal (canonical JSON equality, with strict distinction between Boolean and number). Missing outputs score zero; unknown and duplicate IDs are rejected. No model is invoked and no LLM judge is implied.

    traceweaver-eval examples/eval-dataset.json examples/eval-baseline.json --label baseline --output baseline.json
    traceweaver-eval examples/eval-dataset.json examples/eval-candidate.json --label candidate --output candidate.json

Pass --require-all to return exit 1 on any failed or missing case (invalid inputs exit 2). A report contains scores and a SHA-256 fingerprint of the canonical grading contract, independent of case ordering. It omits expected and actual text but contains case IDs and the label; the hash is not anonymization. Evaluation files are local and may contain sensitive content. The engine limits input documents to 10 MiB, 10,000 records and 65,536 characters per text output. These simple task-specific graders do not measure factuality, reasoning quality or general safety.
