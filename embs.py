from langchain_community.vectorstores import Qdrant
from langchain_mistralai.embeddings import MistralAIEmbeddings
import pandas as pd
import numpy as np
import json
from qdrant_client import QdrantClient, AsyncQdrantClient, models
from qdrant_client.models import PointStruct
from qdrant_client.http.models import PayloadSchemaType, KeywordIndexParams
from tqdm import tqdm
import separate_chunks
from dotenv import load_dotenv
load_dotenv()

embeddings = MistralAIEmbeddings(
    model="mistral-embed",
)

def clear_db(client, collection):
    '''
    Функция очищает указанное хранилище без его удаления
    :param client: клиент Qdrant
    :param collection: имя коллекции
    :param vSize: размер вектора коллекции

    '''
    try:
        vSize = client.get_collection(collection_name=collection).config.params.vectors.size

        client.delete_collection(collection_name=collection)

        # Создание новой коллекции
        client.create_collection(
            collection_name = collection_name,
            vectors_config = models.VectorParams(
                size = vSize, distance = models.Distance.COSINE
            )
        )
    except Exception as e:
        print(f'Something went wrong: {e}')


def db_from_chunks(chunks_path, client, collection,
                   embeddings, new_collection = False,
                   update = False):
    """
    Функция для выгрузки чанков в базу данных. Указываем chunks_path, client и название хранилища:
    - expert_data - хранилище с чанками и информацией о них (С ЭМБЕДДИНГАМИ)
    - format - информация о форматах параметров для subtopics (БЕЗ ЭМБЕДДИНГОВ)

    :param chunks_path: путь к json с чанками
    :param client: клиент Qdrant
    :param collection: имя коллекции
    :param embeddings: используемые эмбеддинги
    :param new_collection: True, если нужно создать новое хранилище в БД, False,
    если оно уже существует (на 10.10.2025 существуют expert_data и format)
    :param update: индикатор для перезаписи чанков. True, если нужно дополнить хранилище, False,
    если нужно перезаписать все чанки

    """
    try:
        with open(chunks_path, 'r', encoding='utf-8') as file:
            chunks = json.load(file)

        chunks_to_embed = [d for d in chunks if d['type'] != 'Format']

        vectors = []
        for id, chunk in tqdm(enumerate(chunks_to_embed)):
            vectors.append(
                PointStruct(
                    id=id,
                    vector=np.array(embeddings.embed_query(chunk['text'])),
                    payload=chunk
                ))

        if new_collection:
            vSize = len(vectors[0].vector)

            client.create_collection(
                collection_name=collection,
                vectors_config=models.VectorParams(
                    size=vSize, distance=models.Distance.COSINE
                )
            )

        if not update:
            clear_db(client, collection)
            vSize = len(vectors[0].vector)

            client.create_collection(
                collection_name=collection,
                vectors_config=models.VectorParams(
                    size=vSize, distance=models.Distance.COSINE
                )
            )

        client.upsert(
            collection_name=collection,
            points=vectors
        )

        fields = list(chunks[0].keys())
        fields.remove('text')

        for field in fields:
            client.create_payload_index(
                collection_name=collection,
                field_name=field,
                field_schema="keyword"
            )
    except Exception as e:
        print(f'Could not add information to DB: {e}')

def db_no_vectors(chunks_path, client, collection, new_collection = False, update = False):
    """
    Функция для выгрузки информации в базу данных БЕЗ СОЗДАНИЯ ЭМБЕДДИНГОВ.
    Указываем chunks_path, client и название хранилища:
    - expert_data - хранилище с чанками и информацией о них (С ЭМБЕДДИНГАМИ)
    - format - информация о форматах параметров для subtopics (БЕЗ ЭМБЕДДИНГОВ)

    :param chunks_path: путь к json с чанками
    :param client: клиент Qdrant
    :param collection: имя коллекции
    :param new_collection: True, если нужно создать новое хранилище в БД, False,
    если оно уже существует (на 10.10.2025 существуют expert_data и format)
    :param update: индикатор для перезаписи чанков. True, если нужно дополнить хранилище, False,
    если нужно перезаписать все чанки
    """
    try:
        with open(chunks_path, 'r', encoding='utf-8') as file:
            chunks = json.load(file)

        points = []
        for id, chunk in enumerate(chunks):
            points.append(
                PointStruct(
                    id=id,
                    vector = [1],
                    payload=chunk
                ))

        if new_collection:
            vSize = len(points[0].vector)

            client.create_collection(
                collection_name=collection,
                vectors_config=models.VectorParams(
                    size=vSize, distance=models.Distance.COSINE
                )
            )
        if not update:
            clear_db(client, collection)
            vSize = len(vectors[0].vector)

            client.create_collection(
                collection_name=collection,
                vectors_config=models.VectorParams(
                    size=vSize, distance=models.Distance.COSINE
                )
            )

        client.upsert(
            collection_name=collection,
            points=points
        )

        fields = list(chunks[0].keys())
        fields.remove('text')

        for field in fields:
            client.create_payload_index(
                collection_name=collection,
                field_name=field,
                field_schema="keyword"
            )
    except Exception as e:
        print(f'Could not add information to DB: {e}')

######################### QDRANT WORK ################################

qdrant_api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3MiOiJtIn0.G2D4LXpNtwF_GaDS99Qvj8ZfpgYNceZsrOTCQmPAEDU'
qdrant_url = "https://6d5eaa1f-d15d-4690-bad4-ee78cbfa1651.us-east4-0.gcp.cloud.qdrant.io"

#qdrant_api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3MiOiJtIn0.BmztoOXEahTj4QDfgk0adHKBgafiqziHFBNHzlUCCbk'
#qdrant_url = 'https://node-0-84584018-66e2-423d-8184-12d906aa88da.eu-central-1-0.aws.cloud.qdrant.io'

qdrant = QdrantClient(
    url = qdrant_url,
    api_key = qdrant_api_key,
    check_compatibility=False,
    verify = False
)

#clear_db(qdrant, 'expert_data')
#clear_db(qdrant, 'format')

db_from_chunks('chunks.json', qdrant, 'expert_data', embeddings)
db_no_vectors('format.json', qdrant, 'format')
