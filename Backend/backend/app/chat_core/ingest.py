import pandas as pd
import os
from openai import OpenAI
from qdrant_client.http import models
from app.chat_core.qdrant_utils import get_qdrant_client, create_collection

EMBEDDING_MODEL = "text-embedding-3-small"


def aggregate_to_hourly(df: pd.DataFrame) -> pd.DataFrame:
    """
    aggregate 15-minute long table data to 1-hour granularity, group by time, room, metric, and take the average of each hour
    input df must contain columns: ts, space, metric, value
    return aggregated DataFrame, ts is the hour
    """
    df = df.copy()
    # ensure ts is datetime type
    df['ts'] = pd.to_datetime(df['ts'])
    # round ts down to hour
    df['ts_hour'] = df['ts'].dt.floor('H')
    # group by time, room, metric and take the average of each hour
    agg_df = df.groupby(['ts_hour', 'space', 'metric'],
                        as_index=False)['value'].mean()
    # rename ts_hour to ts
    agg_df = agg_df.rename(columns={'ts_hour': 'ts'})

    return agg_df


try:
    # 1. read data (csv file must contain text column, room and ts are optional)
    df = pd.read_csv("./test_data.csv")

    # 2. connect qdrant and create collection
    qdrant_client = get_qdrant_client()
    create_collection(
        qdrant_client, collection_name="iaq_data", vector_size=1536)  # 1536 is the vector length of text-embedding-3-small

    # 3. initialize new openai client
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    # 4. define embedding function (input is list)

    def get_embedding(text):
        response = openai_client.embeddings.create(
            input=[text],
            model=EMBEDDING_MODEL
        )
        return response.data[0].embedding

    # 5. construct points to write to qdrant
    points = []
    for idx, row in df.iterrows():
        text = str(row['text'])
        embedding = get_embedding(text)

        # build metadata, room and ts are optional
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

    # 6. write to qdrant
    qdrant_client.upsert(
        collection_name="iaq_data",
        points=points
    )

    # 7. query qdrant data count
    count = qdrant_client.count(collection_name="iaq_data", exact=True).count
    print(f"qdrant current data count: {count}")

except Exception as e:
    print(f"error: {e}")
