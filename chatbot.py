# chatbot.py — UXO AI Chatbot ด้วย Chainlit
import chainlit as cl
from rag_pipeline import rag_answer

# =========================================
# Event Handlers ของ Chainlit
# =========================================

@cl.on_chat_start
async def on_chat_start():
    """ทำงานเมื่อผู้ใช้เริ่มการสนทนาใหม่"""
    
    # เก็บ chat history ไว้ใน session
    cl.user_session.set("chat_history", [])
    
    # ส่งข้อความต้อนรับ
    await cl.Message(
        content="""# 🌏 NRA UXO AI Chatbot

ยินดีต้อนรับสู่ระบบ AI ถาม-ตอบข้อมูล UXO ของ NRA ลาว!

ฉันสามารถตอบคำถามเกี่ยวกับ:
- 📍 พื้นที่เก็บกู้ระเบิดทั่วลาว
- 🏢 องค์กรที่ดำเนินการเก็บกู้
- 📊 สถิติและตัวเลขการปฏิบัติการ
- 👥 จำนวนประชาชนที่ได้รับประโยชน์

**ตัวอย่างคำถาม:**
- "Which province has the most UXO clearance?"
- "แขวงไหนมีการเก็บกู้ระเบิดมากที่สุด?"
- "What has MAG done in Xiengkhuang?"

ถามได้เลยครับ! 🤖
"""
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """ทำงานทุกครั้งที่ผู้ใช้ส่งข้อความ"""
    
    user_query = message.content
    
    # ดึง Chat History จาก Session
    chat_history = cl.user_session.get("chat_history", [])
    
    # แสดง Thinking indicator
    async with cl.Step(name="🔍 กำลังค้นหาข้อมูล...") as step:
        step.output = f"กำลังค้นหาข้อมูลที่เกี่ยวข้องกับ: '{user_query}'"
    
    # เรียก RAG Pipeline
    try:
        result = rag_answer(
            query=user_query,
            top_k=5,
            chat_history=chat_history
        )
        
        answer = result['answer']
        sources = result['sources']
        
        # สร้าง Sources Text
        sources_text = ""
        if sources:
            sources_text = "\n\n---\n**📚 แหล่งข้อมูล:**\n"
            for i, s in enumerate(sources[:3], 1):  # แสดงแค่ 3 อันแรก
                year_range = (
                    f"{s['year_start']}\u2013{s['year_end']}"
                    if s.get('year_start') != s.get('year_end')
                    else str(s.get('year_start', 'N/A'))
                )
                sources_text += f"{i}. {s['province']} / {s['district']} | {s['organizations']} | ปี {year_range}\n"
        
        # ส่งคำตอบ
        await cl.Message(
            content=answer + sources_text
        ).send()
        
        # อัพเดต Chat History
        chat_history.append({"role": "user", "content": user_query})
        chat_history.append({"role": "assistant", "content": answer})
        
        # เก็บแค่ 10 รอบล่าสุด (เพื่อไม่ให้ Context เกิน)
        if len(chat_history) > 20:
            chat_history = chat_history[-20:]
        
        cl.user_session.set("chat_history", chat_history)
        
    except Exception as e:
        await cl.Message(
            content=f"❌ เกิดข้อผิดพลาด: {str(e)}\n\nกรุณาลองใหม่อีกครั้ง"
        ).send()
