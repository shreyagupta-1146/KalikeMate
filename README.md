# Interactive Tool in Regional Language to Inculcate Coding Skills in Rural Students (ITRL)

# Overview

Programming skills—including critical thinking, logical reasoning, and problem-solving—are essential in the modern world. However, because most learning resources are written in English, students from regional-language backgrounds often face linguistic barriers when starting to code. This web application addresses that gap by teaching Python programming fundamentals in Kannada.

# Key Features

1. **Learning Materials:** Structured tutorials covering core programming concepts such as variables, print statements, operators, data types, conditional statements, loops, and error handling, all presented in Kannada.

2. **Coding Platform:** Students can type or dictate algorithmic statements in Kannada (using the built-in Kannada virtual keyboard or voice recognition) and generate the corresponding Python code. They can then run and test the code directly in the integrated Python editor on the right side of the interface.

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
py -3.13 web_application/itrl_project/manage.py runserver 8001 --noreload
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

# Conclusion

This project provides an accessible, Kannada-first coding environment with tutorials, quizzes, voice/keyboard algorithm input, an in-browser Python editor, and simple Kannada error explanations to help students build foundational programming and logical thinking skills.
