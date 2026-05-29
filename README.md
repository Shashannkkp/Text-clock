# TextClock — Steganography Web App
**By Shashank Patel**

Hide AES-256 encrypted messages inside images using LSB Steganography.

---

## Setup & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the Flask app
python app.py

# 3. Open browser
http://127.0.0.1:5000
```

---

## How It Works

### Encoding Flow
```
Message (plaintext)
    ↓  AES-256-CBC Encryption (password → SHA-256 key)
Encrypted bytes (IV + ciphertext)
    ↓  LSB Steganography (1 bit per RGB channel)
Stego Image (PNG) — visually identical to original
```

### Decoding Flow
```
Stego Image (PNG)
    ↓  LSB Extraction (read LSBs from RGB channels)
Encrypted bytes
    ↓  AES-256-CBC Decryption (same password)
Original Message (plaintext)
```

---

## Project Structure

```
textclock_steg/
├── app.py               ← Flask backend (AES + LSB logic)
├── requirements.txt
├── templates/
│   └── index.html       ← UI
└── static/
    ├── css/style.css
    └── js/main.js
```

---

## Tech Stack
- **Flask** — Python web framework
- **Pillow** — Image processing
- **PyCryptodome** — AES-256-CBC encryption
- **LSB Steganography** — 1 bit per RGB channel
