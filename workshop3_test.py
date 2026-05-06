# workshop3_test.py — ทดสอบด้วยคำถามที่เกี่ยวกับข้อมูล UXO จริง

from rag_pipeline import rag_answer
# คำถามชุดที่ 1: คำถามทั่วไปเกี่ยวกับ UXO
questions_set1 = [
    "Which provinces in Laos have the highest number of UXO clearance activities?",
    "What types of UXO (bombs, bomblets, mines) are most commonly found?",
    "Which organizations conduct the most clearance operations?"
]

# คำถามชุดที่ 2: คำถามเฉพาะเจาะจง
questions_set2 = [
    "Tell me about UXO clearance in Xiengkhuang province",
    "What has MAG (Mines Advisory Group) done in 2020?",
    "How many beneficiaries benefited from clearance in Savannakhet?"
]

# คำถามชุดที่ 3: ภาษาไทย
questions_set3 = [
    "แขวง Xiengkhuang มีการเก็บกู้ระเบิดมากแค่ไหน?",
    "องค์กรใดทำงานในลาวมากที่สุด?",
    "มีประชาชนได้รับประโยชน์จากการเก็บกู้ระเบิดเท่าไหร่?"
]
# คำถามชุดที่ 4: ພາສາລາວ
questions_set4 = [
    "ແຂວງຊຽງຂວາງ ມີພື້ນທີ່ການເກັບກູ້ຫຼາຍປານໃດ?",
    "ອົງການໃດເຮັດວຽກຫຼາຍທີ່ສຸດ?",
    "ມີຜູ້ໄດ້ຮັບຜົນປະໂຫຍດຫຼາຍປານໃດ?"
]

print("=== ทดสอบ RAG Pipeline ===\n")
for q in questions_set4[:2]:  # ทดสอบ 2 คำถามแรก
    result = rag_answer(q)
    print(f"Q: {q}")
    print(f"A: {result['answer'][:300]}...")  # แสดง 300 ตัวอักษรแรก
    print(f"Sources: {len(result['sources'])} เอกสาร\n")