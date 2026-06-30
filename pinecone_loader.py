import os

from dotenv import load_dotenv

from pinecone import Pinecone

from sentence_transformers import SentenceTransformer

from pypdf import PdfReader

from docx import Document

from langchain_text_splitters import RecursiveCharacterTextSplitter


# ====================================
# LOAD ENV
# ====================================

load_dotenv()
import os

print("Current Directory:", os.getcwd())
print("API Key:", os.getenv("PINECONE_API_KEY"))

import os

print("Current folder:", os.getcwd())
print("API Key:", os.getenv("PINECONE_API_KEY"))

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")


# ====================================
# CONNECT TO PINECONE
# ====================================

pc = Pinecone(api_key=PINECONE_API_KEY)

index = pc.Index("fraud-rag")


# ====================================
# LOAD EMBEDDING MODEL
# ====================================

model = SentenceTransformer(
    "BAAI/bge-small-en-v1.5"
)

print("Embedding model loaded")


# ====================================
# READ PDF
# ====================================

def read_pdf(path):

    text = ""

    reader = PdfReader(path)

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text += page_text + "\n"

    return text


# ====================================
# READ DOCX
# ====================================

def read_docx(path):

    doc = Document(path)

    text = ""

    for para in doc.paragraphs:

        text += para.text + "\n"

    return text


# ====================================
# LOAD DOCUMENTS
# ====================================

fatf_text = read_pdf(
    "rag_docs/FATF.pdf"
)

fraud_text = read_pdf(
    "rag_docs/50Cases.pdf"
)

print("Documents loaded")


# ====================================
# COMBINE TEXT
# ====================================

all_text = fatf_text + "\n" + fraud_text


# ====================================
# CHUNKING
# ====================================

splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)

chunks = splitter.split_text(
    all_text
)

print(
    f"Total Chunks: {len(chunks)}"
)


# ====================================
# CREATE EMBEDDINGS
# ====================================

vectors = []

for i, chunk in enumerate(chunks):

    embedding = model.encode(
        chunk
    ).tolist()

    vectors.append(
        {
            "id": f"chunk-{i}",

            "values": embedding,

            "metadata": {
                "text": chunk
            }
        }
    )


print(
    f"Generated {len(vectors)} vectors"
)


# ====================================
# UPLOAD TO PINECONE
# ====================================

batch_size = 100

for i in range(
    0,
    len(vectors),
    batch_size
):

    batch = vectors[
        i:i + batch_size
    ]

    index.upsert(
        vectors=batch
    )

    print(
        f"Uploaded batch {i}"
    )


print(
    "Upload completed"
)