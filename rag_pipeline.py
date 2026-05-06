# rag_pipeline.py
from openai import OpenAI
from embedding_utils import get_embedding
from similarity_search import search_similar
from advanced_search import search_with_filters
from dotenv import load_dotenv
import os

load_dotenv()

client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

# =========================================
# ฟังก์ชันหลัก 3 ตัวที่ RAG ต้องการ
# =========================================

def get_embedding_for_query(query: str) -> list[float]:
    """
    Step 1: แปลง Query เป็น Embedding Vector
    (ใช้ฟังก์ชันเดียวกับที่สร้าง Embedding ของเอกสาร)
    """
    return get_embedding(query)


def search_relevant_documents(query: str, top_k: int = 5) -> list[dict]:
    """
    Step 2: ค้นหาเอกสารที่เกี่ยวข้องกับ Query มากที่สุด
    
    Args:
        query: คำถามจากผู้ใช้
        top_k: จำนวนเอกสารที่ต้องการดึงมา
    
    Returns:
        list[dict]: รายการเอกสารที่เกี่ยวข้อง
    """
    return search_similar(query, top_k=top_k)


def build_context(documents: list[dict]) -> str:
    """
    Step 3: สร้าง Context จากเอกสารที่ค้นพบ
    
    Args:
        documents: รายการเอกสารจาก search_relevant_documents()
    
    Returns:
        str: บริบทที่รวมกันแล้ว
    """
    if not documents:
        return "ไม่พบข้อมูลที่เกี่ยวข้อง"
    
    context_parts = []
    for i, doc in enumerate(documents, 1):
        part = f"""[เอกสาร {i}]
จำนวนกิจกรรม: {doc.get('activity_count', 0)} ครั้ง
แขวง: {doc['province']} | เมือง: {doc['district']}
องค์กร: {doc.get('organizations', 'N/A')}
ช่วงปี: {doc.get('year_start', '')}–{doc.get('year_end', '')}
ข้อมูล: {doc['content_text']}
"""
        context_parts.append(part)
    
    return "\n".join(context_parts)


def generate_answer(query: str, context: str, chat_history: list = None) -> str:
    """
    Step 4: ให้ AI สร้างคำตอบโดยอ้างอิงบริบท
    
    Args:
        query: คำถามจากผู้ใช้
        context: บริบทที่ดึงมาจากฐานข้อมูล
        chat_history: ประวัติการสนทนา (สำหรับ Multi-turn)
    
    Returns:
        str: คำตอบจาก AI
    """
    # System Prompt — กำหนดบทบาทและวิธีตอบของ AI
    system_prompt = """คุณคือผู้ช่วยนักวิเคราะห์ข้อมูล UXO (Unexploded Ordnance) ของ NRA ลาว

บทบาทของคุณ:
- ตอบคำถามโดยอ้างอิงข้อมูลจาก NRA เท่านั้น
- ถ้าข้อมูลในบริบทไม่เพียงพอ ให้บอกว่าไม่มีข้อมูลเพียงพอ
- ตอบทั้งภาษาไทยและภาษาอังกฤษได้
- อ้างอิงแหล่งข้อมูลเสมอ (เช่น แขวง องค์กร ปีที่ดำเนินการ)
- ถ้ามีตัวเลข ให้แสดงตัวเลขที่ชัดเจน
- ห้ามสร้างข้อมูลที่ไม่มีในบริบทขึ้นมา (No Hallucination)
- ถ้าคำถามไม่เกี่ยวข้องกับ UXO หรือการเก็บกู้ระเบิด เช่น คณิตศาสตร์ ทั่วไป หรือไม่เกี่ยวกับข้อมูล NRA ให้ตอบสุภาพว่าคุณเชี่ยวชาญเฉพาะข้อมูล UXO ของ NRA ลาว และแนะนำให้ถามคำถามเกี่ยวกับ UXO แทน"""

    # สร้าง Messages สำหรับส่งให้ OpenAI
    messages = [{"role": "system", "content": system_prompt}]
    
    # เพิ่มประวัติการสนทนา (ถ้ามี)
    if chat_history:
        messages.extend(chat_history)
    
    # เพิ่ม User Message พร้อม Context
    user_message = f"""บริบทข้อมูลจากฐานข้อมูล NRA:
{context}

คำถาม: {query}

กรุณาตอบคำถามโดยอ้างอิงข้อมูลจากบริบทด้านบน"""
    
    messages.append({"role": "user", "content": user_message})
    
    # เรียก OpenAI API
    response = client.chat.completions.create(
        model="gpt-4o-mini",  # ใช้ gpt-4o-mini ประหยัดค่าใช้จ่าย
        messages=messages,
        temperature=0.1,      # ค่าต่ำ = ตอบสม่ำเสมอ ไม่สร้างเพ้อฝัน
        max_tokens=1000
    )
    
    return response.choices[0].message.content


