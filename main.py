
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import prompt
from langchain_classic.retrievers.multi_query import MultiQueryRetriever
from langchain_huggingface import HuggingFaceEmbeddings

#from langchain_community.chains import r
from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import tempfile

load_dotenv()

def load_pdf(file_path):
    data = PyPDFLoader(file_path)
    docs = data.load()
    return docs

def split_text(docs):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
    chunk_overlap=100,
    separators=["\n\n", "\n", ".", " "]
    )
    chunks = splitter.split_documents(docs)
    return chunks

def create_vector_store(chunks):
    # Initialize embeddings using Gemini
    #embeddings = GoogleGenerativeAIEmbeddings(model="gemini-embedding-2")

    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    
    vectorstore = Chroma.from_documents(documents=chunks, embedding=embeddings)
    
    return vectorstore

def extract_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            item.get("text", str(item)) if isinstance(item, dict) else str(item)
            for item in content
        )
    if isinstance(content, dict):
        return content.get("text", str(content))
    return str(content)

def filter_with_llm(chunks, query, llm):

    context = "\n\n".join([c.page_content for c in chunks])

    prompt = f"""
    You are a helpful assistant. 
    Read the following text chunks and select only the parts relevant to the query.
    Query: {query}
    Text Chunks:
    {context}

    Return a concise summary of the relevant information only.
    """
    result = llm.invoke(prompt)
    return extract_text(result.content if hasattr(result, "content") else result)


def generate_flashcards(vectorstore, query):

    retriever = vectorstore.as_retriever(search_kwargs={"k":5})
    llm = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite")

    # Step 1: Retrieve candidate chunks
    retrieved_chunks = retriever.invoke(query)

    # Step 2: Let LLM filter them
    filtered_context = filter_with_llm(retrieved_chunks, query, llm)

    # Step 3: Generate flashcard from filtered context
    prompt = f"""
    You are a flashcard generator. Based on the following relevant content:
    {filtered_context}
    Create only 1 concise flashcard in Q&A format.
    - Question: max 1 sentence
    - Answer: keep the language of the context same , you DO NOT CHANGE IT 
    - Do not repeat the same content across multiple cards.
    Topic: {query}
    """
    result = llm.invoke(prompt)
    flashcard_text = extract_text(result.content if hasattr(result, "content") else result)
    return flashcard_text
    #flashcard_text = result.content if hasattr(result, "content") else str(result)

    # # Simple split by "Q:" and "A:"
    # if "Q:" in flashcard_text and "A:" in flashcard_text:
    #     q, a = flashcard_text.split("A:", 1)
    #     question = q.replace("Q:", "").strip()
    #     answer = a.strip()
    #     return {"question": question, "answer": answer}
    # else:
    #     return {"question": query, "answer": flashcard_text}


def summarize_pdf(chunks):
    #retriever = vectorstore.as_retriever(search_kwargs={"k":10})
    llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash")  # or another summarization-capable model

    
    #all_docs = vectorstore.get_all_documents()
    context = "\n\n".join([doc.page_content for doc in chunks])
    
    prompt = f"""
    You are a summarizer. Read the following text and produce a concise summary:
    {context}
    
    Rules:
    - Keep it under 200 words
    - Preserve important facts and structure
    - Use clear, simple language
    """
    
    result = llm.invoke(prompt)
    return extract_text(result.content if hasattr(result, "content") else result)


    
app = Flask(__name__)
CORS(app) 

@app.route("/upload", methods=["POST"])
def upload_pdf():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400
    
    query = request.form.get("query") or request.json.get("query")
    if not query:
        return jsonify({"error": "No query provided"}), 400
    
    # Save file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
        file.save(tmp_file.name)
        file_path = tmp_file.name
    
    try:
        docs = load_pdf(file_path)
        chunks = split_text(docs)
        vs = create_vector_store(chunks)
        flashcard = generate_flashcards(vs,query)
        
        # if isinstance(flashcards, list):
            
        #     flashcards_json = [card.page_content for card in flashcards if hasattr(card, "page_content")]
        # else:
        #     flashcards_json = [flashcards.page_content] if hasattr(flashcards, "page_content") else [str(flashcards)]
        
        return jsonify({"flashcards": [flashcard]})
    finally:
        os.remove(file_path) 

@app.route("/summarize", methods=["POST"])
def summarize():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400
    
    #query = request.form.get("query") or (request.json.get("query") if request.json else None)
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
        file.save(tmp_file.name)
        file_path = tmp_file.name
    
    try:
        docs = load_pdf(file_path)
        chunks = split_text(docs)
        #vs = create_vector_store(chunks)
        summary = summarize_pdf(chunks)
        return jsonify({"summary": summary})
    finally:
        os.remove(file_path)


if __name__ == "__main__":
    app.run(debug=True)


