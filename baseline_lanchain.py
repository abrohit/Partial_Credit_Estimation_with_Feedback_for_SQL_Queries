import os, json, logging, time, glob
from collections import defaultdict
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, START, END

from typing_extensions import TypedDict

import pandas as pd
import numpy as np

from INPUTS import *
from PROMPTS import *
from OUTPUT_FORMATS import *
import pipeline_logger as plog
from token_usage_tracker import StageTokenTracker
from llm_utils import RateLimitedModel

token_tracker = StageTokenTracker()

BATCH_SIZE = 30
CACHE_DIR = './baseline_batch_cache'
PROVIDER = "OPENAI"  # or "ANTHROPIC"
RUN_NAME = "BASELINE"
FINAL_CSV = f'{RUN_NAME}.csv'
FINAL_TOKEN_FILE = f'{RUN_NAME}_token_usage.json'

load_dotenv()
if PROVIDER == "OPENAI":
    API_KEY = os.getenv("OPENAI_API_KEY")
    os.environ["OPENAI_API_KEY"] = API_KEY
    base_model = RateLimitedModel(
        ChatOpenAI(
            model="gpt-5-2025-08-07",
            temperature=0,
            openai_api_key=API_KEY,
        ),
        requests_per_minute=10_000,
        tokens_per_minute=4_000_000,
        max_retries=5,
        initial_wait=2.0,
    )

elif PROVIDER == "ANTHROPIC":
    API_KEY = os.getenv("ANTHROPIC_API_KEY")
    base_model = RateLimitedModel(
        ChatAnthropic(
            model="claude-opus-4-6",
            temperature=0,
            api_key=API_KEY,
        ),
        requests_per_minute=1_000,
        tokens_per_minute=450_000,
        max_retries=5,
        initial_wait=2.0,
    )

# Logging Functions
_step_logger = logging.getLogger("baseline_pipeline_steps")
_step_logger.setLevel(logging.INFO)
_step_fh = logging.FileHandler("baseline_pipeline_steps.log", mode="w")
_step_fh.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
_step_logger.addHandler(_step_fh)

def _log_step_done(step_name: str):
    _step_logger.info(f"{step_name} done")

# Helper Functions
def get_completed_batches():
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)
        return set()
    completed = set()
    for f in glob.glob(os.path.join(CACHE_DIR, 'batch_*.csv')):
        # filenames look like batch_0.csv, batch_1.csv, ... (deterministic batching)
        idx = int(os.path.basename(f).split('_')[1].split('.')[0])
        completed.add(idx)
    return completed

def _get_schema(hw_num: int) -> str:
    if hw_num == 1 or hw_num == 2:
        return DB_SCHEMA
    elif hw_num == 3 or hw_num == 4:
        return DB_SCHEMA_2

def _get_rubric(hw_num: int, question_number: int) -> str:
    rubric = BASIC_RUBRIC
    question_number -= 1  # Adjust for 0-based indexing

    if hw_num == 1:
        rubric += RUBRIC_BY_QUESTION_HW1[question_number]
    elif hw_num == 2:
        rubric += RUBRIC_BY_QUESTION_HW2[question_number]
    elif hw_num == 3:
        rubric += RUBRIC_BY_QUESTION_HW3[question_number]
    elif hw_num == 4:
        rubric += RUBRIC_BY_QUESTION_HW4[question_number]

    return rubric

# State Manager for the pipeline
class State(TypedDict):
    # Inputs
    dataset: pd.DataFrame

    # Rubric
    rubric_dict: dict[int, dict[int, str]] | None

    # Grading
    final_grading_contexts: dict

    # Grade Bands
    is_grade_bands: bool
    num_of_bands: int

    # Miscellaneous
    sql_flavor: str

    # Token Usage
    token_usage: dict | None

# Step 0: Load Provided Rubric
def load_rubric(state: State):
    dataset = state['dataset']
    grouped = dataset.groupby(['hw_num', 'question_number'])
    rubric_dict = defaultdict(dict)

    for (hw_num, question_number), group_df in grouped:
        rubric_text = _get_rubric(hw_num, question_number)
        rubric_dict[hw_num][question_number] = rubric_text

        # Logging
        for qpair_id in group_df['qpair_id'].tolist():
            plog.log_step2_rubric(
                qpair_id=qpair_id,
                hw_num=hw_num,
                question_number=question_number,
                use_llm_rubric=False,
                rubric_text=rubric_text,
                token_usage=None,
            )

    _log_step_done("load_rubric")
    return {'rubric_dict': rubric_dict}

