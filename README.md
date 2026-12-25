# 1Meet Voice & AI Assistant Server

A lightweight, privacy-focused Python backend built with Flask and Ollama (Llama 3.2) for real-time Hindi and multilingual AI Q&A and audio pitch/tone processing.

## Key Features
- Local LLM Integration: Connects to local Ollama (llama3.2) with tuned parameters (temperature 0.25) for fast, accurate, and factual responses.
- Audio Pitch & Tone Processing: Uses numpy, soundfile, and FFmpeg (asetrate and atempo) for low-RAM voice pitch matching.
- Automated Storage Management: Automatically cleans up temporary audio files and chat history older than 24 hours.
- RESTful API Endpoint: Simple /ask POST endpoint accepting JSON or form data.

## Tech Stack
- Backend: Python, Flask
- AI Engine: Ollama (llama3.2)
- Audio Processing: FFmpeg, SoundFile, NumPy

## Quick Start
1. Install dependencies: pip install -r requirements.txt
2. Ensure Ollama is running with llama3.2 and ffmpeg is installed.
3. Start the server: python 1meet_server.py
