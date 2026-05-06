# store_embeddings.py
import psycopg2
from embedding_utils import get_embedding
from dotenv import load_dotenv
import os
import time

load_dotenv()

def get_connection():
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        port=os.getenv('DB_PORT', '5433'),
        dbname=os.getenv('DB_NAME', 'imsmadb'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD')
    )

def store_all_embeddings(limit: int = None):
    """สร้าง Embedding สำหรับทุก Document ที่ยังไม่มี"""
    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT d.id, d.content_text
        FROM uxo_documents d
        LEFT JOIN uxo_embeddings e ON d.id = e.document_id
        WHERE e.id IS NULL
    """
    if limit:
        query += f" LIMIT {limit}"

    cur.execute(query)
    docs = cur.fetchall()
    total = len(docs)
    print(f"📊 พบ {total:,} documents ที่ต้องสร้าง Embedding")

    success = errors = 0

    for i, (doc_id, content_text) in enumerate(docs):
        try:
            embedding = get_embedding(content_text)

            cur.execute(
                "INSERT INTO uxo_embeddings (document_id, embedding) VALUES (%s, %s)",
                (doc_id, embedding)
            )
            success += 1

            if (i + 1) % 50 == 0:
                conn.commit()
                pct = (i + 1) / total * 100
                print(f"  ✅ {i+1}/{total} ({pct:.1f}%)")

            time.sleep(0.05)  # หน่วงเล็กน้อยเพื่อไม่เกิน Rate Limit

        except Exception as e:
            errors += 1
            print(f"  ❌ Error doc_id={doc_id}: {e}")

    conn.commit()
    cur.close()
    conn.close()

    print(f"\n🎉 เสร็จสิ้น! สำเร็จ {success:,} | ผิดพลาด {errors}")

if __name__ == "__main__":
    store_all_embeddings()