#mod# langchain_ollama

import sys, os, asyncio
from uuid import uuid4

from datetime import datetime
import json

sys.path.insert(0,os.path.dirname(__file__))
from init import ensure_modules
ensure_modules('aiohttp','langchain_ollama','langchain_chroma','langchain_core','langchain_text_splitters')

from aiohttp.web import Request, Response, json_response
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

class RefDB :
	def __init__ (self, jsdb) :
		self.DB=jsdb

	async def search (self, query, k=4) :
		return self.DB
	
class RAGDB (RefDB):
	def __init__(self, db_folder:str, model:str="embeddinggemma:latest", base_url:str='http://localhost:11434') :
		self.Folder = db_folder # "mods/chromadb"
		# "embeddinggemma:latest" or "bge-m3" or "nomic-embed-text-v2-moe" or "nomic-embed-text"
		self.Embeddings = OllamaEmbeddings(
			model=model,
			base_url = base_url
		)
		self.Store = Chroma(
			persist_directory = self.Folder,
			embedding_function = self.Embeddings
		)

	async def train_RSSJson (self, filename):
		# 1. Load articles as LangChain Documents
		docs = []
		with open(filename, "r", encoding="utf-8") as f:
			articles = json.load(f)
			for article in articles:
				page_content = (
					f"Title: {article.get('title', '')}\nSummary:"
					f" {article.get('summary', '')}"
				)
				metadata = {
					"source": article.get("source", "Unknown"),
					"link": article.get("link", ""),
					"published": article.get("published", ""),
				}
				docs.append(Document(
					page_content=page_content,
					metadata=metadata
				))
		if len(docs) <= 0 : return

		# Split text into chunks
		split_docs = RecursiveCharacterTextSplitter(
			chunk_size=1000, chunk_overlap=150
		).split_documents( docs )

  		# Create and persist the ChromaDB database
		await self.train_chunks (split_docs, 'daily_finance_news')

	async def train_chunks (self, chunks, name=None) :
		self.Store = Chroma.from_documents(
			documents = chunks,
			embedding = self.Embeddings,
			collection_name = name or self.Folder,
			persist_directory = self.Folder
		)

	async def search (self, query, k=1) :
		# 進行檢索
		return self.Store.similarity_search(query, k=1) if self.Store else []

class Chat :
	def __init__(self, sid) :
		# C.Atts.append(durl)
		# C.Refs.append(db)
		# C.Hint.append((True|False, msg))

		self.I = sid;
		self.R = "" 			# recent response
		self.S = "initializing" # status
		self.Hist = []			# chat history
		self.Atts = []			# attachments
		self.Refs = []			# references # q.startswith('chromadb:') :
		self.Hint = [] 			# hints
								# ('system','response in markdown language')
		self.MaxToken = 2000

	async def getRequest (self, question:str) -> str :
		msg = []
		if self.S != 'prepared' : raise Exception('state',f'state has to be prepared, not {self.S}')

		# Histroy
		for c,t in self.Hist :
			msg.append(HumanMessage(content=t) if c else AIMessage(content=t))

		# Attachments
		for att in self.Atts :
			msg.append({"type":"image_url", "image_url":att})

		# References
		dba,dbs,count = {},"",1
		for db in self.Refs :
			db = await db.search(question) # TODO add k=? to control the number of references
			for k in db : dba[k] = db[k]
		for k in dba :
			dbs += f'<doc index="{count}" source="{k}">{dba[k]}</doc>'
			count += 1
		if dbs :
			msg.append(HumanMessage('<context>'+dbs+'</context>'))

		# Question
		msg.append(HumanMessage('<question>'+question+'</question>'))
		self.Hist.append((True,question));

		# System Message
		for hint in self.Hint :
			msg.append(SystemMessage(content=hint))
		msg.append(SystemMessage(content='請根據<context>標籤內資訊回答<question>的問題' if dbs else '請回答<question>標籤內的問題'))

		for dbg in msg :
			print(dbg)

		return msg

	def flushResponse (self) :
		if self.R : 
			self.Hist.append((False,self.R))
		self.S = "done"

class WBModule ():
	def __init__(self, model:str, base_url:str) :
		self.OllamaURL = base_url
		self.Worker = ChatOllama(
			model = model,
			# validate_model_on_init=True,
			# temperature=0.8,
			# num_predict=256,
			base_url = base_url
		)
		# a dictionary to map session to Chat instance
		self.Sessions: dict[str,Chat] = {}

	async def stream_ollama_to_cache(self, sid:str, question:str):
		try:
			S = self.Sessions.get(sid,None)
			if not S : raise Exception('bug','session not available')

			req = await S.getRequest(question)
			S.S,S.R = "generating",""
			async for chunk in self.Worker.astream(req):
				if chunk.content:
					S.R += str(chunk.content)
				if chunk.response_metadata:
					M=chunk.response_metadata;
					if (M["prompt_eval_count"]+M["eval_count"]) > S.MaxToken :
						S.Hist = S.Hist[2:]
			S.flushResponse()
		except Exception as e:
			S.R += f"\n[系統錯誤: {str(e)}]"
			S.S = "error"

	async def postapi_request(self, request: Request) -> Response:
		"""
		{ "I":"*", "Q":"question ?" } -> { "I":"...", "R":"", "S":"generating" }
		{ "I":"..." } -> { "I":"...", "R":"...", "S":"done" }
		"""
		try:
			data = await request.json()
		except Exception:
			return json_response({"error": "無效的 JSON 格式"}, status=400)

		sid = data.get("I","").strip()
		qz = data.get("Q","").strip()

		if qz : # request new question
			sid = sid or str(uuid4()) # no sid => create new chat thread or continue chat
			if sid not in self.Sessions :
				self.Sessions[sid] = Chat(sid)
			C = self.Sessions[sid]

			db = data.get("DB",None)
			if db : C.Refs.append(RefDB(db))

			hint = data.get("S","")
			if hint :
				C.Hint = hint if isinstance(hint,list) else [hint.strip()]

			atts = data.get("A","").strip()
			if atts : C.Atts.append(atts)

			C.S = "prepared"
			asyncio.create_task(self.stream_ollama_to_cache(sid,qz))
			return json_response({
				"I": sid,
				"R": "thinking...",
				"S": "generating"
			})

		if sid: # update Reply
			# no qz but sid => get current response
			session_data = self.Sessions.get(sid)
			if not session_data:
				return json_response({"error": "Session 不存在"}, status=404)
			return json_response({
				"I": sid,
				"R": session_data.R,
				"S": session_data.S
			})

		return json_response({"error": "Insufficient Arguments"}, status=400)

async def test () :
	query = "Federal Reserve interest rates or inflation"
	rsspath = "/home/porshenlai/aioweb/mods/finews.json"

	rdb = RAGDB(
		"/home/porshenlai/aioweb/mods/ragdb",
		base_url="http://140.131.77.179:11434"
	)
	await rdb.train_RSSJson(rsspath)
	for doc in await rdb.search(query, k=3) :
		print(f"Source: {doc.metadata['source']}")
		print(f"Link:   {doc.metadata['link']}")
		print(f"Text:   {doc.page_content[:200]}...\n")

if __name__ == '__main__' :
	asyncio.run(test());
