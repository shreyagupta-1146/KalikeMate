# KalikeMate (ಕಲಿಕೆಮೇಟ್)

**Interactive Tool in Regional Language to Inculcate Coding Skills in Rural Students (ITRL)**: learn Python in Kannada.

Based on the RVCE project [sahanavs-2006/aiml_el](https://github.com/sahanavs-2006/aiml_el), with the tutorial, practice and accuracy work described below.

# Overview

Programming skills—including critical thinking, logical reasoning, and problem-solving—are essential in the modern world. However, because most learning resources are written in English, students from regional-language backgrounds often face linguistic barriers when starting to code. This web application addresses that gap by teaching Python programming fundamentals in Kannada.

# Key Features

1. **Learning Materials:** a W3Schools-style Python tutorial in Kannada at `/learn`: 13 chapters, 57 pages, 136 runnable examples,
   42 "common mistake" boxes with the real error, 54 fill-in-the-blank exercises, sources for every chapter, and 7 printable PDF chapters.

2. **Coding Platform:** Students can type or dictate algorithmic statements in Kannada (using the built-in Kannada virtual keyboard, the Kanglish keyboard or voice recognition) and generate the corresponding Python code. One click (**ಈ ಕೋಡ್ ಅನ್ನು ಎಡಿಟರ್‌ಗೆ ಹಾಕಿ**) puts the code in the integrated Python editor, where they run and test it.

   **Try it Yourself:** every example in the tutorial has a *ನೀವೇ ಪ್ರಯತ್ನಿಸಿ* button. It opens that exact example on the practice page as a question:
   the task and the expected output (and the input to type) are shown, the editor starts empty, and the student writes the Kannada algorithm with the keyboard.
   **ಸರಿಯಾದ ಉತ್ತರ** shows the lesson's Kannada steps, its code and its output.

3. **Error Detection & Explanation:** The integrated Python editor catches syntax and runtime errors and displays tracebacks clearly. Students can translate and view simple, easy-to-understand Kannada explanations of error messages.

4. **Interactive Quiz:** Topic-wise interactive quizzes and practice questions allow students to test their understanding before and after writing programs.

# Code Generation & Translation

- **Dataset:** A custom dataset of natural-language algorithm descriptions paired with Python code statements is stored locally in `dataset/Dataset.json`.
- **Natural Language Processing & Code Generation:** The backend translates Kannada algorithmic statements to English and converts them into Python code using rule-based parsing combined with dataset matching (and optional Hugging Face Inference Router support).

# Web Application

## Frontend

The frontend is built with **React**, **TypeScript**, **Vite**, and **Chakra UI**, providing a responsive and accessible user interface. It includes:
- An interactive Kannada virtual keyboard and browser speech recognition (`kn-IN`) for Kannada input.
- Topic-wise tutorials, quizzes, and practice questions with side-by-side Kannada and Python reference answers.
- An integrated in-browser Python 3 editor powered by **Pyodide**, featuring syntax highlighting, line numbers, console output, and interactive `input()` support.

## Backend

The backend is built with **Django** and handles:
- Translating Kannada algorithms to English and generating Python code.
- Explaining Python error messages in simple Kannada.
- CORS handling for local frontend-backend communication.

## Running Locally

### Backend (Django)
```bash
web_application/itrl_project/.venv/Scripts/python web_application/itrl_project/manage.py runserver 8001
```

### Frontend (React + Vite)
```bash
npm --prefix web_application/itrl_frontend run dev
```

## API Endpoints

1. **Translate Algorithm**
   - **Endpoint:** `/api/translate/`
   - **Method:** POST
   - **Description:** Translates a Kannada algorithm statement to English and returns the generated Python code.
   - **Request Body:**
     ```json
     {
       "text": "<kannada_algorithm>"
     }
     ```

2. **Translate Error Message**
   - **Endpoint:** `/api/translateError/`
   - **Method:** POST
   - **Description:** Explains a Python error message in simple Kannada.
   - **Request Body:**
     ```json
     {
       "text": "<error_message>"
     }
     ```

3. **Activate Model**
   - **Endpoint:** `/api/activate-model/`
   - **Method:** POST
   - **Description:** Preloads the local dataset cache for code generation.
   - **Request Body:**
     ```json
     {}
     ```

## Quick setup on Windows

Needs **64-bit Python 3.12** (a 32-bit Python or 3.13 cannot install the ML packages) and Node.js 18+.

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
```

Then run the backend (`web_application\itrl_project\.venv\Scripts\python.exe web_application\itrl_project\manage.py runserver 8001`)
and the frontend (`npm --prefix web_application\itrl_frontend run dev`) and open http://localhost:5173.

Version notes: the saved `.joblib` models only load with **scikit-learn 1.7.x** (pinned in `requirements.txt`).
`npm install --ignore-scripts` is used because the old `postinstall` ran `chmod`, which fails on Windows.

## How code generation works now

`itrl_wapp/codegen.py` turns one algorithm sentence into Python in this order:

1. **Rules**: a sentence grammar for print / input / assign / arithmetic / if / elif / else / loops / lists / functions.
   It uses the code already in the editor (`context`) to tell variables from plain words.
2. **Fine-tuned CodeT5** (`AshArya/ITRLTrained`), run **locally**, used only when the rules cannot parse the sentence.
3. Fuzzy match against `dataset/Dataset.json`.
4. Otherwise a `# comment` showing what was understood.

Kannada is translated by `itrl_wapp/translation.py`. It calls Google Translate with variable names and quoted text protected,
and keeps a disk cache (`translation_cache.json`). When there is **no internet** it uses `itrl_wapp/offline_kannada.py`,
a glossary and case-ending translator for algorithm sentences.

### Fine-tuned model (optional)

The Hugging Face repo only has TensorFlow weights. Convert them once to PyTorch, in a separate venv:

```powershell
py -3.12 -m venv convenv
convenv\Scripts\pip install tensorflow==2.17.1 tf-keras==2.17.0 transformers==4.46.3 torch sentencepiece huggingface_hub
convenv\Scripts\python web_application\itrl_project\tools\convert_codet5.py %USERPROFILE%\.cache\itrl\codet5_pt
```

Then install `requirements-model.txt` in the app venv. The app looks in `%USERPROFILE%\.cache\itrl\codet5_pt`
(override with `ITRL_MODEL_DIR`, disable with `ITRL_DISABLE_MODEL=1`).

## Honest evaluation

Run these from `web_application/itrl_project`. Results are saved in `eval_results/`.

| Script | What it measures |
|---|---|
| `itrl_wapp/eval_codegen.py [--offline] [--model]` | Code generation on a dev set (used while writing rules) and blind sets (never tuned on) |
| `itrl_wapp/eval_model_only.py` | The fine-tuned CodeT5 alone, without rules |
| `itrl_wapp/eval_error_classifier.py` | Error classifier on real tracebacks from hand-written buggy programs |
| `itrl_wapp/eval_code_quality.py` | Sanity checks of the code-quality model on unseen code |

The PLBART "eval" set (`standardized_eval_dataset.json`) is made of copies of `Dataset.json` training sentences,
so its BLEU score is a training-set score, not a test score.

## New features

* **Translate to English** button in the top bar. It translates every Kannada text on the page and switches back with one click.
* **Kanglish keyboard**: type Kannada in English letters (`namaskaara` → ನಮಸ್ಕಾರ, `{a}` stays English) with a live preview.
* **Tutorial** at `/learn/<chapter>/<page>` (old `/learn/<lesson>` links redirect). The content lives in `itrl_frontend/tools/course/*.py`;
  `tools/make_course.py` builds `src/data/course.json` and refuses to write it unless every example runs, every mistake fails with its real error,
  every exercise works with its answer, and every Kannada algorithm step (289 of them, covering 117 of the 136 examples; `tools/course/algo_steps.py` plus the inline ones)
  turns into its code line through the app's own pipeline. `tools/make_pdfs.py` prints the PDF chapters from `/print/<chapter>` (needs the dev server and Edge).
* **50-question quizzes** for 7 topics (`/Quiz1` … `/Quiz7`). Each attempt shows 10 questions, the same 10 until you press **Shuffle**.
  The code-output answers were computed by running the code (`tools/make_quiz_bank.py`).

* **Look and name:** the app is called KalikeMate everywhere (the English mode keeps the name instead of translating it).
  Rounded buttons and cards and the bundled Nunito font (works offline) give a friendlier look; the practice page also fits phone screens.

## Tests

```powershell
cd web_application\itrl_project; .venv\Scripts\python manage.py test itrl_wapp
cd web_application\itrl_frontend; npm test
```

Current results: 30 Django tests and 28 frontend tests pass. `eval_codegen.py`: blind Kannada sentences 94% exact (96% same code apart from variable names),
dev Kannada 90.8%, practice-question lines 100%.

# Conclusion

This project provides an accessible, Kannada-first coding environment with tutorials, quizzes, voice/keyboard algorithm input, an in-browser Python editor, and simple Kannada error explanations to help students build foundational programming and logical thinking skills.
