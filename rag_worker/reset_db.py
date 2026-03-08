from sqlalchemy import create_engine, text
import os
engine = create_engine(os.getenv('DATABASE_URL'))
with engine.connect() as conn:
    conn.execute(text("UPDATE pages SET embedding_status = 'PENDING'"))
    conn.commit()
print('Reset all to PENDING')
