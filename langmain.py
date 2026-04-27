import os, random, json, logging, time, glob, shutil
from collections import defaultdict, Counter
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI

from typing import Literal
from typing_extensions import TypedDict

import pandas as pd
import numpy as np

from INPUTS import *
from PROMPTS import *
from OUTPUT_FORMATS import *
from get_query_output import get_output
from get_similar_queries import get_similar_queries
import pipeline_logger as plog
from token_usage_tracker import StageTokenTracker
from llm_utils import RateLimitedModel

token_tracker = StageTokenTracker()

# GLOBAL CONFIGURABLE VARIABLES
BATCH_SIZE = 30
CACHE_DIR = './batch_cache'
PROVIDER = "ANTHROPIC" # or "ANTHROPIC"
RUN_NAME = "OPUS_with_meta_judge"
FINAL_CSV = f'{RUN_NAME}.csv'
FINAL_TOKEN_FILE = f'{RUN_NAME}_token_usage.json'

load_dotenv()
if PROVIDER == "OPENAI":
    API_KEY = os.getenv("OPENAI_API_KEY")
    os.environ["OPENAI_API_KEY"] = API_KEY # Optional as I pass it directly to ChatOpenAI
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
_step_logger = logging.getLogger("pipeline_steps")
_step_logger.setLevel(logging.INFO)
_step_fh = logging.FileHandler("pipeline_steps.log", mode="w")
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

def _get_output_type_for_step_67(output: list):
    is_explanation = 'explanation' in output
    is_feedback = 'feedback' in output

    match (is_explanation, is_feedback):
        case (True, True):
            return GradingExplanation
        case (True, False):
            return GradingExplanation
        case (False, True):
            return Grading
        case (False, False):
            return Grading

def _get_formatted_keywords_list(keyword_dict: dict[str, list[str]]) -> str:
    formatted_list = []
    for i, (keyword, explanation) in enumerate(keyword_dict.items(), start=1):
        sub_items = "\n".join(f"   {i}.{j}. {item}" for j, item in enumerate(explanation, start=1))
        formatted_list.append(
            f"{i}. Keyword: {keyword}. Other logically equivalent forms:\n{sub_items}"
        )
    
    return "\n".join(formatted_list)

def get_majority(list_of_results):
    indexed_results = [
        (idx, item)
        for idx, item in enumerate(list_of_results)
        if item is not None
    ]

    if not indexed_results:
        return None

    grade_counts = Counter(item.grade for _, item in indexed_results)
    max_count = max(grade_counts.values())

    tied_grades = [
        grade for grade, count in grade_counts.items()
        if count == max_count
    ]
    chosen_grade = random.choice(tied_grades)
    for idx, item in indexed_results:
        if item.grade == chosen_grade:
            return idx

def get_formatted_evaluations(eval_list, is_explanation_included):
    formatted_eval = []
    for index, item in enumerate(eval_list, start=1):
        if item is not None:
            if is_explanation_included:
                formatted_eval.append(
                    f"""TA {index}. Grade: {item.grade}.\nExplanation: "{item.explanation}"."""
                )
            else:
                formatted_eval.append(
                    f"TA {index}. Grade: {item.grade}."
                )
    
    return "\n".join(formatted_eval)

# State Manager for the pipeline
class State(TypedDict):
    # Our Inputs
    dataset: pd.DataFrame

    # Step 0
    include_other_student_queries: int = 0 # The number of other student queries to generate rubric
    rubric_dict: dict[int, dict[int, str]] | None = None # Dictionary mapping hw_num and question_number to generated rubric / provided rubric

    # Step 2
    max_out:int = 5 # Maximum number of rows of query output allowed to be includded in context
    max_out_db_snippets:int = 10,
    c:int = 1 # Number of correct queries from correct queries pool
    all_sq_outputs: dict = {} # Stores the student query outputs for each qpair_id
    all_ppq_outputs: dict = {} # Stores the professor provided query outputs for each qpair_id
    all_sim_correct_queries: dict = {} # Stores the similar correct queries for each qpair_id
    all_db_snippets: dict = {} # Stores the database snippets for each qpair_id

    # Step 3
    keyword_dict: dict[int, dict[str, str]] | None = None # Dictionary mapping unique_id to [keyword, keyword_logical_equivalences]
    top_k: int = 5 # Number of keywords to include in the context

    # Step 4 + 5
    outputs: list[Literal['explanation', 'grade', 'feedback']]
    is_reval: bool = True # If true, will perform re-evaluation step
    maj_vote: int = 3 # Number of times re-ran for majority voting
    final_grading_contexts: dict = {}
    is_use_meta_judge: bool = False # Meta Judge to decide the best grade/context when majority voting

    # Step 6
    is_grade_bands: bool = False # If true, will convert grade into grade bands
    num_of_bands: int = 5 # Number of bands to convert grade into if is_grade_bands is True

    # Miscellaneous
    sql_flavor: str = "SQLite" # SQL Flavor to be used in prompts
    sql_keywords_data_json_path: str = "./SQL_KEYWORDS.json" # Path to SQL Keywords JSON file

    # Token Usage
    token_usage: dict | None = None

