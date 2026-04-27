from sqlalchemy import create_engine
import pandas as pd
from Levenshtein import distance as levenshtein_distance

def _get_sqlite_engine_for_hw(hw_num: int):
    if hw_num not in {1, 2, 3, 4}:
        raise ValueError(f"Unsupported hw_num={hw_num}. Expected one of 1,2,3,4.")
    
    db_path = f"./submissions/hw{hw_num}_submissions.db"
    return create_engine(f"sqlite:///{db_path}")

def get_similar_queries(student_query: str, q_num: int, hw_num: int, top_x: int = 2, exclude_query: str = None) -> list[str]:
    engine = _get_sqlite_engine_for_hw(hw_num)

    get_all_correct_queries = f'SELECT question, query FROM submissions WHERE score > 0 AND query IS NOT NULL AND question = {q_num};'
    correct_queries_df = pd.read_sql(get_all_correct_queries, con=engine)

    if exclude_query:
        correct_queries_df = correct_queries_df[correct_queries_df["query"] != exclude_query]

    queries = correct_queries_df["query"].tolist()
    distances = {
        c_query: levenshtein_distance(student_query, c_query.lower())
        for c_query in queries
    }
    sorted_queries = sorted(distances, key=distances.get)

    return sorted_queries[:top_x]

if __name__ == "__main__":
    query = """SELECT DISTINCT l.language  --this selects distinct languages
	FROM agent a  --takes the agent (creates a variable)
	JOIN languagerel lr ON a.agent_id = lr.agent_id  --gets the connection between the relational language
	JOIN language l ON lr.lang_id = l.lang_id  -- gets the connection between rel language and language
	WHERE a.city = 'Paris'; --specifiying city"""

    sq = """SELECT l.language
FROM agent a
JOIN languagerel lr ON a.agent_id = lr.agent_id
JOIN language l ON lr.agent_id = l.lang_id
WHERE a.city = 'Paris';"""


    top_queries = get_similar_queries(
        student_query=sq,
        q_num=1,
        hw_num=1,
        exclude_query=query
    )

    print(top_queries)

