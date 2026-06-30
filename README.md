# AI Fraud Investigation System

## Overview
An AI-powered fraud detection and investigation platform that combines Machine Learning, Retrieval-Augmented Generation (RAG), and Large Language Models to assist fraud analysts in investigating suspicious banking transactions.

## Features
- Real-time fraud detection using XGBoost
- Kafka-based streaming pipeline
- PostgreSQL for transaction storage
- Pinecone vector database
- RAG-based chatbot
- LangGraph AI workflow
- Fraud case summarization
- Compliance-aware responses

## Tech Stack
- Python
- FastAPI
- XGBoost
- PostgreSQL
- Pinecone
- LangChain
- LangGraph
- Kafka
- Docker

## Project Architecture
Customer Transaction
↓
Kafka
↓
Preprocessing
↓
XGBoost Fraud Detection
↓
PostgreSQL
↓
RAG Pipeline
↓
LLM
↓
Fraud Analyst Dashboard

## Future Improvements
- Multi-agent AI
- Human-in-the-loop approvals
- Real-time alerts
- Explainable AI
