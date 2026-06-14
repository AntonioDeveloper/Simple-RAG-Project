from pathlib import Path

import gradio as gr
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


BASE_DIR = Path(__file__).resolve().parent
PDF_FILE = BASE_DIR / "TechCorp_Official_Employee_Handbook.pdf"
CHROMA_DIR = BASE_DIR / "chroma_db"


load_dotenv(BASE_DIR / ".env")

print("Loading PDF document...")
loader = PyPDFLoader(str(PDF_FILE))
document = loader.load()

print("Chunking text...")
text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
chunks = text_splitter.split_documents(document)

print("Creating vector database...")
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
vector_db = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    persist_directory=str(CHROMA_DIR),
)
retriever = vector_db.as_retriever(search_kwargs={"k": 2})

template = """
Use the following pieces of retrieved context to answer the question.
If you don't know the answer, just say that you don't know.
Use three sentences maximum and keep the answer concise.

Context: {context}

Question: {question}

Answer:
"""
prompt = PromptTemplate.from_template(template)
llm = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", temperature=0)

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)


rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | llm
)


def ask_pdf(user_question):
    if not user_question or not user_question.strip():
        return "Digite uma pergunta sobre o PDF."

    response = rag_chain.invoke(user_question)
    if isinstance(response.content, list):
        return response.content[0]["text"]
    return response.content


demo = gr.Interface(
    fn=ask_pdf,
    inputs=gr.Textbox(lines=2, placeholder="Ask a question about the PDF..."),
    outputs="text",
    title="PDF Chatbot",
    description="Faça perguntas sobre o PDF carregado no projeto.",
)


if __name__ == "__main__":
    demo.launch()
