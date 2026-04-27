import os, json
from datetime import datetime

# Helpers
BASE_LOG_DIR = "all_contexts"

def _ensure_dir(qpair_id: str | int) -> str:
    """Create and return the log folder for a given qpair_id."""
    path = os.path.join(BASE_LOG_DIR, str(qpair_id))
    os.makedirs(path, exist_ok=True)
    return path

def _fmt_context(context: list[dict]) -> str:
    """Format a list of {role, content} messages into readable Markdown."""
    lines = []
    for i, msg in enumerate(context):
        role = msg.get("role", "unknown").upper()
        content = msg.get("content", "")
        lines.append(f"### Message {i+1} — `{role}`\n")
        lines.append(f"```\n{content}\n```\n")
    return "\n".join(lines)

def _timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def _truncate_df_str(df, max_rows: int = 20) -> str:
    """Return a string representation of a DataFrame, truncated to max_rows."""
    if df is None:
        return "(None — query failed or returned nothing)"
    if len(df) == 0:
        return "(Empty DataFrame)"
    if len(df) > max_rows:
        return (
            df.head(max_rows).to_string(index=False)
            + f"\n... truncated ({len(df)} total rows, showing first {max_rows})"
        )
    return df.to_string(index=False)

def _fmt_token_usage(token_usage: dict | None, header: str = "Token Usage") -> str:
    """Format a token-usage dict into a Markdown section.

    Handles both a flat dict  {"input_tokens": 120, ...}
    and a None (returns empty string).
    """
    if not token_usage:
        return ""

    lines = [f"## {header}\n"]
    lines.append("| Metric | Count |")
    lines.append("|--------|------:|")

    display_keys = [
        ("calls",                  "LLM Calls"),
        ("input_tokens",           "Input Tokens"),
        ("output_tokens",          "Output Tokens"),
        ("cache_read_tokens",      "Cache Read Tokens"),
        ("cache_creation_tokens",  "Cache Creation Tokens"),
        ("total_tokens",           "**Total Tokens**"),
    ]
    for key, label in display_keys:
        val = token_usage.get(key)
        if val is not None:
            lines.append(f"| {label} | `{val:,}` |")

    lines.append("")
    return "\n".join(lines)

# Step 0 Rubric
def log_step0_rubric(
    qpair_id,
    hw_num,
    question_number,
    use_llm_rubric: bool,
    rubric_text: str,
    context: list[dict] | None = None,
    llm_response: object | None = None,
    token_usage: dict | None = None,
):
    folder = _ensure_dir(qpair_id)
    filepath = os.path.join(folder, "step2_rubric.md")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# Step 2 — Rubric Generation\n\n")
        f.write(f"- **Timestamp:** {_timestamp()}\n")
        f.write(f"- **qpair_id:** `{qpair_id}`\n")
        f.write(f"- **hw_num:** `{hw_num}` | **question_number:** `{question_number}`\n")
        f.write(f"- **use_llm_rubric:** `{use_llm_rubric}`\n\n")

        if use_llm_rubric and context is not None:
            f.write("## LLM Context (Prompt)\n\n")
            f.write(_fmt_context(context))
            f.write("\n")

            f.write("## LLM Response\n\n")
            if llm_response is not None:
                f.write(f"```json\n{llm_response.model_dump_json(indent=2)}\n```\n\n")
            else:
                f.write("*(No response object)*\n\n")

        f.write("## Final Rubric\n\n")
        f.write(f"```\n{rubric_text}\n```\n\n")

        f.write(_fmt_token_usage(token_usage))