# Step 0
def generate_rubric(state: State):
    token_tracker.set_stage("generate_rubric")
    dataset = state['dataset']
    include_other_student_queries = state['include_other_student_queries']
    sql_flavor = state['sql_flavor']

    grouped = dataset.groupby(['hw_num', 'question_number'])
    rubric_dict = defaultdict(dict)

    # Mapping for Logging
    group_to_qpair_ids = defaultdict(list)
    for (hw_num, question_number), group_df in grouped:
        group_to_qpair_ids[(hw_num, question_number)] = group_df['qpair_id'].tolist()

    for (hw_num, question_number), group_df in grouped:
            rubric_text = _get_rubric(hw_num, question_number)
            rubric_dict[hw_num][question_number] = rubric_text

            # Logging
            for qpair_id in group_to_qpair_ids[(hw_num, question_number)]:
                plog.log_step0_rubric(
                    qpair_id=qpair_id,
                    hw_num=hw_num,
                    question_number=question_number,
                    use_llm_rubric=False,
                    rubric_text=rubric_text,
                    token_usage=None,
                )
    
    _log_step_done("generate_rubric")
    return {'rubric_dict': rubric_dict}

# Step 2
def get_relevant_data(state: State):
    token_tracker.set_stage("get_relevant_data")
    dataset = state['dataset'].copy()
    sql_flavor = state['sql_flavor']
    max_out = state['max_out']
    max_out_db_snippets = state['max_out_db_snippets']
    c = state['c']

    # Initialize the new columns
    all_sq_outputs = {}
    all_ppq_outputs = {}
    all_sim_correct_queries = {}
    all_db_snippets = {}
    for index, row in dataset.iterrows():
        start_time = time.time()
        qpair_id = row['qpair_id']
        hw_num = row['hw_num']
        question_number = row['question_number']

        # Query Outputs
        # get_output() returns the pandas df output of the query
        sq_output = get_output(
            query = row['sq'],
            timeout=5,
            db_instance_path=row['db_instance_path']
        )
        ppq_output = get_output(
            query = row['ppq'],
            timeout=5,
            db_instance_path=row['db_instance_path']
        )

        sq_included = False
        ppq_included = False
        if sq_output is not None and ppq_output is not None:
            if (sq_output.shape[0] <= max_out and sq_output.shape[0] > 0) and (ppq_output.shape[0] <= max_out and ppq_output.shape[0] > 0):
                all_sq_outputs[qpair_id] = str(sq_output.to_dict(orient="tight"))
                all_ppq_outputs[qpair_id] = str(ppq_output.to_dict(orient="tight"))
                sq_included = True
                ppq_included = True

        # Correct Queries
        correct_queries_list = []
        if c > 0:
            similar_queries = get_similar_queries(
                student_query=row['sq'],
                q_num=question_number,
                top_x=c,
                hw_num=hw_num,
                exclude_query=row['query']
            ) # Returns a list of similar correct queries
            correct_queries_list = similar_queries
            all_sim_correct_queries[qpair_id] = "\n".join(f"{i}. {item}" for i, item in enumerate(similar_queries, start=1)) # Format the list as a string
        
        # Database Snippets
        token_tracker.set_qpair_id(qpair_id)
        snap = token_tracker.snapshot()

        db_snippet_context = [
            {"role": "system", "content": STEP_3_SYS.format(SQL_FLAVOR=sql_flavor)},
            {"role": "user", "content": STEP_3_PROMPT.format(DB_SCHEMA=_get_schema(hw_num), QUESTION_TEXT=row['question_text'])}
        ]
        structured_llm = base_model.with_structured_output(ExecutableQueries)
        db_snippet_result = structured_llm.invoke(db_snippet_context)
        list_of_db_snip_queries = db_snippet_result.queries

        return_db_snippets = []
        db_snippet_outputs_for_log = []
        if list_of_db_snip_queries:
            for query in list_of_db_snip_queries:
                db_snip_query_output = get_output(
                    query=query,
                    timeout=5,
                    db_instance_path=row['db_instance_path']
                )

                if (db_snip_query_output is not None) and (db_snip_query_output.shape[0] <= max_out_db_snippets and db_snip_query_output.shape[0] > 0):
                    return_db_snippets.append(db_snip_query_output.to_dict(orient="tight"))
                    db_snippet_outputs_for_log.append((query, db_snip_query_output, True))
                else:
                    db_snippet_outputs_for_log.append((query, db_snip_query_output, False))
                
            all_db_snippets[qpair_id] = "\n".join(f"{i}. {item}" for i, item in enumerate(return_db_snippets, start=1)) # Format the list as a string
        
        step3_tokens = token_tracker.delta_since(snap)
        
        end_time = time.time()
        # Logging
        _log_step_done(f"Getting Relevant Data for {qpair_id}. Time taken: {round(end_time - start_time, 2)} seconds.")
        plog.log_step2_relevant_data(
            qpair_id=qpair_id,
            hw_num=hw_num,
            question_number=question_number,
            sq_output_df=sq_output,
            ppq_output_df=ppq_output,
            max_out=max_out,
            sq_included=sq_included,
            ppq_included=ppq_included,
            correct_queries_list=correct_queries_list,
            db_snippet_context=db_snippet_context,
            db_snippet_llm_result=db_snippet_result,
            db_snippet_outputs=db_snippet_outputs_for_log,
            token_usage=step3_tokens,
        )

    _log_step_done("get_relevant_data")
    return {
        'dataset': dataset,
        "all_sq_outputs": all_sq_outputs,
        "all_ppq_outputs": all_ppq_outputs,
        "all_sim_correct_queries": all_sim_correct_queries,
        "all_db_snippets": all_db_snippets
    }