# Step 2: Baseline Grading
def execute_grading(state: State):
    token_tracker.set_stage("baseline_execute_grading")
    dataset = state['dataset'].copy()
    sql_flavor = state['sql_flavor']
    rubric_dict = state['rubric_dict']

    dataset['pred_grade'] = 0.0
    dataset['explanation'] = ""
    final_grading_contexts = {}
    for index, row in dataset.iterrows():
        start_time = time.time()
        qpair_id = row['qpair_id']
        hw_num = row['hw_num']
        question_number = row['question_number']
        rubric = rubric_dict[hw_num][question_number]

        token_tracker.set_qpair_id(qpair_id)
        snap = token_tracker.snapshot()

        context = [
            {"role": "system", "content": BASELINE_GRADING_SYS.format(
                SQL_FLAVOR=sql_flavor,
                SCHEMA=_get_schema(hw_num),
                RUBRIC=rubric,
            )},
            {"role": "user", "content": BASELINE_GRADING_PROMPT.format(
                question_text=row['question_text'],
                professor_provided_query=row['ppq'],
                student_query=row['sq'],
            )}
        ]

        structured_llm = base_model.with_structured_output(GradingExplanation)
        result = structured_llm.invoke(context)
        context.append({'role': 'assistant', 'content': str(result.model_dump_json())})

        final_grading_contexts[qpair_id] = context
        dataset.at[index, 'pred_grade'] = result.grade

        explanation_text = ""
        if hasattr(result, "explanation"):
            explanation_text = result.explanation
            dataset.at[index, 'explanation'] = explanation_text

        end_time = time.time()
        # Logging
        _log_step_done(f"Baseline Grading {qpair_id}. Time taken: {round(end_time - start_time, 2)} seconds.")
        grading_tokens = token_tracker.delta_since(snap)
        plog.log_step6_grading(
            qpair_id=qpair_id,
            hw_num=hw_num,
            question_number=question_number,
            maj_vote=1,
            meta_judge_context=[],
            is_reval=False,
            iteration_logs=[(0, list(context), result)],
            picked_index=0,
            final_grade=result.grade,
            final_explanation=explanation_text,
            token_usage=grading_tokens,
        )

    _log_step_done("execute_grading")
    return {'dataset': dataset, 'final_grading_contexts': final_grading_contexts}

# Step 3: Feedback
def get_feedback(state: State):
    token_tracker.set_stage("baseline_get_feedback")

    dataset = state['dataset'].copy()
    final_grading_contexts = state['final_grading_contexts']
    for index, row in dataset.iterrows():
        start_time = time.time()
        qpair_id = row['qpair_id']
        hw_num = row['hw_num']
        question_number = row['question_number']

        picked_context = final_grading_contexts[qpair_id]
        picked_context.append(
            {'role': 'user', 'content': BASELINE_FEEDBACK_PROMPT}
        )

        token_tracker.set_qpair_id(qpair_id)
        snap = token_tracker.snapshot()

        structured_llm = base_model.with_structured_output(FEEDBACK)
        result = structured_llm.invoke(picked_context)
        feedback_text = result.feedback_explanation_for_student
        dataset.at[index, 'feedback'] = feedback_text

        end_time = time.time()
        # Logging
        _log_step_done(f"Baseline Feedback for {qpair_id}. Time taken: {round(end_time - start_time, 2)} seconds.")
        feedback_tokens = token_tracker.delta_since(snap)
        plog.log_step7_feedback(
            qpair_id=qpair_id,
            hw_num=hw_num,
            question_number=question_number,
            context=list(picked_context),
            llm_result=result,
            feedback_text=feedback_text,
            token_usage=feedback_tokens,
        )

    token_usage = {
        "by_stage": token_tracker.stage_summary(),
        "total": token_tracker.total_summary(),
    }

    _log_step_done("get_feedback")
    return {'dataset': dataset, 'token_usage': token_usage}

# Step 4: Grade Bands (optional)
def convert_to_grade_bands(state: State):
    if not state['is_grade_bands']:
        return {}

    df = state['dataset'].copy()
    num_of_bands = state['num_of_bands']

    bins = np.linspace(0, 100, num_of_bands + 1)
    bins[-1] += 0.01
    labels = list(range(num_of_bands))

    df["pred_grade_bands"] = pd.cut(df["pred_grade"], bins=bins, labels=labels, include_lowest=True, right=False).astype(int)
    df["manual_grade_bands"] = pd.cut(df["manual_grade"], bins=bins, labels=labels, include_lowest=True, right=False).astype(int)

    _log_step_done("convert_to_grade_bands")
    return {'dataset': df}

graph_builder = StateGraph(State)
graph_builder.add_node("load_rubric", load_rubric)
graph_builder.add_node("execute_grading", execute_grading)
graph_builder.add_node("get_feedback", get_feedback)
graph_builder.add_node("convert_to_grade_bands", convert_to_grade_bands)

graph_builder.add_edge(START, "load_rubric")
graph_builder.add_edge("load_rubric", "execute_grading")
graph_builder.add_edge("execute_grading", "get_feedback")
graph_builder.add_edge("get_feedback", "convert_to_grade_bands")
graph_builder.add_edge("convert_to_grade_bands", END)
graph = graph_builder.compile()

