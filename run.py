import duckdb, pathlib
con = duckdb.connect('zippto.duckdb')
con.execute(pathlib.Path('sql/01_clean.sql').read_text())
for q in pathlib.Path('sql/02_questions.sql').read_text().split(';'):
    if q.strip():
        print(q.strip().splitlines()[0]); print(con.sql(q).df().to_string(index=False), '\n')
