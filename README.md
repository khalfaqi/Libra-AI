# 📚 Libra-AI
AI-powered Book Assistant using LangGraph, LangChain, OCR, and Retrieval-Augmented Generation

Libra-AI is an intelligent book assistant that helps users search, explore, and receive book recommendations using natural language or book cover images.  
The system combines OCR, hybrid search, and LLM-based reasoning to deliver fast and relevant responses.

This project demonstrates the application of LLM orchestration, retrieval systems, and multimodal input processing in a real-world assistant use case.

## ✨ Features
- Natural language book search
- Book recommendations based on user intent
- OCR-based title and author extraction from book cover images
- Retrieval-Augmented Generation (RAG) using vector embeddings
- Modular and extensible workflow powered by LangGraph

## 🚀 How to Run

```bash
# Run FastAPI server
uvicorn app.main:app --reload

# Run Telegram interface
uv run --active python libraai.py



