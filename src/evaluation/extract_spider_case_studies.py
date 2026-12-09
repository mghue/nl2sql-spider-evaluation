import json
import os
from collections import Counter

REGIME = "few"
OUTPUT_DIR = "output"

FILE_MAP = {
    "NT+None": f"result_spider_non-thinking_{REGIME}_none_validity_detailed.json",
    "NT+Outlines": f"result_spider_non-thinking_{REGIME}_outlines_validity_detailed.json",
    "NT+XGrammar": f"result_spider_non-thinking_{REGIME}_xgrammar_validity_detailed.json",
    "T+None": f"result_spider_thinking_{REGIME}_none_validity_detailed.json",
    "T+Outlines": f"result_spider_thinking_{REGIME}_outlines_validity_detailed.json",
    "T+XGrammar": f"result_spider_thinking_{REGIME}_xgrammar_validity_detailed.json",
}

PAIRS = [
    ("NT+None", "NT+Outlines"),
    ("NT+None", "NT+XGrammar"),
    ("T+None", "T+Outlines"),
    ("T+None", "T+XGrammar"),
]

def load_rows(label):
    path = os.path.join(OUTPUT_DIR, FILE_MAP[label])
    with open(path, "r", encoding="utf-8") as f:
        rows = json.load(f)
    return {row["instance_id"]: row for row in rows if row.get("instance_id") is not None}

def short(text, n=220):
    text = (text or "").replace("\n", " ").strip()
    return text if len(text) <= n else text[:n] + " ..."

def priority(row):
    order = {
        "empty_output": 0,
        "overgeneration": 1,
        "syntax_error": 2,
        "schema_error": 3,
        "other_runtime_error": 4,
        "valid": 5,
    }
    return order.get(row.get("error_category", "other_runtime_error"), 99)

def main():
    loaded = {label: load_rows(label) for label in FILE_MAP}

    report_lines = []
    report_lines.append("SPIDER CASE STUDY REPORT")
    report_lines.append("=" * 80)
    report_lines.append("")

    for base_label, comp_label in PAIRS:
        base = loaded[base_label]
        comp = loaded[comp_label]
        common_ids = sorted(set(base) & set(comp))

        regressions = []
        improvements = []
        comp_invalid_counter = Counter()
        transition_counter = Counter()

        for iid in common_ids:
            b = base[iid]
            c = comp[iid]

            transition_counter[(b["error_category"], c["error_category"])] += 1

            if b["valid_sql"] and not c["valid_sql"]:
                regressions.append({
                    "instance_id": iid,
                    "question": b.get("question"),
                    "base_sql": b.get("predicted_sql"),
                    "comp_sql": c.get("predicted_sql"),
                    "comp_error_category": c.get("error_category"),
                    "comp_error_message": c.get("error_message"),
                })
                comp_invalid_counter[c.get("error_category")] += 1

            if (
                not b["valid_sql"]
                and b.get("error_family") == "syntax_invalid"
                and c["valid_sql"]
            ):
                improvements.append({
                    "instance_id": iid,
                    "question": b.get("question"),
                    "base_sql": b.get("predicted_sql"),
                    "base_error_category": b.get("error_category"),
                    "base_error_message": b.get("error_message"),
                    "comp_sql": c.get("predicted_sql"),
                })

        regressions.sort(key=lambda x: (
            {"empty_output": 0, "overgeneration": 1, "syntax_error": 2, "schema_error": 3}.get(x["comp_error_category"], 9),
            x["instance_id"]
        ))

        report_lines.append(f"{base_label}  ->  {comp_label}")
        report_lines.append("-" * 80)
        report_lines.append(f"Regression cases (base valid, comparison invalid): {len(regressions)}")
        report_lines.append(f"Improvement cases (base syntax-invalid, comparison valid): {len(improvements)}")
        report_lines.append("Regression breakdown by comparison error category:")
        for k, v in comp_invalid_counter.most_common():
            report_lines.append(f"  {k}: {v}")
        report_lines.append("")

        report_lines.append("Top 3 regression examples")
        for ex in regressions[:3]:
            report_lines.append(f"  instance_id: {ex['instance_id']}")
            report_lines.append(f"  question: {short(ex['question'], 180)}")
            report_lines.append(f"  base_sql ({base_label}): {short(ex['base_sql'])}")
            report_lines.append(f"  comp_sql ({comp_label}): {short(ex['comp_sql'])}")
            report_lines.append(f"  comp_error_category: {ex['comp_error_category']}")
            report_lines.append(f"  comp_error_message: {short(ex['comp_error_message'], 180)}")
            report_lines.append("")

        report_lines.append("Top 3 improvement examples")
        for ex in improvements[:3]:
            report_lines.append(f"  instance_id: {ex['instance_id']}")
            report_lines.append(f"  question: {short(ex['question'], 180)}")
            report_lines.append(f"  base_sql ({base_label}): {short(ex['base_sql'])}")
            report_lines.append(f"  base_error_category: {ex['base_error_category']}")
            report_lines.append(f"  base_error_message: {short(ex['base_error_message'], 180)}")
            report_lines.append(f"  comp_sql ({comp_label}): {short(ex['comp_sql'])}")
            report_lines.append("")

        report_lines.append("")

    save_path = os.path.join(OUTPUT_DIR, f"spider_{REGIME}_case_study_report.txt")
    with open(save_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    print(f"Saved report to: {save_path}")

if __name__ == "__main__":
    main()