def process_batch(batch_df, batch_idx):
    initial_state: State = {
        # Inputs
        'dataset': batch_df,

        # Rubric
        'rubric_dict': None,

        # Grading
        'final_grading_contexts': {},

        # Grade Bands
        'is_grade_bands': False,
        'num_of_bands': 5,

        # Miscellaneous
        'sql_flavor': "SQLite",

        # Token Usage
        'token_usage': None,
    }

    final_state = graph.invoke(initial_state, config={"callbacks": [token_tracker]})

    # Cache results
    result_df = final_state['dataset']
    result_df.to_csv(os.path.join(CACHE_DIR, f'batch_{batch_idx}.csv'), index=False)

    token_usage = final_state['token_usage']
    with open(os.path.join(CACHE_DIR, 'run_tokens_latest.json'), 'w') as f:
        json.dump(token_usage, f, indent=2)

    print(f"Batch {batch_idx} complete ({len(batch_df)} rows)")
    return token_usage

def merge_token_usages(token_files):
    merged = {"by_stage": {}, "total": {}}
    SUMMABLE = {"calls", "input_tokens", "output_tokens", "cache_read_tokens",
                "cache_creation_tokens", "total_tokens", "num_qpairs"}

    for path in token_files:
        with open(path) as f:
            data = json.load(f)
        for stage, metrics in data.get("by_stage", {}).items():
            if stage not in merged["by_stage"]:
                merged["by_stage"][stage] = {k: 0 for k in SUMMABLE}
            for k in SUMMABLE:
                merged["by_stage"][stage][k] += metrics.get(k, 0)
        for k in SUMMABLE:
            merged["total"][k] = merged["total"].get(k, 0) + data["total"].get(k, 0)

    def recompute_avgs(d):
        n = d.get("num_qpairs", 1) or 1
        d["avg_input_tokens"] = round(d["input_tokens"] / n, 2)
        d["avg_output_tokens"] = round(d["output_tokens"] / n, 2)
        d["avg_cache_read_tokens"] = round(d["cache_read_tokens"] / n, 2)
        d["avg_cache_creation_tokens"] = round(d["cache_creation_tokens"] / n, 2)
        d["avg_total_tokens"] = round(d["total_tokens"] / n, 2)
        d["avg_calls"] = round(d["calls"] / n, 2)

    for stage_metrics in merged["by_stage"].values():
        recompute_avgs(stage_metrics)
    recompute_avgs(merged["total"])
    return merged

if __name__ == "__main__":
    df = pd.read_csv('./FINAL_DATASET.csv')

    # Split into batches of BATCH_SIZE, preserving original order
    batches = [df.iloc[i:i + BATCH_SIZE] for i in range(0, len(df), BATCH_SIZE)]
    total_batches = len(batches)
    print(f"Total rows: {len(df)} → {total_batches} batches of up to {BATCH_SIZE}")

    # Check which batches are already done
    completed = get_completed_batches()
    if completed:
        print(f"Resuming — found {len(completed)} completed batch(es): {sorted(completed)}")
        latest_token_src = os.path.join(CACHE_DIR, 'run_tokens_latest.json')
        if os.path.exists(latest_token_src):
            run_id = len(glob.glob(os.path.join(CACHE_DIR, 'run_tokens_*.json')))
            archived = os.path.join(CACHE_DIR, f'run_tokens_{run_id}.json')
            os.rename(latest_token_src, archived)

    # Process remaining batches
    for idx, batch_df in enumerate(batches):
        if idx in completed:
            print(f"Skipping batch {idx} (cached)")
            continue
        print(f"Processing batch {idx}/{total_batches-1}...")
        process_batch(batch_df, idx)

    print("All batches complete. Aggregating results...")

    all_dfs = [pd.read_csv(os.path.join(CACHE_DIR, f'batch_{idx}.csv'))
               for idx in range(total_batches)]
    final_df = pd.concat(all_dfs, ignore_index=True)
    final_df.to_csv(FINAL_CSV, index=False)

    # Collect all run token snapshots
    token_files = sorted(glob.glob(os.path.join(CACHE_DIR, 'run_tokens_*.json')))
    latest = os.path.join(CACHE_DIR, 'run_tokens_latest.json')
    if os.path.exists(latest):
        token_files.append(latest)

    if len(token_files) == 1:
        with open(token_files[0]) as f:
            final_token_usage = json.load(f)
    else:
        final_token_usage = merge_token_usages(token_files)

    with open(FINAL_TOKEN_FILE, 'w') as f:
        json.dump(final_token_usage, f, indent=2)

    # shutil.rmtree(CACHE_DIR)
    print(f"Cache deleted. Final results written to {FINAL_CSV}")
    print(f"Token usage: {json.dumps(final_token_usage['total'], indent=2)}")