# Step 3
def prepare_context(state: State):
    token_tracker.set_stage("prepare_context")
    dataset = state['dataset'].copy()
    rubric_dict = state['rubric_dict']
    top_k = state['top_k']

    sql_flavor = state['sql_flavor']
    sql_keywords_data_json_path = state['sql_keywords_data_json_path']
    
    keyword_dict = defaultdict(dict)
    for index, row in dataset.iterrows():
        start_time = time.time()
        hw_num = row['hw_num']
        question_number = row['question_number']
        qpair_id = row['qpair_id']
        
        keyword_dict[qpair_id] = {}

        token_tracker.set_qpair_id(qpair_id)
        snap = token_tracker.snapshot()
        
        keyword_extraction_context = [
            {"role": "system", "content": STEP_4_SYS_1.format(SQL_FLAVOR=sql_flavor)},
            {"role": "user", "content": STEP_4_PROMPT_1.format(
                q_rubric = rubric_dict[hw_num][question_number],
                professor_provided_query = row['ppq']
            )}
        ]

        structured_llm = base_model.with_structured_output(SQLKeyWords)
        keyword_extraction_result  = structured_llm.invoke(keyword_extraction_context)
        keyword_equiv_calls_for_log = []
        if keyword_extraction_result:
            # Get Logical Equivalances for Keywords
            is_keyword_data_updated = False
            keyword_data = {}
            if os.path.exists(sql_keywords_data_json_path):
                with open(sql_keywords_data_json_path, 'r') as f:
                    try:
                        keyword_data = json.load(f)
                    except json.JSONDecodeError:
                        continue
            
            top_k_keywords = list(keyword_extraction_result.keywords)[:top_k] # Restrict to top k keywords
            for keyword in top_k_keywords:
                if keyword not in keyword_data:
                    equiv_context  = [
                        {"role": "system", "content": STEP_4_SYS_2},
                        {"role": "user", "content": STEP_4_PROMPT_2.format(SQL_KEYWORD=keyword, SQL_FLAVOR=sql_flavor)}
                    ]
                    structured_llm = base_model.with_structured_output(KeywordExplanations)
                    equiv_result = structured_llm.invoke(equiv_context)
                    keyword_data[keyword] = equiv_result.explanation
                    is_keyword_data_updated = True
                    
                    keyword_equiv_calls_for_log.append((keyword, equiv_context, equiv_result))
                else:
                    keyword_equiv_calls_for_log.append((keyword, [], None))
                
                keyword_dict[qpair_id][keyword] = keyword_data[keyword]
            
            if is_keyword_data_updated:
                with open(sql_keywords_data_json_path, 'w') as f:
                    json.dump(keyword_data, f, indent=2)
        
        end_time = time.time()
        # Logging
        _log_step_done(f"Preparing Context for {qpair_id}. Time taken: {round(end_time - start_time, 2)} seconds.")
        step5_tokens = token_tracker.delta_since(snap)
        plog.log_step3_keywords(
            qpair_id=qpair_id,
            hw_num=hw_num,
            question_number=question_number,
            keyword_extraction_context=keyword_extraction_context,
            keyword_extraction_result=keyword_extraction_result,
            keyword_equiv_calls=keyword_equiv_calls_for_log,
            final_keyword_dict=keyword_dict[qpair_id],
            token_usage=step5_tokens,
        )
    
    _log_step_done("prepare_context")
    return {'keyword_dict': keyword_dict}

