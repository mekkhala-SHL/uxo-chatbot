# import_data.py
import pandas as pd
import psycopg2
from psycopg2.extras import execute_batch
from dotenv import load_dotenv
import os

load_dotenv()

def get_connection():
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        port=os.getenv('DB_PORT', '5433'),
        dbname=os.getenv('DB_NAME', 'imsmadb'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD')
    )

def import_aggregated_data(csv_file='uxo_aggregated.csv'):
    """นำเข้าข้อมูล Aggregated (ระดับหมู่บ้าน) เข้า PostgreSQL"""

    print(f"📂 โหลดไฟล์ {csv_file}...")
    df = pd.read_csv(csv_file, encoding='utf-8-sig')
    print(f"   พบข้อมูล {len(df):,} records (หมู่บ้าน)")

    conn = get_connection()
    cur = conn.cursor()

    insert_query = """
        INSERT INTO uxo_documents (
            province, district, village,
            activity_count, year_start, year_end,
            total_area, total_uxo, qty_bomb, qty_bomblet, qty_mine,
            totalbenefit, organizations, activity_types, content_text
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (province, district, village) DO UPDATE SET
            activity_count  = EXCLUDED.activity_count,
            total_area      = EXCLUDED.total_area,
            total_uxo       = EXCLUDED.total_uxo,
            content_text    = EXCLUDED.content_text
    """

    data = []
    for _, row in df.iterrows():
        data.append((
            str(row.get('province', '')),
            str(row.get('district', '')),
            str(row.get('village', '')),
            int(row.get('activity_count', 0)),
            int(row.get('year_start', 0)) if row.get('year_start') else None,
            int(row.get('year_end', 0)) if row.get('year_end') else None,
            int(row.get('total_area', 0)),
            int(row.get('total_uxo', 0)),
            int(row.get('qty_bomb', 0)),
            int(row.get('qty_bomblet', 0)),
            int(row.get('qty_mine', 0)),
            int(row.get('totalbenefit', 0)),
            str(row.get('organizations', '')),
            str(row.get('activity_types', '')),
            str(row.get('content_text', ''))
        ))

    execute_batch(cur, insert_query, data, page_size=500)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM uxo_documents")
    count = cur.fetchone()[0]
    print(f"✅ นำเข้าข้อมูลสำเร็จ! มีข้อมูลทั้งหมด {count:,} records ใน DB")

    cur.close()
    conn.close()

if __name__ == "__main__":
    import_aggregated_data('uxo_aggregated.csv')
