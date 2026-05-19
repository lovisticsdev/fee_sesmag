# Fee SESMag

Fee SESMag is a full-stack document-analysis app with a Django REST Framework backend and a Vite/React frontend. Users upload PDF documents, request a Gemini-powered inclusivity analysis from Fee's perspective, view the source PDF, inspect structured analysis results, and chat against the stored analysis context.

## Features

- PDF upload and API-served PDF viewing
- Gemini-backed analysis with primary and fallback model configuration
- Structured Fee-perspective analysis stored in SQLite during local development
- Document-specific chat using prior analysis and recent conversation history
- React UI with document list, upload flow, PDF viewer, analysis panels, and chat view
- Local environment templates for backend and frontend

## Project Structure

```text
backend/                  Django project and REST API
backend/core/             Documents, analyses, conversations, serializers, views
backend/core/fee_analyzer Gemini prompts, PDF extraction, and model calls
frontend/                 Vite/React client
frontend/src/components/  Upload, PDF viewer, analysis, chat, and common UI
frontend/src/services/    API client configuration
package.json              Convenience scripts for backend/frontend tasks
```

## Requirements

- Python 3.12+
- Node.js 18+
- A Gemini API key

## Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

Set these in `backend/.env` before using Gemini-backed features:

```env
DJANGO_SECRET_KEY=replace-with-a-strong-secret
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-3.1-pro-preview
GEMINI_FALLBACK_MODELS=gemini-3.1-flash-lite
```

Default backend URL:

```text
http://localhost:8000/api
```

## Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Default frontend URL:

```text
http://localhost:5173
```

The frontend reads the API base URL from:

```env
VITE_API_URL=http://localhost:8000/api
```

## Root Scripts

From the repository root, these helper scripts are available:

```bash
npm run backend:install
npm run backend:migrate
npm run backend:dev
npm run frontend:install
npm run frontend:dev
npm run frontend:build
```

## API Summary

```text
GET  /api/health/
GET  /api/documents/
POST /api/documents/
GET  /api/documents/{id}/
GET  /api/documents/{id}/file/
POST /api/documents/{id}/analyze/
POST /api/documents/{id}/chat/
GET  /api/documents/{id}/conversations/
GET  /api/analyses/
GET  /api/conversations/
```

## Local State

The following are local runtime files and are intentionally ignored:

```text
backend/db.sqlite3
backend/media/
backend/staticfiles/
backend/.env
frontend/.env
frontend/node_modules/
frontend/dist/
```

## Security Notes

- Do not commit `.env` files or Gemini API keys.
- For deployment, set `DJANGO_DEBUG=False`, use a strong `DJANGO_SECRET_KEY`, restrict `DJANGO_ALLOWED_HOSTS`, restrict `CORS_ALLOWED_ORIGINS`, and use production database/storage backends.
- Uploaded PDFs are stored locally in development; use managed storage for production.
