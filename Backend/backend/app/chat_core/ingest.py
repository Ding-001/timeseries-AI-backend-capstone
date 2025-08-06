import pandas as pd
import os
from openai import OpenAI  # 新版用法
from qdrant_client.http import models
from app.chat_core.qdrant_utils import get_qdrant_client, create_collection

# 顶部统一管理
EMBEDDING_MODEL = "text-embedding-3-small"


def aggregate_to_hourly(df: pd.DataFrame) -> pd.DataFrame:
    """
    将15分钟粒度的长表数据聚合为1小时粒度，按时间、房间、属性分组，取每小时的均值。
    输入df需包含列：ts, space, metric, value
    返回聚合后的DataFrame，ts为每小时整点。
    """
    df = df.copy()
    # 确保ts为datetime类型
    df['ts'] = pd.to_datetime(df['ts'])
    # 将ts向下取整到小时
    df['ts_hour'] = df['ts'].dt.floor('H')
    # 按小时、房间、属性分组聚合
    agg_df = df.groupby(['ts_hour', 'space', 'metric'],
                        as_index=False)['value'].mean()
    # 重命名ts_hour为ts
    agg_df = agg_df.rename(columns={'ts_hour': 'ts'})
    return agg_df

# 示例用法：
# df = pd.read_csv('your_long_table.csv')
# hourly_df = aggregate_to_hourly(df)
# hourly_df.to_csv('hourly_long_table.csv', index=False)


try:
    # 1. 读取数据（CSV 文件必须包含 text 列，room 和 ts 可选）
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
            model=EMBEDDING_MODEL
        )
        return response.data[0].embedding

    # 5. 构造要写入 Qdrant 的点
    points = []
    for idx, row in df.iterrows():
        text = str(row['text'])
        embedding = get_embedding(text)
        
        # 构建metadata，room和ts为可选
        metadata = {"text": text}
        if 'room' in df.columns:
            metadata["room"] = str(row['room'])
        if 'ts' in df.columns:
            metadata["ts"] = str(row['ts'])
        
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
