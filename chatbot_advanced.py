# chatbot_advanced.py — เพิ่ม Filter UI
import chainlit as cl
from rag_pipeline import rag_answer_with_filters

@cl.on_chat_start
async def on_chat_start():
    # เก็บ filter settings ใน session
    cl.user_session.set("filters", {
        "province": None,
        "organization": None,
        "year_from": None,
        "year_to": None
    })
    cl.user_session.set("chat_history", [])
    
    # แสดง Welcome + Filter Instructions
    await cl.Message(content="""# The HalfSongBrand AI chatbot

คุณสามารถกรองข้อมูลได้โดยเพิ่ม Filter ในคำถาม:

**ตัวอย่าง:**
- "ใน Xiengkhuang: แขวงไหนมีการเก็บกู้มากที่สุด?"
- "MAG เท่านั้น: มีการปฏิบัติการกี่ครั้ง?"
- "ปี 2020-2023: มีการเปลี่ยนแปลงอะไรบ้าง?"

หรือถามโดยตรงได้เลย!
""").send()


GREETINGS = ['สวัสดี', 'hello', 'hi', 'hey', 'สวัสดีครับ', 'สวัสดีค่ะ', 'ดีครับ', 'ดีค่ะ', 'หวัดดี']

@cl.on_message
async def on_message(message: cl.Message):
    user_query = message.content
    
    # ตรวจสอบว่าเป็นการทักทายหรือเปล่า
    if user_query.strip().lower() in GREETINGS or user_query.strip() in GREETINGS:
        await cl.Message(content="สวัสดีครับ! 😊 มีอะไรให้ช่วยเกี่ยวกับข้อมูล UXO ไหมครับ?\nลองถามเช่น: 'Xiengkhuang มีการเก็บกู้ทั้งหมดกี่ครั้ง?' หรือ 'MAG ทำงานที่ไหนบ้าง?'").send()
        return

    # ตรวจสอบว่ามีการระบุ Filter ในคำถามไหม
    filters = extract_filters_from_query(user_query)
    
    # ดึง chat history จาก session
    chat_history = cl.user_session.get("chat_history", [])

    async with cl.Step(name="🔍 กำลังค้นหาข้อมูล...") as step:
        step.output = f"ค้นหา: '{user_query}'"

    try:
        result = rag_answer_with_filters(
            query=user_query,
            province=filters.get('province'),
            organization=filters.get('organization'),
            year_from=filters.get('year_from'),
            year_to=filters.get('year_to'),
            top_k=5,
            chat_history=chat_history
        )

        answer = result['answer']
        sources = result['sources']

        # แสดง filter ที่ใช้งาน
        filter_info = []
        if filters.get('province'):
            filter_info.append(f"แขวง: {filters['province']}")
        if filters.get('organization'):
            filter_info.append(f"องค์กร: {filters['organization']}")
        if filters.get('year_from'):
            filter_info.append(f"ปี: {filters['year_from']}–{filters.get('year_to', filters['year_from'])}")

        sources_text = ""
        if sources:
            sources_text = "\n\n---\n**📚 แหล่งข้อมูล:**\n"
            for i, s in enumerate(sources[:3], 1):
                year_range = (
                    f"{s['year_start']}–{s['year_end']}"
                    if s.get('year_start') != s.get('year_end')
                    else str(s.get('year_start', 'N/A'))
                )
                sources_text += f"{i}. {s['province']} / {s['district']} | {s['organizations']} | ปี {year_range}\n"

        if filter_info:
            sources_text += f"\n*กรองตาม: {', '.join(filter_info)}*"

        await cl.Message(content=answer + sources_text).send()

        # อัพเดต chat history
        chat_history.append({"role": "user", "content": user_query})
        chat_history.append({"role": "assistant", "content": answer})
        cl.user_session.set("chat_history", chat_history[-10:])

    except Exception as e:
        await cl.Message(content=f"เกิดข้อผิดพลาด: {str(e)}").send()


def extract_filters_from_query(query: str) -> dict:
    """
    ตรวจจับ Filter จากภาษาธรรมชาติในคำถาม
    (ใช้ Rule-based สำหรับ Workshop นี้)
    """
    filters = {}
    query_lower = query.lower()
    
    # ตรวจหาชื่อแขวง
    provinces = ['xiengkhuang', 'savannakhet', 'champasak', 'huaphanh',
                 'khammouane', 'attapeu', 'sekong', 'phongsaly', 'luangprabang',
                 'vientiane', 'xaisomboun', 'bokeo', 'oudomxay', 'houaphanh']
    
    for province in provinces:
        if province in query_lower:
            filters['province'] = province.capitalize()
            break
    
    # ตรวจหาชื่อองค์กร
    if 'mag' in query_lower:
        filters['organization'] = 'MAG'
    elif 'halo' in query_lower:
        filters['organization'] = 'HALO'
    elif 'uxo lao' in query_lower:
        filters['organization'] = 'UXO Lao'
    elif 'npa' in query_lower:
        filters['organization'] = 'NPA'
    
    # ตรวจหาปี (แบบง่าย)
    import re
    years = re.findall(r'\b(20\d\d)\b', query)
    if len(years) >= 2:
        filters['year_from'] = int(min(years))
        filters['year_to'] = int(max(years))
    elif len(years) == 1:
        filters['year_from'] = int(years[0])
        filters['year_to'] = int(years[0])
    
    return filters