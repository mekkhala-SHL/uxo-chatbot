# app_hello.py — Chatbot แรกสุด
import chainlit as cl

@cl.on_message
async def main(message: cl.Message):
    """ฟังก์ชันนี้จะถูกเรียกทุกครั้งที่ผู้ใช้ส่งข้อความ"""
    
    # message.content คือข้อความจากผู้ใช้
    user_input = message.content
    
    # ตอบกลับ
    await cl.Message(
        content=f"คุณพูดว่า: {user_input}"
    ).send()