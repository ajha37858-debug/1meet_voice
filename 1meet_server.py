import os
import time
import json
import subprocess
import numpy as np
import soundfile as sf
import requests
from flask import Flask, request, jsonify, send_file

app = Flask(__name__)

# फोल्डर और फाइल सेटअप
BASE_DIR = os.path.expanduser("~/1meet_voice")
TEMP_AUDIO = os.path.join(BASE_DIR, "temp_audio")
HISTORY_FILE = os.path.join(BASE_DIR, "chat_history.json")
os.makedirs(TEMP_AUDIO, exist_ok=True)

# 1. 24 घंटे में पुरानी सर्च हिस्ट्री और ऑडियो अपने आप डिलीट करना
def cleanup_old_data():
    now = time.time()
    limit = 24 * 3600  # 24 घंटे (सेकंड में)
    
    # पुरानी ऑडियो फाइलें डिलीट करें
    for fname in os.listdir(TEMP_AUDIO):
        fpath = os.path.join(TEMP_AUDIO, fname)
        if os.path.isfile(fpath) and (now - os.path.getmtime(fpath)) > limit:
            os.remove(fpath)
            
    # 24 घंटे से पुरानी चैट हिस्ट्री डिलीट करें
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            fresh_data = [item for item in data if (now - item.get("time", 0)) <= limit]
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(fresh_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

# 2. यूजर की आवाज़ की पिच (टोन) मापना
def estimate_pitch_ratio(user_wav_path):
    try:
        y, sr = sf.read(user_wav_path)
        if y.ndim > 1:
            y = np.mean(y, axis=1)
        # शून्य क्रॉसिंग रेट (Zero-Crossing Rate) से आवाज़ का पतलापन/भारीपन निकालना
        zcr = np.mean(np.abs(np.diff(np.sign(y)))) / 2.0
        # सामान्य पुरुष आवाज़ (~0.05) की तुलना में अनुपात
        ratio = np.clip(zcr / 0.055, 0.78, 1.32)
        return float(ratio)
    except Exception:
        return 1.0

# 3. जवाब को यूजर की आवाज़ के टोन में ढालना (हल्का और तेज़ FFmpeg इंजन)
def clone_user_tone(text, user_wav_path, out_wav_path):
    raw_tts = os.path.join(TEMP_AUDIO, "raw_tts.wav")
    # Termux TTS या सिस्टम आवाज से बेस ऑडियो बनाना
    subprocess.run(["termux-tts-speak", "-r", "1.0", text], check=False)
    
    # यदि यूजर की ऑडियो फाइल मौजूद है, तो उसकी पिच और टोन कॉपी करना
    pitch_ratio = estimate_pitch_ratio(user_wav_path) if (user_wav_path and os.path.exists(user_wav_path)) else 1.0
    
    if user_wav_path and os.path.exists(user_wav_path):
        # FFmpeg से यूजर की पिच और फॉर्मेट मैच करना (बिना RAM खर्च किए)
        cmd = [
            "ffmpeg", "-y", "-i", user_wav_path,
            "-af", f"asetrate=44100*{pitch_ratio},aresample=44100,atempo={1/pitch_ratio:.2f}",
            out_wav_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# 4. बेहतर समझ और सटीक जवाब के लिए 1मीत AI का मुख्य रूट
@app.route("/ask", methods=["POST"])
def ask_1meet():
    cleanup_old_data()
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    question = (data.get("question") or data.get("prompt") or data.get("message") or data.get("text") or "").strip()
    user_class = data.get("class_name", "सामान्य")
    
    if not question:
        return jsonify({"error": "सवाल खाली है"}), 400

    # सख्त और समझदार निर्देश ताकि गलत जवाब न आएं
    system_prompt = (
        f"तुम '1मीत AI' हो। यूजर कक्षा '{user_class}' के स्तर का सवाल पूछ रहा है। "
        "हमेशा सरल, शुद्ध और 100% तथ्यात्मक हिंदी में सटीक जवाब दो। "
        "अंदाज़ा बिल्कुल मत लगाओ। अगर कोई बात पक्की न हो तो साफ कहो।"
    )

    try:
        res = requests.post(
            "http://127.0.0.1:11434/api/generate",
            json={
                "model": "llama3.2",
                "prompt": f"{system_prompt}\n\nसवाल: {question}\nजवाब:",
                "stream": False,
                "options": {
                    "temperature": 0.25,  # गलतियाँ रोकने के लिए कम तापमान
                    "top_p": 0.85
                }
            },
            timeout=60
        )
        answer = res.json().get("response", "").strip()
    except Exception as e:
        answer = f"सर्वर संपर्क त्रुटि: सुनिश्चित करें कि Ollama चल रहा है। ({str(e)})"

    # हिस्ट्री में समय के साथ सेव करें (24 घंटे बाद अपने आप मिट जाएगा)
    history = []
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = []
            
    history.append({
        "app": "1मीत AI",
        "time": time.time(),
        "question": question,
        "answer": answer
    })
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

    return jsonify({"app_name": "1मीत AI", "answer": answer})

if __name__ == "__main__":
    cleanup_old_data()
    print("🚀 1मीत AI सर्वर चालू हो गया है (Port 5050)...")
    app.run(host="127.0.0.1", port=5050)