# Step 4
def execute_grading(state: State):
    token_tracker.set_stage("execute_grading")
    dataset = state['dataset'].copy()
    sql_flavor = state['sql_flavor']
    is_reval = state['is_reval']
    maj_vote = max(1, state['maj_vote']) # Add 1 as when there is no majority voting, we need to run only once
    is_use_meta_judge = state['is_use_meta_judge']
    keyword_dict = state['keyword_dict']
    all_sq_outputs = state['all_sq_outputs']
    all_ppq_outputs = state['all_ppq_outputs']
    all_sim_correct_queries = state['all_sim_correct_queries']
    all_db_snippets = state['all_db_snippets']
    
    outputs = state['outputs']
    output_format = _get_output_type_for_step_67(outputs)

    dataset['pred_grade'] = 0.0
    dataset['explanation'] = ""
    final_grading_contexts = {}
    for index, row in dataset.iterrows():
        start_time = time.time()
        qpair_id = row['qpair_id']
        hw_num = row['hw_num']
        question_number = row['question_number']
        rubric = state['rubric_dict'][hw_num][question_number]

        # Results Track for majority voting
        all_results = []
        all_context = []
        iteration_logs_for_log = []
        token_tracker.set_qpair_id(qpair_id)
        snap = token_tracker.snapshot()
        for exec_num in range(maj_vote):
            context = [
                {"role": "system", "content": STEP_5_SYS.format(
                    SQL_FLAVOR=sql_flavor,
                    is_correct_queries=C_QUERY_PROMPT if all_sim_correct_queries.get(qpair_id) is not None else "",
                    is_outputs_provided=OUTPUT_PROMPT if (all_ppq_outputs.get(qpair_id) is not None and all_sq_outputs.get(qpair_id) is not None) else "",
                    is_db_snips_provided=DB_SNIPPETS_PROMPT if all_db_snippets.get(qpair_id, "") != "" else "",
                    SCHEMA=_get_schema(hw_num),
                    RUBRIC=rubric,
                    is_explanation_output = EXPLANATION_OUTPUT_PROMPT if 'explanation' in outputs else ""
                )},
                {"role": "user", "content": STEP_5_PROMPT.format(
                    question_text = row['question_text'],
                    professor_provided_query = row['ppq'],
                    correct_queries = CORRECT_QUERIES_INC_PROMPT.format(list_of_c_queries=all_sim_correct_queries.get(qpair_id, "")),
                    outputs = OUTPUT_INC_PROMPT.format(ppq_output=all_ppq_outputs.get(qpair_id, ""), sq_output=all_sq_outputs.get(qpair_id, "")) if (all_ppq_outputs.get(qpair_id) is not None and all_sq_outputs.get(qpair_id) is not None) else "",
                    database_snippets = DATABASE_SNIP_PROMPT.format(db_snips=all_db_snippets.get(qpair_id)) if all_db_snippets.get(qpair_id, "") != "" else "",
                    student_query = row["sq"],
                    is_explanation_output = EXPLANATION_OUTPUT_PROMPT if 'explanation' in outputs else "",
                    relevant_keywords = KEYWORDS_PROMPT.format(keywords_list=_get_formatted_keywords_list(keyword_dict[qpair_id])),
                )}
            ]

            structured_llm = base_model.with_structured_output(output_format)
            result = structured_llm.invoke(context)
            context.append({'role': 'assistant', 'content': str(result.model_dump_json())})

            if is_reval:
                context.append({'role': 'user', 'content': STEP_5_REEVAL_PROMPT})
                result = structured_llm.invoke(context)
                context.append({'role': 'assistant', 'content': str(result.model_dump_json())})
            
            # Safety Check: Check if LLM returned a perfect score (100%)
            if result.grade == 100:
                context.append({'role': 'user', 'content': STEP_5_GRADE_100_PROMPT})
                result = structured_llm.invoke(context)
                context.append({'role': 'assistant', 'content': str(result.model_dump_json())})

            all_results.append(result)
            all_context.append(context)
            iteration_logs_for_log.append((exec_num, list(context), result))

        meta_judge_context = []
        if maj_vote > 1 and is_use_meta_judge:
            meta_judge_context = [
                {"role": "system", "content": STEP_5_METAJUDGE_SYS},
                {"role": "user", "content": STEP_5_METAJUDGE_PROMPT.format(
                    SQL_FLAVOR=sql_flavor,
                    SCHEMA=_get_schema(hw_num),
                    RUBRIC=rubric,
                    question_text=row['question_text'],
                    student_query=row['sq'],
                    evaluations=get_formatted_evaluations(all_results, is_explanation_included='explanation' in outputs)
                )},
            ]
            meta_judge_structured_llm = base_model.with_structured_output(PickedEvaluation)
            result = meta_judge_structured_llm.invoke(meta_judge_context)
            meta_judge_context.append({'role': 'assistant', 'content': str(result.model_dump_json())})
            picked_index = result.picked_tas_evaluation_number - 1 # Adjusting for 0-based index

            maj_picked_index = get_majority(all_results)
            if picked_index < 0 or picked_index > len(all_results):
                picked_index = maj_picked_index # Safety fallback
            
            maj_picked_result = all_results[picked_index]
            dataset.at[index, 'maj_vote_pred_grade'] = maj_picked_result.grade # Store the majority vote picked grade for analysis
        elif maj_vote > 1:
            picked_index = get_majority(all_results)
        else:
            picked_index = 0
        
        picked_result = all_results[picked_index]
        picked_context = all_context[picked_index]
        final_grading_contexts[qpair_id] = picked_context

        dataset.at[index, 'pred_grade'] = picked_result.grade

        explanation_text = ""
        if hasattr(picked_result, "explanation"):
            explanation_text = picked_result.explanation
            dataset.at[index, 'explanation'] = explanation_text
        
        end_time = time.time()
        # Logging
        _log_step_done(f"Grading {qpair_id}. Time taken: {round(end_time - start_time, 2)} seconds.")
        step6_tokens = token_tracker.delta_since(snap)
        plog.log_step4_grading(
            qpair_id=qpair_id,
            hw_num=hw_num,
            question_number=question_number,
            maj_vote=maj_vote,
            meta_judge_context=meta_judge_context,
            is_reval=is_reval,
            iteration_logs=iteration_logs_for_log,
            picked_index=picked_index,
            final_grade=picked_result.grade,
            final_explanation=explanation_text,
            token_usage=step6_tokens,
        )

    _log_step_done("execute_grading")
    return {'dataset': dataset, 'final_grading_contexts': final_grading_contexts}

