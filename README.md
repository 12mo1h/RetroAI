# RetroAI – Python Smart Chatbot

RetroAI is a Python-based AI chatbot that can learn, remember, and respond intelligently.
It also supports math solving, QR code generation, and voice output.

# Features
- Learning & memory using JSON
- Math solver (SymPy)
- NLP similarity matching
- Text-to-Speech
- QR code generation
- TFT knowledge support

# Versions
- **v1.1** (this repo): runs in the terminal, with voice output
- **v2**: Discord bot edition (coming soon)

# Project Structure
```
RetroAI/
├── core/retro_ai.py      → main chatbot logic
├── tools/update_tft.py   → updates the TFT knowledge for a new patch
├── data/knowledge.json   → the bot's memory (what it has learned)
└── requirements.txt
```

# Built With
- Python 3
- SymPy
- Scikit-learn
- pyttsx3
- qrcode

# Run the Project
```bash
pip install -r requirements.txt
python core/retro_ai.py
```

To update the TFT data for a new patch, edit `PATCH` and `NEW_TFT_DATA` in `tools/update_tft.py`, then run:
```bash
python tools/update_tft.py
```

The voice works on Windows, macOS and Linux (on Linux install `espeak` first). If no voice is available, the bot still runs with text only.

# Examples
```
You: 2*x + 4 = 10
AI: Solution: [3]
You: qr
AI: give me the link for QR code
You: hello retro
AI: Hello there! How can I help you today?
```
