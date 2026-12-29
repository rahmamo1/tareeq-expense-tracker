from pathlib import Path

out_dir = Path("/mnt/data")
readme = r"""# Tareeq Expense Tracker

An AI-powered expense tracking application for field technicians, built with **Streamlit**, **Google Gemini**, **Pydantic**, and **SQLite**.

Tareeq Expense Tracker helps technicians submit business expenses using natural-language messages or receipt images. The application extracts structured expense details, validates the results, requests clarification when an amount is missing or uncertain, and stores confirmed expenses in a local database.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Application Workflow](#application-workflow)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Clone the Repository](#clone-the-repository)
  - [Create a Virtual Environment](#create-a-virtual-environment)
  - [Install Dependencies](#install-dependencies)
  - [Configure Environment Variables](#configure-environment-variables)
  - [Run the Application](#run-the-application)
- [Running Tests](#running-tests)
- [Expense Data Model](#expense-data-model)
- [Validation and Reliability](#validation-and-reliability)
- [Database](#database)
- [Security Notes](#security-notes)
- [Current Scope and Limitations](#current-scope-and-limitations)

---

## Overview

Field technicians often need to report expenses while working outside the office. Manually entering every receipt detail can be time-consuming, and receipt images may contain information that is difficult to read consistently.

Tareeq Expense Tracker provides a simple chat-based interface where a technician can:

1. Describe an expense in natural language.
2. Attach a receipt image.
3. Let Gemini extract the relevant expense information.
4. Review or clarify uncertain information when requested.
5. Save confirmed expenses and view them in a dashboard.

The application is designed to avoid guessing expense amounts. If an amount is missing or unclear, the extraction workflow requests clarification instead of silently accepting an uncertain value.

## Key Features

### AI-Powered Expense Extraction
- Accepts expense descriptions written in English, Modern Standard Arabic, Egyptian Arabic, and Arabizi.
- Extracts structured information from technician messages and receipt images using the Google Gemini API.
- Supports multiple expenses in a single submission.
- Uses a structured Pydantic schema to validate the AI response.

### Receipt Image Input
- Allows technicians to attach receipt images.
- Supports JPEG, PNG, WEBP, HEIC, HEIF, BMP, and GIF MIME types in the application input validation.
- Extracts expense details from the uploaded image together with any accompanying text.

### Clarification Workflow
- Does not intentionally guess missing, unreadable, or conflicting amounts.
- Requests clarification when the AI extraction result indicates that more information is needed.
- Keeps the original submission and uploaded image in Streamlit session state while clarification is pending.
- Re-analyzes the original submission together with the technician's clarification.

### Expense Validation
- Validates extracted expense data with Pydantic.
- Checks business rules before allowing expenses to reach the database layer.
- Requires confirmed, positive expense amounts.
- Prevents partial saving when the extraction result requires clarification.

### Persistent Storage
- Stores confirmed expenses in a local SQLite database.
- Uses database transactions when saving a group of expenses.
- Stores monetary amounts as text to preserve their decimal representation.
- Retrieves saved records for dashboard display.

### Expenses Dashboard
- Displays saved expense records.
- Filters records by technician, currency, and category.
- Provides a date-range filter when expense dates are available.
- Displays expense counts, technician counts, currency-specific totals, and average amounts.
- Visualizes expenses by category and technician.

### Error Handling and Retry Logic
- Retries selected temporary Gemini API failures up to a configured maximum.
- Uses delays between retry attempts.
- Does not retry errors classified as permanent by the retry helper.
- Displays user-friendly failure messages for AI and database errors.

---

## Application Workflow

```text
Technician
    |
    | Text message and/or receipt image
    v
Streamlit Expense Chat
    |
    v
Google Gemini API
    |
    | Structured extraction response
    v
Pydantic Schema Validation
    |
    v
Expense Business Validation
    |
    +---- Clarification required ----> Ask technician
    |                                      |
    |                                      +--> Re-analyze submission
    |
    +---- Valid and confirmed
               |
               v
       SQLite Database
               |
               v
       Expenses Dashboard
```

The application separates AI extraction, business validation, and database operations into different modules. This keeps the main Streamlit interface focused on user interaction and application flow.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Interactive web application and dashboard |
| Google Gen AI SDK (`google-genai`) | Gemini API integration |
| Google Gemini | Expense information extraction from text and images |
| Pydantic | Structured data modelling and validation |
| SQLite | Persistent local expense storage |
| Pandas | Dashboard data processing and filtering |
| python-dotenv | Loading environment variables from `.env` |
| pytest | Automated testing |

---

## Project Structure

```text
expense-tracker/
│
├── app.py                      # Streamlit application entry point
├── requirements.txt            # Python dependencies
├── README.md                   # Project documentation
├── .env.example                # Environment variable template
├── .gitignore                  # Ignored files and local artifacts
│
├── src/
│   ├── __init__.py
│   ├── schemas.py              # Pydantic models and enums
│   ├── ai_service.py           # Gemini extraction and retry handling
│   ├── expense_service.py      # Business validation and clarification context
│   └── database.py             # SQLite initialization and data operations
│
├── data/
│   └── expenses.db             # Created locally when the database is initialized
│
└── tests/
    ├── test_schemas.py         # Schema validation tests
    ├── test_extraction.py      # AI extraction-related tests
    ├── test_expense_service.py # Business validation tests
    ├── test_database.py        # Database tests
    └── test_retry_logic.py     # Retry classification tests
```

The SQLite database file is generated locally and should not be committed to the repository.

---

## Getting Started

### Prerequisites

Make sure the following are installed:

- Python 3.10 or later (the project uses modern Python type syntax).
- pip.
- A Google Gemini API key.
- Git, if you are cloning the repository.

### Clone the Repository

```bash
git clone <your-repository-url>
cd expense-tracker
```

Replace `<your-repository-url>` with the URL of your GitHub repository.

### Create a Virtual Environment

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Configure Environment Variables

Create a `.env` file in the project root by copying the provided example.

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
cp .env.example .env
```

Open `.env` and set your Gemini API key and the model identifier available to your API account:

```env
GENAI_API_KEY=your_gemini_api_key
GENAI_MODEL=your_gemini_model_id
```

Do not include quotation marks unless they are part of the value. Do not commit the `.env` file or expose your API key in source code, screenshots, or public repositories.

### Run the Application

From the project root, run:

```bash
streamlit run app.py
```

Streamlit will provide a local URL in the terminal. Open that URL in your browser to use the application.

---

## Running Tests

Run the complete test suite from the project root:

```bash
pytest -v
```

Run a specific test module when needed:

```bash
pytest tests/test_schemas.py -v
pytest tests/test_expense_service.py -v
pytest tests/test_database.py -v
pytest tests/test_retry_logic.py -v
pytest tests/test_extraction.py -v
```

The test suite covers schema validation, business rules, database operations, and retry classification. Tests that call the external Gemini service may require a valid API key and network access, depending on their implementation.

---

## Expense Data Model

The application uses the following expense categories:

- `Fuel`
- `Parking`
- `Spare Parts`
- `Meals`
- `Other`

Each extracted expense can contain:

| Field | Description |
|---|---|
| `amount` | Confirmed expense amount; nullable during extraction if uncertain |
| `currency` | Three-letter currency code; defaults to `EGP` |
| `category` | Expense category |
| `description` | Short expense description |
| `expense_date` | Expense date, when available |
| `merchant` | Merchant or shop name, when available |
| `amount_issue` | Reason an amount is unconfirmed: `missing`, `unclear`, or `conflicting` |

Saved database records additionally include:

- `id`
- `technician_name`
- `source_type` (`Text` or `Image`)
- `created_at`

The application preserves the currency reported for each expense and does not perform currency conversion.

---

## Validation and Reliability

### Structured Output Validation

Gemini is instructed to return structured expense data. The response is then validated against the `ExpenseExtractionResult` Pydantic model before it can proceed through the application.

### Business Rules

The expense service checks that:

- Clarification is not pending.
- At least one expense is present.
- Every expense has a confirmed amount.
- Every saved amount is greater than zero.
- Every expense has a non-empty description.

### Clarification Instead of Guessing

If an amount is missing or uncertain, the application asks the technician for clarification. The pending submission is retained in the current Streamlit session so the original text and image can be sent again with the technician's reply.

### API Retry Handling

The AI service makes up to three attempts for errors classified as retryable. The current retry classification includes common temporary network errors and selected HTTP status codes (`429`, `500`, `502`, `503`, and `504`).

The database save operation is not automatically retried by the application. This avoids blindly repeating a write when the outcome of a database operation is uncertain.

---

## Database

The project uses SQLite for local persistent storage.

The database is initialized automatically when database operations are performed. The database file is created at:

```text
data/expenses.db
```

The `expenses` table stores the confirmed expense details, technician name, input source, and record creation timestamp.

The save operation uses a transaction for a batch of expenses. If a database error occurs during the transaction, SQLite rolls back the transaction rather than intentionally leaving a partially saved batch.

---

## Security Notes

- Store the Gemini API key in `.env`.
- Keep `.env` out of version control.
- Use `.env.example` to document the required variable names without exposing secrets.
- Do not commit real receipts or sensitive expense records.
- Treat AI-extracted information as untrusted until it passes schema and business validation.

---

## Current Scope and Limitations

- The application currently uses a local SQLite database. It is suitable for a local demonstration or small prototype, not a multi-user production deployment.
- Technician name is entered through the interface; the current project does not implement user authentication or role-based access control.
- Pending clarification data is stored in Streamlit session state and is not designed as a durable, cross-session workflow.
- The application does not convert currencies. Dashboard totals are calculated separately by currency.
- The current workflow does not implement a unique submission identifier for detecting a technician manually submitting the same expense more than once.
- Gemini extraction quality depends on the clarity and completeness of the submitted text or receipt image. Uncertain amounts should be clarified by the technician.

---

## Project Status

This project demonstrates an end-to-end AI-assisted expense tracking workflow, including multimodal input, structured extraction, validation, clarification handling, persistent storage, dashboard reporting, and automated tests.

"""
requirements = """streamlit
pandas
google-genai
pydantic
python-dotenv
pytest
"""
readme_path = out_dir / "README.md"
req_path = out_dir / "requirements.txt"
readme_path.write_text(readme, encoding="utf-8", newline="\n")
req_path.write_text(requirements, encoding="utf-8", newline="\n")
print(f"Created: {readme_path}")
print(f"Created: {req_path}")
