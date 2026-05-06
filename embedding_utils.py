# embedding_utils.py
from openai import OpenAI
from dotenv import load_dotenv
import os
import time

load_dotenv()
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

def get_embedding(text: str, model: str = "text-embedding-3-small") -> list[float]:
    """แปลงข้อความเป็น Embedding Vector"""
    text = text.replace("\n", " ").strip()
    if not text:
        raise ValueError("ข้อความต้องไม่ว่างเปล่า")

    response = client.embeddings.create(input=text, model=model)
    return response.data[0].embedding

# ทดสอบ
if __name__ == "__main__":
    text = "UXO clearance in Xiengkhuang province, many bomblets found"
    emb = get_embedding(text)
    print(f"✅ Vector size: {len(emb)} dimensions")
    print(f"Sample values: {emb[:5]}")