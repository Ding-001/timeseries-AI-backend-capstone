from qdrant_utils import get_qdrant_client, create_collection
from qdrant_client.http import models
from openai import OpenAI  # 新版用法
import pandas as pd
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


try:
    # 1. 读取数据（CSV 文件必须包含 text, room, ts 三列）
    df = pd.read_csv("./test_data.csv")  # ← 请确保路径正确

    # 2. 连接 Qdrant 并创建 collection
    qdrant_client = get_qdrant_client()
    create_collection(
        qdrant_client, collection_name="iaq_data", vector_size=1536)  # 1536是text-embedding-3-small的向量长度

    # 3. 初始化新版 OpenAI 客户端
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    # 4. 定义嵌入函数（注意 input 是 list）
    def get_embedding(text):
        response = openai_client.embeddings.create(
            input=[text],
            model="text-embedding-3-small"
        )
        return response.data[0].embedding

    # 5. 构造要写入 Qdrant 的点
    points = []
    for idx, row in df.iterrows():
        text = str(row['text'])
        embedding = get_embedding(text)
        metadata = {
            "room": row['room'],
            "ts": str(row['ts'])
        }
        points.append(
            models.PointStruct(
                id=idx,
                vector=embedding,
                payload=metadata
            )
        )

    # 6. 写入 Qdrant
    qdrant_client.upsert(
        collection_name="iaq_data",
        points=points
    )

    print("✅ 数据已写入 Qdrant！")

    # 7. 查询当前 Qdrant 数据量
    count = qdrant_client.count(collection_name="iaq_data", exact=True).count
    print(f"Qdrant 当前数据量: {count}")

except Exception as e:
    print(f"❌ 发生错误: {e}")