# Step 5
def get_feedback(state: State):
    token_tracker.set_stage("get_feedback")
    
    if 'feedback' not in state['outputs']:
        return {}
    
    dataset = state['dataset'].copy()
    final_grading_contexts = state['final_grading_contexts']
    all_sim_correct_queries = state['all_sim_correct_queries']
    for index, row in dataset.iterrows():
        start_time = time.time()
        qpair_id = row['qpair_id']
        hw_num = row['hw_num']
        question_number = row['question_number']

        picked_context = final_grading_contexts[qpair_id]
        picked_context.append(
            {
                'role': 'user',
                'content': STEP_7_PROMPT.format(is_correct_queries_inc=FEEDBACK_C_QUERIES_PROMPT if all_sim_correct_queries.get(qpair_id) is not None else "")
            }
        )

        token_tracker.set_qpair_id(qpair_id)
        snap = token_tracker.snapshot()

        structured_llm = base_model.with_structured_output(FEEDBACK)
        result = structured_llm.invoke(picked_context)
        feedback_text = result.feedback_explanation_for_student
        dataset.at[index, 'feedback'] = result.feedback_explanation_for_student

        end_time = time.time()
        # Logging
        _log_step_done(f"Gettting Feedback for {qpair_id}. Time taken: {round(end_time - start_time, 2)} seconds.")
        step7_tokens = token_tracker.delta_since(snap)
        plog.log_step5_feedback(
            qpair_id=qpair_id,
            hw_num=hw_num,
            question_number=question_number,
            context=list(picked_context),
            llm_result=result,
            feedback_text=feedback_text,
            token_usage=step7_tokens,
        )

    token_usage = {
        "by_stage": token_tracker.stage_summary(),
        "total": token_tracker.total_summary(),
    }

    _log_step_done("get_feedback")
    return {'dataset': dataset, 'token_usage': token_usage}

