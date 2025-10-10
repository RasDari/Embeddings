import psycopg2
from market_data import db
import os
from dotenv import load_dotenv
load_dotenv()

DB_HOST = os.getenv('DB_HOST')
DB_NAME = os.getenv('DB_NAME')
DB_PASSWORD = os.getenv('DB_PASSWORD')
DB_PORT = os.getenv('DB_PORT')
DB_USER = os.getenv('DB_USER')

# Подключение к базе данных
conn = psycopg2.connect(dbname = DB_NAME,
                        host = DB_HOST,
                        user = DB_USER,
                        password = DB_PASSWORD,
                        port = DB_PORT)
cur = conn.cursor()

cur.execute("TRUNCATE TABLE market;")
for _, row in db.iterrows():
    cur.execute(
        "INSERT INTO market "
        "(priceReturn, priceReturn_low1, priceReturn_1to3, priceReturn_3to5, "
        "priceReturn_5to10 , couponRate, currentYield, volMedian, currency, border) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);",
        (row['priceReturn'], row['priceReturn_low1'], row['priceReturn_1to3'],
         row['priceReturn_3to5'], row['priceReturn_5to10'], row['couponRate'],
         row['currentYield'], row['volMedian'], row['currency'], row['border'])
    )

cur.close()
conn.commit()
conn.close()
