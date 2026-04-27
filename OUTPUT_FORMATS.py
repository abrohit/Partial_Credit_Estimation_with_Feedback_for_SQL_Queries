from pydantic import BaseModel
from typing import List

# Pydantic Output Formats

## Step 1.5
class Rubric(BaseModel):
    rubric: str

## Step 2
class ExecutableQueries(BaseModel):
    queries: List[str]

## Step 3
class Normalized_Query(BaseModel):
    is_query_A_already_in_the_format_of_query_B: bool
    sql_query: str

## Step 4
class SQLKeyWords(BaseModel):
    keywords: List[str]

class KeywordExplanations(BaseModel):
    explanation: list[str]

## Step 5
class Grading(BaseModel):
    grade: float

class GradingExplanation(BaseModel):
    explanation: str
    grade: float

class FEEDBACK(BaseModel):
    feedback_explanation_for_student: str

class PickedEvaluation(BaseModel):
    picked_tas_evaluation_number: int
    explanation_for_picking_evaluation: str
