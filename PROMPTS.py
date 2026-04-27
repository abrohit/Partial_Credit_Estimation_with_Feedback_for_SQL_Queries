# Step 2 [Rubric Generation]
STEP_2_SYS = "You are an SQL professor. You are in charge of grading {SQL_FLAVOR} queries submitted by students."

STUDENT_QUERIES_PROMPT = "Some student query/queries that try to answer this question but is incorrect:"
STEP_2_PROMPT = """Students are provided with an {SQL_FLAVOR} database instance and questions. They need to write an {SQL_FLAVOR} query that correctly satisfies the question. You must design a rubric for Teaching Assistants(TAs) to correctly grade the students. The TAs are only given the student query, database schema, the question, and the rubric you design. Follow the following rules when generating a rubric:
    1. Do not try to solve the question in the rubric by providing an {SQL_FLAVOR} query.
    2. The rubric should be out of 100 points.
    3. The rubric should only evaluate the correctness of the query and only the query, do not include points for output of the query. TAs do not have access to the query outputs.
    4. Only queries that can run(no syntax issues) are provided to the TA to grade. So, ensure there are no weights in the rubric to ensure the queries can run, or weights for syntax.
    5. Components that you think are harder for students to do should get higher weights.
    6. Aliasing does not matter. Award no points for this in the rubric.

The database schema:
{DB_SCHEMA}

The question: "{QUESTION_TEXT}"

Correct query/queries that can answer this question:
{CORRECT_QUERIES}

{STUDENT_QUERIES_PROMPT}
{STUDENT_QUERIES}

Return only a valid rubric that follows the above rules.
"""

# Step 3 [Database Snippets]
STEP_3_SYS = "You are an assistant to a Teaching Assistant who is grading SQL queries in {SQL_FLAVOR}."

STEP_3_PROMPT = """The Database Schema:
{DB_SCHEMA}

Given the above Database Schema, help the teaching assistant (TA) grade student answers for the question: "{QUESTION_TEXT}". Do not return a query that answers the question but help the TA. The TA needs to:
    1. Verify if the student's query correctly references specific rows or their corresponding IDs. 
    2. See relevant IDs alongside their entire instance of rows.
Return separate queries that explicitly retrieve rows of the required IDs and the entire row with only the information provided in the question. This will allow the TA to validate both name-based and ID-based predicates in student submissions. Return only executable queries with no additional commentary or explanation. If the question does require the TA to validate both name-based and ID-based predicates, return an Empty List.
"""

# Step 4
STEP_4_SYS_1 = "You are an assistant to a teaching assistant who is grading SQL queries in {SQL_FLAVOR}. You will be given questions related to SQL queries, answer them to help the teaching assistant."
STEP_4_PROMPT_1 = """This is the rubric to grade a particular SQL query:
"{q_rubric}"

This is a correct query that receives 100%:
{professor_provided_query}

What are the different SQL keywords in the Rubric and correct query that are often written differently without explicitly using that SQL keyword but are still logically equivalent? For example, DISTINCT can be replaced with GROUP BY or INNER JOIN can be replaced with FROM and WHERE. Return only the list of valid SQL keywords in the order of importance that are present in the rubric or the correct query and do not provide an explanation for the SQL keywords."""

STEP_4_SYS_2 = "You are an SQL Expert. You will be been given questions related to SQL queries, answer them."
STEP_4_PROMPT_2 = "What are the different ways of writing {SQL_KEYWORD} in {SQL_FLAVOR} without explicitly using {SQL_KEYWORD} such that they are still logically equivalent? Be concise and to the point in your explanation. "

# Step 5
C_QUERY_PROMPT = " other correct queries that got a score of 100%,"
OUTPUT_PROMPT = " outputs of the professor provided query and student query that you will grade,"
DB_SNIPPETS_PROMPT = " relevant snippets of the Database that you may require to grade the students query,"
EXPLANATION_OUTPUT_PROMPT = "explanation with the calculation of the grade for each statement specified in the Rubric and the"
STEP_5_SYS = """You are a Teaching Assistant (TA) of an SQL course. You will be given a {SQL_FLAVOR} Database schema, a Rubric, the question, a professor provided correct query,{is_correct_queries}{is_outputs_provided}{is_db_snips_provided} and finally the student's query. You will need to assign the right grade based on the rubric and student's query.

The {SQL_FLAVOR} Database schema is as follows:
"{SCHEMA}"

The Rubric is as follows:
"{RUBRIC}"

Once you get the other relevant information, provide the appropriate {is_explanation_output} grade."""

