import threading, sqlite3
import pandas as pd

# Threading to kill long-running queries after a certain timeout
class QueryThread(threading.Thread):
    def __init__(self, query, db_instance_path):
        super().__init__()
        self.query = query
        self.result = None
        self.exception = None
        self.db_instance_path = db_instance_path

    def run(self):
        try:
            con = sqlite3.connect(self.db_instance_path)
            df = pd.read_sql_query(self.query, con)
            con.close()
            self.result = df
        except Exception as e:
            self.exception = e

def get_output(query, timeout=5, verbose=False, is_explain_output=False, db_instance_path='./DB/instacart_stu.db'):
    if is_explain_output:
        query = f"EXPLAIN QUERY PLAN {query}"

    query_thread = QueryThread(query, db_instance_path)
    query_thread.start()
    query_thread.join(timeout)

    if query_thread.is_alive():
        if verbose:
            print("Query execution timed out.")
        return None

    if query_thread.exception:
        if verbose:
            print("Query execution failed:", query_thread.exception)
        return None

    return query_thread.result

if __name__ == "__main__":
    df = pd.read_csv('./Final_Dataset_Graded_Modified.csv')
    df.head().apply(lambda row: get_output(
            query=row['sq'],
            verbose=True,
            is_explain_output=True
        ),
        axis=1
    )
    