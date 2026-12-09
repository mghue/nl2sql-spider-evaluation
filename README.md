# Spider evaluation for constrained NL2SQL decoding

This snapshot contains the Spider SQL validity analysis scripts, detailed results, and summaries from the [Constrained Decoding for NL2SQL team project](https://github.com/lucasjeongsikpark/Constrained-Decoding-for-NL2SQL).

Run `python3 src/evaluation/extract_spider_case_studies.py` from the repository root to reproduce the few-shot case study report. The plotting script requires Matplotlib. To rerun validity analysis from raw predictions, follow the team project setup and provide the Spider test databases and raw results in the paths defined in `src/evaluation/analyze_spider_valid_sql.py`.
