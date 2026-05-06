# similarity_search.py
import psycopg2
from embedding_utils import get_embedding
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

def search_similar(
    query: str,
    top_k: int = 5,
    province_filter: str = None   # Hybrid Search: กรองตามแขวง
) -> list[dict]:
    """
    ค้นหาข้อมูลที่คล้ายกันด้วย Vector Similarity + Metadata Filter

    Args:
        query:           คำถามหรือข้อความที่ต้องการค้นหา
        top_k:           จำนวนผลลัพธ์
        province_filter: กรองเฉพาะแขวงที่ระบุ (Hybrid Search)
    """
    query_embedding = get_embedding(query)

    conn = get_connection()
    cur = conn.cursor()

    # สร้าง WHERE clause สำหรับ Hybrid Search
    where_clause = ""
    params = [query_embedding]

    if province_filter:
        where_clause = "WHERE LOWER(d.province) = LOWER(%s)"
        params.append(province_filter)

    sql = f"""
        SELECT
            d.id,
            d.province,
            d.district,
            d.village,
            d.activity_count,
            d.year_start,
            d.year_end,
            d.total_area,
            d.total_uxo,
            d.qty_bomblet,
            d.organizations,
            d.content_text,
            e.embedding <=> %s::vector AS distance
        FROM uxo_documents d
        JOIN uxo_embeddings e ON d.id = e.document_id
        {where_clause}
        ORDER BY distance ASC
        LIMIT %s
    """
    params_final = [query_embedding] + (
        [province_filter] if province_filter else []
    ) + [top_k]

    cur.execute(sql, params_final)

    columns = [desc[0] for desc in cur.description]
    results = [dict(zip(columns, row)) for row in cur.fetchall()]

    cur.close()
    conn.close()
    return results

# ทดสอบ
if __name__ == "__main__":
    print("🔍 Test 1: ค้นหาทั่วไป")
    results = search_similar("area with many bomblets clearance", top_k=3)
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['province']} | {r['district']} | {r['village']}")
        print(f"   UXO: {r['total_uxo']} | พื้นที่: {r['total_area']:,} ตร.ม. | distance: {r['distance']:.4f}")

    print("\n🔍 Test 2: Hybrid Search (เฉพาะแขวง Xiengkhuang)")
    results = search_similar(
        "large clearance area with many bombs",
        top_k=3,
        province_filter="Xiengkhuang"
    )
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['district']} / {r['village']}")
        print(f"   ปี: {r['year_start']}–{r['year_end']} | distance: {r['distance']:.4f}")