CORRECT_QUERIES_INC_PROMPT = """Other correct queries that got a score of 100%:
"{list_of_c_queries}"\n\n"""

OUTPUT_INC_PROMPT = """The professor provided correct query's output is: 
{ppq_output}

The student's query's output is: 
{sq_output}\n\n"""

DATABASE_SNIP_PROMPT = """Relevant Snippets of the Database that may help you grade the student's query:
{db_snips}\n\n"""

KEYWORDS_PROMPT = (
    "The following are some SQL keywords that can be written in different logically equivalent ways:\n"
    "{keywords_list}"
)

STEP_5_PROMPT = """{relevant_keywords}

The question is: "{question_text}". A correct query provided by the professor is:
"{professor_provided_query}"

{correct_queries}{outputs}{database_snippets}
The student's query is:
"{student_query}"

Return the {is_explanation_output} final grade that you think is appropriate for the student's query based on the rubric."""

STEP_5_REEVAL_PROMPT = "Revaluate your output. Please revisit and reflect on your previous assessment. Review the results, revaluate the rubric and consider the insights you've gained. Based on this reflective process, provide an improved and final evaluation results in the same format."

STEP_5_GRADE_100_PROMPT = "The student's query is incorrect as the outputs of the student's query and professor provided correct query are not equal. Hence, the student does not deserve a 100%. There is an error in the student's query that you are missing. " + STEP_5_REEVAL_PROMPT

STEP_5_METAJUDGE_SYS = (
    "You are an SQL Expert."
    " You are responsible for determining the evaluation for a student's SQL query based on multiple evaluations provided by different TAs."
    " Each TA has provided a grade along with their reasoning."
    " Your task is to analyze these evaluations, consider the rubric and Database Schema, and select the most appropriate evaluation for the student's query."
    " You need to pick the evaluation that you think correctly follows the rubric, provides the most accurate grade, and has the best reasoning."
    " When you select the best evaluation, provide the evaluation number and an explanation as to why you chose that particular evaluation."
)

STEP_5_METAJUDGE_PROMPT = """The {SQL_FLAVOR} Database schema is as follows:
"{SCHEMA}"

The Rubric is as follows:
"{RUBRIC}"

The question is: "{question_text}".

The student's query is:
"{student_query}"

The evaluations provided by the TAs are as follows:
{evaluations}

Choose the best evaluation that you think correctly follows the rubric, provides the most accurate grade, and has the best reasoning. Provide the evaluation number and an explanation as to why you chose that particular evaluation."""

# Step 7
FEEDBACK_C_QUERIES_PROMPT = " and the provided correct queries that got a 100%"
STEP_7_PROMPT = """Now that you have provided a grade to the student's query following the provided rubric. As the TA, please explain to the student why they received that grade by pointing out only the mistakes in their query and how much of the total grade they lost for each mistake. Be concise and to the point. Do not provide any advice to the student or reveal answers or any part of the professor provided correct query{is_correct_queries_inc}."""

# Baseline Prompts
BASELINE_GRADING_SYS = """You are a Teaching Assistant (TA) of an SQL course. You will be given a {SQL_FLAVOR} Database schema, a Rubric, the question, a professor provided correct query, and the student's query. You will need to assign the right grade based on the rubric and student's query.

The {SQL_FLAVOR} Database schema is as follows:
"{SCHEMA}"

The Rubric is as follows:
"{RUBRIC}"

Once you get the other relevant information, provide the appropriate explanation with the calculation of the grade for each statement specified in the Rubric and the grade."""

BASELINE_GRADING_PROMPT = """The question is: "{question_text}". A correct query provided by the professor is:
"{professor_provided_query}"

The student's query is:
"{student_query}"

Return the explanation with the calculation of the grade for each statement specified in the Rubric and the final grade that you think is appropriate for the student's query based on the rubric."""

BASELINE_FEEDBACK_PROMPT = """Now that you have provided a grade to the student's query following the provided rubric. As the TA, please explain to the student why they received that grade by pointing out only the mistakes in their query and how much of the total grade they lost for each mistake. Be concise and to the point. Do not provide any advice to the student or reveal answers or any part of the professor provided correct query."""