# Step 2 Relevant Data
def log_step2_relevant_data(
    qpair_id,
    hw_num,
    question_number,
    # query outputs
    sq_output_df,
    ppq_output_df,
    max_out: int,
    sq_included: bool,
    ppq_included: bool,
    correct_queries_list: list[str],
    db_snippet_context: list[dict],
    db_snippet_llm_result: object,
    db_snippet_outputs: list,
    token_usage: dict | None = None,
):
    folder = _ensure_dir(qpair_id)
    filepath = os.path.join(folder, "step3_relevant_data.md")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# Step 3 — Relevant Data Retrieval\n\n")
        f.write(f"- **Timestamp:** {_timestamp()}\n")
        f.write(f"- **qpair_id:** `{qpair_id}`\n")
        f.write(f"- **hw_num:** `{hw_num}` | **question_number:** `{question_number}`\n")
        f.write(f"- **max_out:** `{max_out}`\n\n")

        # Query Outputs
        f.write("---\n## 1. Query Outputs\n\n")

        sq_len = len(sq_output_df) if sq_output_df is not None else None
        ppq_len = len(ppq_output_df) if ppq_output_df is not None else None

        f.write(f"| Query | Output Length | Included? |\n")
        f.write(f"|-------|-------------|-----------|\n")
        f.write(f"| Student Query (sq) | `{sq_len}` | `{sq_included}` |\n")
        f.write(f"| Professor Query (ppq) | `{ppq_len}` | `{ppq_included}` |\n\n")

        if sq_output_df is not None:
            f.write("### Student Query Output (truncated)\n\n")
            f.write(f"```\n{_truncate_df_str(sq_output_df)}\n```\n\n")
        else:
            f.write("### Student Query Output\n\n*(Query returned None)*\n\n")

        if ppq_output_df is not None:
            f.write("### Professor Query Output (truncated)\n\n")
            f.write(f"```\n{_truncate_df_str(ppq_output_df)}\n```\n\n")
        else:
            f.write("### Professor Query Output\n\n*(Query returned None)*\n\n")

        # Correct Queries
        f.write("---\n## 2. Retrieved Correct Queries\n\n")
        if correct_queries_list:
            for i, q in enumerate(correct_queries_list, 1):
                f.write(f"{i}. ```sql\n   {q}\n   ```\n")
        else:
            f.write("*(No correct queries retrieved — c=0 or none found)*\n")
        f.write("\n")

        # Database Snippets
        f.write("---\n## 3. Database Snippets\n\n")

        f.write("### LLM Context (Prompt)\n\n")
        f.write(_fmt_context(db_snippet_context))
        f.write("\n")

        f.write("### LLM Response (Generated Queries)\n\n")
        if db_snippet_llm_result is not None:
            f.write(f"```json\n{db_snippet_llm_result.model_dump_json(indent=2)}\n```\n\n")
        else:
            f.write("*(No response)*\n\n")

        f.write("### Database Snippet Query Outputs\n\n")
        if db_snippet_outputs:
            for i, (query, df_out, is_included) in enumerate(db_snippet_outputs, 1):
                f.write(f"#### Snippet Query {i} (Is Included: {is_included})\n\n")
                f.write(f"```sql\n{query}\n```\n\n")
                f.write(f"```\n{_truncate_df_str(df_out)}\n```\n\n")
        else:
            f.write("*(No snippet outputs)*\n")

        f.write("\n")
        f.write(_fmt_token_usage(token_usage))

