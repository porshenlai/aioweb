import sys, os, json, re, asyncio
from uuid import uuid4
from datetime import datetime

sys.path.insert(0,os.path.dirname(__file__))
from init import ensure_modules
ensure_modules('langchain_ollama','langchain_chroma','langchain_core','langchain_text_splitters')

from aiohttp.web import Request, Response, json_response
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

import chromadb

class RDB :
	def __init__ (self, jsdb) :
		self.DB=jsdb

	def search (self, query, k=3) :
		return self.DB
	
class ChromaDB (RDB):
	def __init__( self,
		db_folder:str,
		model:str = "embeddinggemma:latest",
		collection:str = "default",
		ollama_url:str = 'http://localhost:11434',
		chunk_size:int = 1000, chunk_overlap:int = 150
	) :
		self.Folder = db_folder # "mods/chromadb"
		self.CollectionName = collection
		# "embeddinggemma:latest" or "bge-m3" or "nomic-embed-text-v2-moe" or "nomic-embed-text"
		self.Embeddings = OllamaEmbeddings(
			model=model,
			base_url = ollama_url
		)
		self.ChunkSize = 1000
		self.ChunkOverlap = 150
		self.DB = Chroma(
			persist_directory = self.Folder,
			embedding_function = self.Embeddings,
			collection_name = self.CollectionName
		)

	def addRSS (self, filename) :
		docs = []
		with open(filename, "r", encoding="utf-8") as f:
			for doc in json.load(f) :
				page_content = (
					f"Title: {doc.get('title', '')}\nSummary:"
					f" {doc.get('summary', '')}"
				)
				metadata = {
					"source": doc.get("source", "Unknown"),
					"link": doc.get("link", ""),
					"published": doc.get("published", ""),
				}
				docs.append(Document(
					page_content=page_content,
					metadata=metadata
				))
		if len(docs) <= 0 : return
		self.addDocs (docs)

	def addDocs (self, documents) :
		chunks = RecursiveCharacterTextSplitter (
			chunk_size=self.ChunkSize, chunk_overlap=self.ChunkOverlap
		).split_documents( documents )

		self.DB = Chroma.from_documents (
			documents = chunks,
			embedding = self.Embeddings,
			collection_name = self.CollectionName,
			persist_directory = self.Folder
		)

	def search (self, query, k=0) :
		docs = {}
		if k > 0 :
			aa = self.DB.similarity_search(query, k=k)
		else :
			aa = []
			for a,s in self.DB.similarity_search_with_score(query, k=10) :
				print("Score is ",s)
				aa.append(a)
		for a in aa :
			k=a.metadata['source']+'_'+a.metadata['link']
			docs[k] = a.page_content
		return docs

if __name__ == '__main__' :
	DB = ChromaDB(
		os.path.join(os.getcwd(), "mods/test"),
		ollama_url = "http://140.131.77.179:11434"
	)

	for a in sys.argv[1:] :
		DB.addRSS(a)

	query = "Federal Reserve interest rates or inflation"
	print(DB.search(query, k=0))