def rag_answer(query: str, top_k: int = 5, chat_history: list = None) -> dict:
    """
    ฟังก์ชันหลัก: รวม RAG Pipeline ทั้งหมด
    
    Args:
        query: คำถามจากผู้ใช้
        top_k: จำนวนเอกสารที่ดึงมาเป็นบริบท
        chat_history: ประวัติการสนทนา
    
    Returns:
        dict: {answer, sources, query}
    """
    # Step 2: ค้นหาเอกสาร
    documents = search_relevant_documents(query, top_k=top_k)
    
    # Step 3: สร้าง Context
    context = build_context(documents)
    
    # Step 4: สร้างคำตอบ
    answer = generate_answer(query, context, chat_history)
    
    # รวบรวม Sources สำหรับแสดงผู้ใช้
    sources = [
        {
            "province":       doc.get('province', 'N/A'),
            "district":       doc.get('district', 'N/A'),
            "village":        doc.get('village', 'N/A'),
            "organizations":  doc.get('organizations', 'N/A'),
            "year_start":     doc.get('year_start', ''),
            "year_end":       doc.get('year_end', ''),
            "activity_count": doc.get('activity_count', 0),
            "distance":       doc.get('distance', 0)
        }
        for doc in documents
    ]
    
    return {
        "query":        query,
        "answer":       answer,
        "sources":      sources,
        "context_used": context,
        "mode":         "rag"
    }


def rag_answer_with_filters(
    query: str,
    province: str = None,
    organization: str = None,
    year_from: int = None,
    year_to: int = None,
    top_k: int = 5,
    chat_history: list = None
) -> dict:
    """
    RAG Pipeline ที่รองรับ Metadata Filter
    """
    documents = search_with_filters(
        query=query,
        province=province,
        organization=organization,
        year_from=year_from,
        year_to=year_to,
        top_k=top_k
    )

    context = build_context(documents)
    answer = generate_answer(query, context, chat_history)

    sources = [
        {
            "province":       doc.get('province', 'N/A'),
            "district":       doc.get('district', 'N/A'),
            "village":        doc.get('village', 'N/A'),
            "organizations":  doc.get('organizations', 'N/A'),
            "year_start":     doc.get('year_start', ''),
            "year_end":       doc.get('year_end', ''),
            "activity_count": doc.get('activity_count', 0),
            "distance":       doc.get('distance', 0)
        }
        for doc in documents
    ]

    return {
        "query":        query,
        "answer":       answer,
        "sources":      sources,
        "context_used": context,
        "mode":         "rag_filtered"
    }


# ทดสอบ
if __name__ == "__main__":
    # ทดสอบ RAG Pipeline
    test_queries = [
        "Which province in Laos has the most UXO clearance activities?",
        "What organizations are working on UXO clearance?",
        "แขวงไหนในลาวได้รับการเคลียร์ระเบิดมากที่สุด?"
    ]
    
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"❓ คำถาม: {query}")
        print('='*60)
        
        result = rag_answer(query, top_k=5)
        
        print(f"\n💬 คำตอบ:\n{result['answer']}")
        print(f"\n📚 แหล่งข้อมูล ({len(result['sources'])} รายการ):")
        for s in result['sources']:
            year_range = (
                f"{s['year_start']}\u2013{s['year_end']}"
                if s['year_start'] != s['year_end']
                else str(s['year_start'])
            )
            print(f"  - {s['province']} / {s['district']} | {s['organizations']} | ปี {year_range}")