# Step 3 Keywords / Prepare Context
def log_step3_keywords(
    qpair_id,
    hw_num,
    question_number,
    keyword_extraction_context: list[dict],
    keyword_extraction_result: object,
    keyword_equiv_calls: list[tuple],
    final_keyword_dict: dict,
    token_usage: dict | None = None,
):
    folder = _ensure_dir(qpair_id)

    md_path = os.path.join(folder, "step5_keywords.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# Step 5 — Keyword Extraction & Equivalences\n\n")
        f.write(f"- **Timestamp:** {_timestamp()}\n")
        f.write(f"- **qpair_id:** `{qpair_id}`\n")
        f.write(f"- **hw_num:** `{hw_num}` | **question_number:** `{question_number}`\n\n")

        # Call 1
        f.write("---\n## LLM Call 1 — Keyword Extraction from PPQ\n\n")
        f.write("### Context\n\n")
        f.write(_fmt_context(keyword_extraction_context))
        f.write("\n### Response\n\n")
        if keyword_extraction_result is not None:
            f.write(f"```json\n{keyword_extraction_result.model_dump_json(indent=2)}\n```\n\n")
        else:
            f.write("*(No response)*\n\n")

        # Call 2 (per keyword)
        f.write("---\n## LLM Call 2 — Keyword Logical Equivalences\n\n")
        if keyword_equiv_calls:
            for i, (keyword, ctx, res) in enumerate(keyword_equiv_calls, 1):
                f.write(f"### Keyword {i}: `{keyword}`\n\n")
                f.write("#### Context\n\n")
                f.write(_fmt_context(ctx))
                f.write("\n#### Response\n\n")
                if res is not None:
                    f.write(f"```json\n{res.model_dump_json(indent=2)}\n```\n\n")
                else:
                    f.write("*(Loaded from cache — no new LLM call)*\n\n")
        else:
            f.write("*(No equivalence calls made)*\n\n")

        # Summary
        f.write("---\n## Final keyword_dict for this qpair_id\n\n")
        f.write(f"**Total keywords:** {len(final_keyword_dict)}\n\n")
        for kw, explanations in final_keyword_dict.items():
            f.write(f"- **{kw}**: {explanations}\n")

        f.write("\n")
        f.write(_fmt_token_usage(token_usage))

    json_path = os.path.join(folder, "step5_keyword_dict.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(final_keyword_dict, f, indent=2)


# Step 4 Grading
def log_step4_grading(
    qpair_id,
    hw_num,
    question_number,
    maj_vote: int,
    meta_judge_context:list,
    is_reval: bool,
    iteration_logs: list[tuple],
    picked_index: int,
    final_grade: float,
    final_explanation: str,
    token_usage: dict | None = None,
):
    folder = _ensure_dir(qpair_id)
    filepath = os.path.join(folder, "step6_grading.md")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# Step 6 (+7) — Grading\n\n")
        f.write(f"- **Timestamp:** {_timestamp()}\n")
        f.write(f"- **qpair_id:** `{qpair_id}`\n")
        f.write(f"- **hw_num:** `{hw_num}` | **question_number:** `{question_number}`\n")
        f.write(f"- **maj_vote (iterations):** `{maj_vote}`\n")
        f.write(f"- **is_reval:** `{is_reval}`\n")
        f.write(f"- **Picked iteration index:** `{picked_index}`\n")
        f.write(f"- **Final grade:** `{final_grade}`\n\n")

        if final_explanation:
            f.write(f"## Final Explanation\n\n{final_explanation}\n\n")

        for iter_idx, full_context, result_obj in iteration_logs:
            f.write(f"---\n## Iteration {iter_idx + 1} / {maj_vote}")
            if iter_idx == picked_index:
                f.write("  ✅ **PICKED**")
            f.write("\n\n")

            f.write("### Full Context (including re-evaluation if applicable)\n\n")
            f.write(_fmt_context(full_context))
            f.write("\n")

            f.write("### Final Result for this Iteration\n\n")
            if result_obj is not None:
                f.write(f"```json\n{result_obj.model_dump_json(indent=2)}\n```\n\n")
            else:
                f.write("*(No result)*\n\n")
            
        if len(meta_judge_context) > 0:
            f.write("### Meta-Judge Context for this Iteration\n\n")
            f.write(_fmt_context(meta_judge_context))
            f.write("\n")

        f.write(_fmt_token_usage(token_usage))

    # Also dump structured JSON for programmatic access
    json_path = os.path.join(folder, "step6_grading_results.json")
    results_data = {
        "qpair_id": qpair_id,
        "hw_num": hw_num,
        "question_number": question_number,
        "maj_vote": maj_vote,
        "is_reval": is_reval,
        "picked_index": picked_index,
        "final_grade": final_grade,
        "final_explanation": final_explanation,
        "token_usage": token_usage,
        "iterations": [],
    }
    for iter_idx, full_context, result_obj in iteration_logs:
        results_data["iterations"].append({
            "iteration": iter_idx,
            "is_picked": iter_idx == picked_index,
            "context": full_context,
            "result": json.loads(result_obj.model_dump_json()) if result_obj else None,
        })
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results_data, f, indent=2)

# Step 5 Feedback
def log_step5_feedback(
    qpair_id,
    hw_num,
    question_number,
    context: list[dict],
    llm_result: object,
    feedback_text: str,
    token_usage: dict | None = None,
):
    folder = _ensure_dir(qpair_id)
    filepath = os.path.join(folder, "step7_feedback.md")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# Step 7 — Feedback Generation\n\n")
        f.write(f"- **Timestamp:** {_timestamp()}\n")
        f.write(f"- **qpair_id:** `{qpair_id}`\n")
        f.write(f"- **hw_num:** `{hw_num}` | **question_number:** `{question_number}`\n\n")

        f.write("## LLM Context (Grading Context + Feedback Prompt)\n\n")
        f.write(_fmt_context(context))
        f.write("\n")

        f.write("## LLM Response\n\n")
        if llm_result is not None:
            f.write(f"```json\n{llm_result.model_dump_json(indent=2)}\n```\n\n")
        else:
            f.write("*(No response)*\n\n")

        f.write("## Final Feedback\n\n")
        f.write(f"{feedback_text}\n\n")

        f.write(_fmt_token_usage(token_usage))