# Step 6
def convert_to_grade_bands(state: State):
    if not state['is_grade_bands']:
        return {}
    
    df = state['dataset'].copy()
    num_of_bands = state['num_of_bands']

    bins = np.linspace(0, 100, num_of_bands + 1)
    bins[-1] += 0.01 # To include 100 in the last bin
    labels = list(range(num_of_bands))
    
    df["pred_grade_bands"] = pd.cut(df["pred_grade"], bins=bins, labels=labels, include_lowest=True, right=False).astype(int)
    df["manual_grade_bands"] = pd.cut(df["manual_grade"], bins=bins, labels=labels, include_lowest=True, right=False).astype(int)

    _log_step_done("convert_to_grade_bands")
    return {'dataset': df}

graph_builder = StateGraph(State)
graph_builder.add_node("generate_rubric", generate_rubric)
graph_builder.add_node("get_relevant_data", get_relevant_data)
graph_builder.add_node("prepare_context", prepare_context)
graph_builder.add_node("execute_grading", execute_grading)
graph_builder.add_node("get_feedback", get_feedback)
graph_builder.add_node("convert_to_grade_bands", convert_to_grade_bands)

graph_builder.add_edge(START, "generate_rubric")
graph_builder.add_edge("generate_rubric","get_relevant_data")
graph_builder.add_edge("get_relevant_data","prepare_context")
graph_builder.add_edge("prepare_context","execute_grading")
graph_builder.add_edge("execute_grading","get_feedback")
graph_builder.add_edge("get_feedback","convert_to_grade_bands")
graph_builder.add_edge("convert_to_grade_bands", END)
graph = graph_builder.compile()

def process_batch(batch_df, batch_idx):
    initial_state: State = {
        # Our Inputs
        'dataset': batch_df,

        # Step 0
        'include_other_student_queries': 0,
        'rubric_dict': None,

        # Step 2
        'max_out': 10,
        'max_out_db_snippets': 10,
        'c': 3,
        
        # Step 3
        'keyword_dict': None,
        'top_k': 15,

        # Step 4
        'outputs': ['explanation', 'grade', 'feedback'],
        'b': 1,
        "is_use_meta_judge": True,
        'is_reval': True,
        'maj_vote': 3,
        'final_grading_contexts': {},

        # Step 6
        'is_grade_bands': False,
        'num_of_bands': 5,

        # Miscellaneous
        'sql_flavor': "SQLite",
        'sql_keywords_data_json_path': "./SQL_KEYWORDS.json",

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
    # df = df.sample(n=2)

    # Split into batches of BATCH_SIZE, preserving original order (already sorted by qpair_id)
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

    shutil.rmtree(CACHE_DIR)
    print(f"Cache deleted. Final results written to {FINAL_CSV}")
    print(f"Token usage: {json.dumps(final_token_usage['total'], indent=2)}")
