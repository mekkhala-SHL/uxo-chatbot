from embedding_utils import get_embedding
import psycopg2

def search_with_filters(
    query: str,
    province: str = None,
    organization: str = None,
    year_from: int = None,
    year_to: int = None,
    min_total_uxo: int = None,
    top_k: int = 5
) -> list[dict]:
    """
    ค้นหาด้วย Vector Similarity + Metadata Filter
    
    Args:
        query: คำถามหลัก
        province: กรองเฉพาะแขวงที่ระบุ
        organization: กรองเฉพาะองค์กรที่ระบุ
        year_from/year_to: กรองตามช่วงปี
        min_total_uxo: กรองเฉพาะรายการที่พบ UXO อย่างน้อย X ชิ้น
        top_k: จำนวนผลลัพธ์
    
    Returns:
        list[dict]: รายการที่กรองแล้ว เรียงตามความเกี่ยวข้อง
    """
    from embedding_utils import get_embedding
    import psycopg2
    from dotenv import load_dotenv
    import os
    
    load_dotenv()
    
    query_embedding = get_embedding(query)
    
    conn = psycopg2.connect(
        host=os.getenv('DB_HOST'),
        port=os.getenv('DB_PORT'),
        dbname=os.getenv('DB_NAME'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD')
    )
    cur = conn.cursor()
    
    # สร้าง SQL Query แบบ Dynamic
    base_query = """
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
            d.qty_bomb,
            d.qty_bomblet,
            d.qty_mine,
            d.totalbenefit,
            d.organizations,
            d.activity_types,
            d.content_text,
            e.embedding <=> %s::vector AS distance
        FROM uxo_documents d
        JOIN uxo_embeddings e ON d.id = e.document_id
        WHERE 1=1
    """
    
    params = [query_embedding]
    
    # เพิ่มเงื่อนไข Filter
    if province:
        base_query += " AND LOWER(d.province) LIKE LOWER(%s)"
        params.append(f"%{province}%")
    
    if organization:
        base_query += " AND LOWER(d.organizations) LIKE LOWER(%s)"
        params.append(f"%{organization}%")
    
    if year_from:
        base_query += " AND d.year_start >= %s"
        params.append(year_from)

    if year_to:
        base_query += " AND d.year_end <= %s"
        params.append(year_to)
    
    if min_total_uxo is not None:
        base_query += " AND d.total_uxo >= %s"
        params.append(min_total_uxo)
    
    base_query += " ORDER BY distance ASC LIMIT %s"
    params.append(top_k)
    
    cur.execute(base_query, params)
    
    columns = [desc[0] for desc in cur.description]
    results = [dict(zip(columns, row)) for row in cur.fetchall()]
    
    cur.close()
    conn.close()
    
    return results


# ตัวอย่างการใช้งาน
if __name__ == "__main__":
    
    # ค้นหาเฉพาะแขวง Xiengkhuang ปี 2020-2023
    results = search_with_filters(
        query="large scale clearance operations",
        province="Xiengkhuang",
        year_from=2020,
        year_to=2023,
        top_k=5
    )
    
    print(f"พบ {len(results)} รายการใน Xiengkhuang (2020-2023):")
    for r in results:
        year_range = (
            f"{r['year_start']}\u2013{r['year_end']}"
            if r['year_start'] != r['year_end']
            else str(r['year_start'])
        )
        print(f"  - {r['province']} / {r['district']} | ปี {year_range} | {r['total_uxo']} UXO")
    
    print()
    
    # ค้นหาเฉพาะ MAG ที่พบ UXO มากกว่า 10 ชิ้น
    results2 = search_with_filters(
        query="bomblet clearance",
        organization="MAG",
        min_total_uxo=10,
        top_k=5
    )
    
    print(f"MAG ที่พบ UXO > 10 ชิ้น ({len(results2)} รายการ):")
    for r in results2:
        print(f"  - {r['province']} / {r['district']} / {r['village']} | {r['total_uxo']} UXO")