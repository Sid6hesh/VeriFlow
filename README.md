# ✦ VeriFlow

> **Verify before you submit.** — AI-powered submission checker for students.

---

## The Problem

Students often lose marks not because their work is poor, but because they missed a formatting rule — wrong page count, missing section heading, too few words. Checking every rule by hand is tedious and easy to get wrong right before a deadline.

## The Solution

VeriFlow is an AI agent that reads the teacher's submission rules, reads your PDF report, and tells you exactly which rules you passed, which you failed, and what to fix — in seconds, before you submit.

---
## Screenshots 
<img width="1344" height="567" alt="Screenshot 2026-12-27 153019" src="https://github.com/user-attachments/assets/632b1501-cc81-44c7-88b2-69a34277f544" />
<img width="1305" height="576" alt="Screenshot 2026-12-27 152946" src="https://github.com/user-attachments/assets/875cbb9d-7573-4b4b-952c-4899dc3b80f6" />
<img width="1355" height="613" alt="Screenshot 2026-12-27 152920" src="https://github.com/user-attachments/assets/2e83fd9a-45dd-4b26-bb3b-eb2bf6526337" />
<img width="1315" height="536" alt="Screenshot 2026-12-27 152901" src="https://github.com/user-attachments/assets/d87d2907-85fa-4169-a322-8a9e52c341ab" />
<img width="1287" height="582" alt="Screenshot 2026-12-27 152845" src="https://github.com/user-attachments/assets/4af43646-5d8c-411c-8164-0dcc679b3ea0" />
<img width="1345" height="617" alt="Screenshot 2026-12-27 152804" src="https://github.com/user-attachments/assets/ac00821b-5216-4446-8d06-9e994eba74a1" />
<img width="1354" height="621" alt="Screenshot 2026-12-27 152621" src="https://github.com/user-attachments/assets/c7916622-e8e7-4e96-b396-ae1a967e6fca" />


**Live demo:** https://veriflow-912.streamlit.app/


---
## How the Agent Works

VeriFlow runs a **five-step agentic workflow** shown live as a progress timeline:

| Step | What happens |
|------|-------------|
| **Plan** | Gemini reads the rules and decides how to verify each one: exact measurement, text search, or manual check |
| **Inspect** | Python functions extract page count, word count, character count, and section headings — ground-truth numbers Gemini cannot override |
| **Judge** | Gemini marks each rule Pass / Fail / Check manually, with a short evidence quote and page number |
| **Verify** | Gemini re-examines every Fail to remove false alarms |
| **Act** | A prioritised fix list is produced; the student can download a PDF checklist |

**Key design rule:** anything countable (pages, words, characters, headings) is checked with exact Python code. Gemini is only used for language understanding — it never guesses a number.

---

## Features

- ✦ Navy + indigo + cyan brand — premium hackathon-ready design
- 🗺️ Five-step agent timeline shown live during analysis
- 📊 Animated score ring, four stat tiles, filter tabs (All / Failed / Manual / Passed)
- 📋 Colour-coded result cards (✓ Pass · ✗ Fail · ⚠ Check manually) with evidence and page number
- 🔧 Prioritised fix list
- 📥 Downloadable PDF checklist (Unicode-safe)
- 🎲 Built-in sample data (try it instantly, no PDF needed)
- 📱 Mobile-friendly, reduced-motion aware
- ❓ FAQ section and footer

---

## Project Structure

```
SubmitCheck/
├── app.py                  ← entire VeriFlow app
├── requirements.txt        ← Python dependencies
├── README.md               ← this file
├── .gitignore              ← keeps secrets.toml out of git
└── .streamlit/
    ├── config.toml         ← theme (fonts, colours, radii)
    └── secrets.toml        ← your API key (never commit this!)
```

---

## How to Run It

### What you need
- Python 3.9 or newer
- A free Google Gemini API key — get one at https://aistudio.google.com/app/apikey
- `uv` installed (comes with the Python used here)

### Step 1 — Install dependencies
```
uv venv
uv pip install -r requirements.txt
```

### Step 2 — Add your API key
Open `.streamlit/secrets.toml` and replace the placeholder:
```toml
GEMINI_API_KEY = "paste-your-real-key-here"
```
**Never share or commit this file** — `.gitignore` already protects it.

### Step 3 — Run
```
uv run streamlit run app.py
```
Your browser opens at `http://localhost:8501`.

### Step 4 — Try it
Click **"Try with sample data"** then **"Run VeriFlow"** and watch the five steps run live.

---

## Deploy to Streamlit Community Cloud (free)

1. Push this folder to a GitHub repository (`.gitignore` protects your key).
2. Go to https://streamlit.io/cloud → **New app** → pick your repo → main file: `app.py`.
3. In app settings → **Secrets**, add:
   ```
   GEMINI_API_KEY = "your-real-key-here"
   ```
4. Deploy — you get a public URL to share.

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `API key not found` | Make sure `.streamlit/secrets.toml` exists and has `GEMINI_API_KEY` |
| `API key is a placeholder` | Replace `YOUR_GEMINI_API_KEY_HERE` with your real key |
| Rate limit error | Wait a minute and try again |
| Scanned PDF warning | Export from Word / Google Docs as PDF |
| Gemini returns invalid JSON | Rare — click Run VeriFlow again |

---

## Tech Stack

| Tool | Purpose |
|------|---------|
| [Streamlit](https://streamlit.io) | Web UI framework |
| [Google Gemini Flash](https://ai.google.dev) | Language understanding and judgement |
| [PyMuPDF](https://pymupdf.readthedocs.io) | PDF text extraction |
| [fpdf2](https://py-fpdf2.readthedocs.io) | Downloadable PDF checklist |

---

*VeriFlow — Verify before you submit.*
