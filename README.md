# AI-Powered Article Summarizer API

[![Python](https://img.shields.io/badge/Python-3.13-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-green.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-blue.svg)](https://www.postgresql.org/)
[![Tests](https://img.shields.io/badge/tests-27%20passed-brightgreen.svg)](tests/)

A robust REST API service that bridges PostgreSQL with Groq LLM API to provide automatic article summarization capabilities. Built with FastAPI, this service demonstrates complex data flows, strict validation, comprehensive error handling, and production-ready architecture.

---

## 📑 Table of Contents

- [Problem Understanding & Assumptions](#1️⃣-problem-understanding--assumptions)
- [Design Decisions](#2️⃣-design-decisions)
- [Solution Approach](#3️⃣-solution-approach)
- [Error Handling Strategy](#4️⃣-error-handling-strategy)
- [How to Run the Project](#5️⃣-how-to-run-the-project)
- [API Documentation](#-api-documentation)
- [Screenshots](#-screenshots) 
- [Testing](#-testing)
- [Project Structure](#-project-structure)

---

## 1️⃣ Problem Understanding & Assumptions

### Interpretation

The core requirement is to build a REST API service that acts as a bridge between a local PostgreSQL database and an external API (Groq LLM), demonstrating expertise in:
- Complex data flow management
- Strict input/output validation
- Comprehensive error handling
- Clean architecture patterns
- Production-ready code practices

### Use Case

**AI-Powered Article Summarizer & Knowledge Base**

Content curators and knowledge workers submit articles with URLs, titles, and full content. The system:
1. Validates the article data using Pydantic
2. Checks for duplicate URLs in the database
3. Calls Groq LLM API to generate a concise 3-sentence summary
4. Stores the article with its AI-generated summary in PostgreSQL
5. Provides full CRUD operations for article management

### Assumptions

#### Data Format & Validation
- **URL Uniqueness**: Each article URL must be unique across the system. Duplicate submissions return `409 Conflict`.
- **Content Length**: Articles must contain 10-50,000 characters. This prevents empty submissions while accommodating long-form content.
- **Title Constraints**: Titles are limited to 500 characters and cannot be empty or whitespace-only.
- **Summary Generation**: Summaries are 3-sentence condensations optimized for quick comprehension.

#### External API Reliability
- **Groq LLM API**: Using the free tier with `llama-3.1-8b-instant` model for fast inference.
- **Graceful Degradation**: If the LLM API fails (timeout, rate limit, error), articles are still saved with `summary=null`. The system never blocks article creation due to external service failures.
- **Timeout Policy**: 30-second timeout on LLM API calls prevents indefinite hanging.
- **Rate Limiting**: No explicit rate limiting implemented; assumes free tier limits are sufficient for demonstration purposes.

#### Business Logic Constraints
- **Authentication**: Not implemented. Focused on backend architecture and API design. Can be added via OAuth2/JWT middleware.
- **Pagination**: Not implemented for GET operations. Single article retrieval by ID is the primary use case. Listing endpoints can be added as needed.
- **Soft Deletes**: Using hard deletes (permanent removal). Soft deletes can be implemented by adding a `deleted_at` column.

#### Architecture Choices
- **Clean Architecture**: Separation of concerns with distinct layers (API routes, services, models, schemas).
- **Async Operations**: External API calls use `async/await` to prevent blocking the FastAPI event loop.
- **Database Connection Pooling**: Configured with `pool_size=10` and `max_overflow=20` for production-grade connection management.

#### Why This Approach?
- **Combines Backend + AI**: Demonstrates both REST API skills and modern LLM integration.
- **Real-World Applicability**: Article summarization is a practical use case for content management systems, news aggregators, and research tools.
- **Clear CRUD Semantics**: Each HTTP method has a clear, meaningful purpose in the article lifecycle.

---

## 2️⃣ Design Decisions

### Database Schema

#### Table: `articles`

```sql
CREATE TABLE articles (
    id SERIAL PRIMARY KEY,
    url VARCHAR(2048) UNIQUE NOT NULL,
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_articles_url ON articles(url);
CREATE INDEX idx_articles_created_at ON articles(created_at);
```

#### Indexing Strategy

| Index | Purpose | Justification |
|-------|---------|---------------|
| `PRIMARY KEY (id)` | Unique identifier | Fast lookups by ID (most common query pattern) |
| `UNIQUE INDEX (url)` | Duplicate prevention | Enforces business rule: one article per URL. Enables fast duplicate checks before INSERT. |
| `INDEX (created_at)` | Time-based queries | Optimizes future features like "recent articles" or date range filtering. |

**Why No Index on `title` or `content`?**
- Title searches are not part of current requirements
- Full-text search on content would require PostgreSQL `tsvector` (out of scope)
- Premature optimization avoided per YAGNI principle

#### Field Design Choices

- **`url` as VARCHAR(2048)**: Maximum URL length per RFC 2616. Unique constraint enforces business logic.
- **`summary` as TEXT (nullable)**: Allows graceful degradation when LLM API fails. NULL indicates summary generation failed.
- **`created_at` with timezone**: UTC timestamps for international deployments.
- **`updated_at` with `onupdate`**: Automatic timestamp tracking via SQLAlchemy ORM.

---

### Project Structure

```
article-summarizer/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app, startup/shutdown, global handlers
│   ├── config.py                  # Pydantic Settings for env vars
│   ├── database.py                # SQLAlchemy engine, session management
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   └── article.py             # SQLAlchemy ORM model
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── article.py             # Pydantic models (validation)
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── llm_service.py         # Groq API integration
│   │   └── article_service.py     # Business logic
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── dependencies.py        # Dependency injection helpers
│   │   └── endpoints/
│   │       ├── __init__.py
│   │       └── articles.py        # Route handlers
│   │
│   └── middleware/
│       ├── __init__.py
│       └── error_handler.py       # Global exception handlers
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                # Pytest fixtures
│   ├── test_endpoints.py          # Integration tests
│   └── test_services.py           # Unit tests
│
├── .env                           # Environment variables (not in git)
├── .env.example                   # Template for .env
├── .gitignore
├── requirements.txt
└── README.md
```

#### Architectural Pattern: Clean Architecture

**Layered Separation:**

1. **API Layer** (`app/api/endpoints/`): Thin route handlers. Only responsibilities:
   - Parse request data
   - Call service layer
   - Return HTTP responses

2. **Service Layer** (`app/services/`): Business logic. Orchestrates:
   - Data validation
   - External API calls
   - Database operations
   - Error handling

3. **Data Layer** (`app/models/`, `app/database.py`): Persistence logic. Handles:
   - ORM mappings
   - Database connections
   - Query execution

4. **Validation Layer** (`app/schemas/`): Input/output contracts. Enforces:
   - Type safety
   - Data constraints
   - Custom validation rules

**Benefits:**
- **Testability**: Each layer can be tested independently
- **Maintainability**: Changes to one layer don't cascade
- **Scalability**: Easy to swap implementations (e.g., different DB, different LLM)
- **Readability**: Clear separation of concerns

---

### Validation Logic

#### Beyond Basic Type Checking

**1. Custom Pydantic Validators**

```python
@field_validator('content')
@classmethod
def content_must_have_substance(cls, v: str) -> str:
    if len(v.strip()) < 10:
        raise ValueError('Content must be at least 10 characters')
    return v.strip()
```

- **Whitespace Trimming**: Prevents submissions like `"     "` passing length checks
- **Semantic Validation**: Ensures content has substance, not just meets character count

**2. Database-Level Constraints**

```python
url = Column(String(2048), unique=True, nullable=False, index=True)
```

- **UNIQUE Constraint**: Prevents duplicate URLs at database level (race condition protection)
- **NOT NULL Constraint**: Enforces required fields beyond Pydantic (defense in depth)

**3. Service-Level Business Logic**

```python
existing = db.query(Article).filter(Article.url == str(article_data.url)).first()
if existing:
    raise HTTPException(status_code=409, detail="Article with this URL already exists")
```

- **Pre-Query Validation**: Checks duplicates before attempting INSERT
- **Meaningful Error Codes**: Returns `409 Conflict` instead of generic `422`

**4. HTTP Method Constraints**

- **POST**: Requires all fields (URL, title, content)
- **PUT**: All fields optional, updates only provided fields
- **DELETE**: Idempotent (deleting non-existent article returns `404`, not error)

---

### External API Design

#### Groq LLM Integration

**Authentication:**
```python
headers = {
    "Authorization": f"Bearer {self.api_key}",
    "Content-Type": "application/json"
}
```
- API key stored in environment variable (never hardcoded)
- Loaded via Pydantic Settings with validation

**Rate Limit Handling:**
- **Current Implementation**: No explicit retry logic
- **Assumption**: Free tier limits sufficient for demo
- **Production Approach**: Would implement exponential backoff with `tenacity` library

**Timeout Management:**
```python
async with httpx.AsyncClient(timeout=30.0) as client:
    response = await client.post(...)
```
- **30-second timeout**: Prevents hanging on slow API responses
- **Graceful Failure**: Returns `None` on timeout, doesn't crash app

**Error Handling:**
```python
except httpx.TimeoutException:
    logger.error("LLM API timeout")
    return None
except httpx.HTTPStatusError as e:
    logger.error(f"LLM API error: {e.response.status_code}")
    return None
```

**Failure Modes Handled:**
- ❌ Timeout → Return `None`, save article without summary
- ❌ 429 Rate Limit → Return `None`, save article without summary
- ❌ 401 Auth Error → Return `None`, save article without summary
- ❌ 500 Server Error → Return `None`, save article without summary

**Design Philosophy: Never Fail Article Creation Due to External Service**

---

## 3️⃣ Solution Approach

### Step-by-Step Walkthrough

#### POST /articles/ (Create Article with AI Summary)

**Step 1: Client Sends Request**
```bash
POST http://localhost:8000/articles/
Content-Type: application/json

{
  "url": "https://techcrunch.com/ai-article",
  "title": "The Future of AI",
  "content": "Artificial intelligence is transforming industries..."
}
```

**Step 2: FastAPI Receives & Validates**
- Pydantic parses JSON into `ArticleCreate` model
- Validates URL format (must be valid HTTP/HTTPS URL)
- Validates title length (1-500 characters)
- Validates content length (10-50,000 characters)
- Runs custom validators (checks whitespace)
- ❌ If validation fails → Return `422 Unprocessable Entity` with error details

**Step 3: Route Handler Invokes Service**
```python
async def create_article(article: ArticleCreate, db: Session = Depends(get_db)):
    return await article_service.create_article(db, article)
```
- Dependency injection provides database session
- Passes validated data to service layer

**Step 4: Service Checks for Duplicates**
```python
existing = db.query(Article).filter(Article.url == str(article_data.url)).first()
if existing:
    raise HTTPException(status_code=409, detail="URL already exists")
```
- Queries PostgreSQL for existing URL
- ❌ If duplicate → Return `409 Conflict`

**Step 5: External API Call (Groq LLM)**
```python
summary = await llm_service.summarize_text(article_data.content)
```
- Sends article content to Groq API
- Waits up to 30 seconds for response
- ✅ Success → Receives 3-sentence summary
- ❌ Timeout/Error → Returns `None`, continues anyway

**Step 6: Save to Database**
```python
db_article = Article(
    url=str(article_data.url),
    title=article_data.title,
    content=article_data.content,
    summary=summary  # May be None if LLM failed
)
db.add(db_article)
db.commit()
```
- Creates SQLAlchemy ORM object
- Inserts into PostgreSQL
- Automatically sets `created_at` timestamp

**Step 7: Return Response**
```python
return ArticleResponse(
    id=db_article.id,
    url=db_article.url,
    title=db_article.title,
    content=db_article.content,
    summary=db_article.summary,
    created_at=db_article.created_at,
    updated_at=db_article.updated_at
)
```
- Status Code: `201 Created`
- Pydantic serializes ORM object to JSON

---

#### GET /articles/{id} (Retrieve Article)

**Flow:**
1. Validate `article_id` is integer
2. Query PostgreSQL by ID
3. ❌ If not found → `404 Not Found`
4. ✅ If found → Return `200 OK` with article data

---

#### PUT /articles/{id} (Update Article)

**Flow:**
1. Validate `article_id` and update data
2. Query PostgreSQL to verify article exists
3. ❌ If not found → `404 Not Found`
4. Check if `content` field was updated
   - ✅ If yes → Call Groq LLM API to regenerate summary
   - ❌ If no → Keep existing summary
5. Update article fields in PostgreSQL
6. Return `200 OK` with updated article

**Key Feature:** Automatic summary regeneration when content changes

---

#### DELETE /articles/{id} (Delete Article)

**Flow:**
1. Validate `article_id` is integer
2. Query PostgreSQL to verify article exists
3. ❌ If not found → `404 Not Found`
4. ✅ Delete article from PostgreSQL
5. Return `204 No Content` (empty response body)

---

## 4️⃣ Error Handling Strategy

### Global Exception Handlers

#### 1. Pydantic Validation Errors (422)

```python
@app.add_exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Validation error",
            "errors": exc.errors()
        }
    )
```

**Handles:**
- Invalid URL formats
- Missing required fields
- Content too short/long
- Type mismatches

**Example Response:**
```json
{
  "detail": "Validation error",
  "errors": [
    {
      "loc": ["body", "url"],
      "msg": "invalid or missing URL scheme",
      "type": "url_parsing"
    }
  ]
}
```

---

#### 2. Database Errors (503)

```python
@app.add_exception_handler(SQLAlchemyError)
async def database_exception_handler(request, exc):
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Database temporarily unavailable",
            "error_type": "database_error"
        }
    )
```

**Handles:**
- PostgreSQL connection failures
- Query timeouts
- Transaction deadlocks

**Design Choice:** Returns `503 Service Unavailable` instead of `500` to indicate temporary issue.

---

#### 3. Business Logic Errors (404, 409)

```python
# In article_service.py
if existing:
    raise HTTPException(status_code=409, detail="URL already exists")

if not article:
    raise HTTPException(status_code=404, detail=f"Article {id} not found")
```

**Handles:**
- Duplicate URL submissions → `409 Conflict`
- Missing article IDs → `404 Not Found`

---

#### 4. External API Failures (Graceful Degradation)

```python
# In llm_service.py
try:
    response = await client.post(url, json=payload, timeout=30.0)
    return response.json()["choices"][0]["message"]["content"]
except httpx.TimeoutException:
    logger.error("LLM timeout")
    return None  # Don't crash, continue without summary
except httpx.HTTPStatusError:
    logger.error("LLM API error")
    return None
```

**Strategy:** External service failures never block core functionality.

**Result:** Article saved with `summary=null` instead of failing entire request.

---

### Error Response Examples

#### 404 Not Found
```bash
GET /articles/999

# Response
{
  "detail": "Article with id 999 not found"
}
```

#### 409 Conflict
```bash
POST /articles/
{
  "url": "https://existing-url.com",
  ...
}

# Response
{
  "detail": "Article with URL 'https://existing-url.com' already exists"
}
```

#### 422 Validation Error
```bash
POST /articles/
{
  "url": "invalid-url",
  "title": "",
  "content": "Short"
}

# Response
{
  "detail": "Validation error",
  "errors": [
    {"loc": ["body", "url"], "msg": "invalid URL scheme", ...},
    {"loc": ["body", "title"], "msg": "Title cannot be empty", ...},
    {"loc": ["body", "content"], "msg": "Content must be at least 10 characters", ...}
  ]
}
```

---

### Logging Strategy

**Levels Used:**
- `INFO`: Normal operations (article created, updated, deleted)
- `WARNING`: Expected errors (duplicate URL, article not found)
- `ERROR`: External failures (LLM timeout, database connection)
- `CRITICAL`: Unexpected exceptions (should never happen)

**Example Logs:**
```
2026-01-07 19:30:15 - app.services.article_service - INFO - Created article ID 1: The Future of AI
2026-01-07 19:31:20 - app.services.llm_service - ERROR - LLM API timeout - request took longer than 30 seconds
2026-01-07 19:32:45 - app.services.article_service - WARNING - Attempted to create duplicate article: https://example.com/existing
```

---

## 5️⃣ How to Run the Project

### Prerequisites

- **Python 3.10+** (Tested with Python 3.13)
- **PostgreSQL 15+** (Tested with PostgreSQL 18)
- **Groq API Key** (Free tier: [https://console.groq.com/](https://console.groq.com/))

---

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd article-summarizer
```

---

### Step 2: Set Up PostgreSQL

#### Using pgAdmin (Windows)

1. **Open pgAdmin 4**

2. **Create User:**
   - Right-click "Login/Group Roles" → "Create" → "Login/Group Role"
   - **General Tab**: Name = `articleuser`
   - **Definition Tab**: Password = `articlepass123`
   - **Privileges Tab**: Check `Can login?`, `Create databases?`
   - Click "Save"

3. **Create Database:**
   - Right-click "Databases" → "Create" → "Database"
   - **General Tab**: Database = `article_db`, Owner = `articleuser`
   - Click "Save"

#### Using psql (Mac/Linux)

```bash
# Start PostgreSQL
sudo systemctl start postgresql  # Linux
brew services start postgresql@15  # Mac

# Create user and database
psql postgres
CREATE USER articleuser WITH PASSWORD 'articlepass123';
CREATE DATABASE article_db OWNER articleuser;
GRANT ALL PRIVILEGES ON DATABASE article_db TO articleuser;
\q
```

---

### Step 3: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate

# You should see (venv) in your prompt
```

---

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

**Expected output:**
```
Successfully installed fastapi-0.115.0 uvicorn-0.32.1 sqlalchemy-2.0.36 ...
```

---

### Step 5: Configure Environment Variables

Create a `.env` file in the project root:

```bash
# Copy example
cp .env.example .env

# Edit with your values
# Windows: notepad .env
# Mac/Linux: nano .env
```

**File: `.env`**
```env
DATABASE_URL=postgresql://articleuser:articlepass123@localhost:5432/article_db
GROQ_API_KEY=gsk_your_actual_api_key_here
GROQ_API_URL=https://api.groq.com/openai/v1/chat/completions
ENVIRONMENT=development
```

**Important:** Replace `gsk_your_actual_api_key_here` with your actual Groq API key from [console.groq.com](https://console.groq.com/).

---

### Step 6: Verify Database Connection

```bash
python -c "from app.database import engine; from sqlalchemy import text; conn = engine.connect(); conn.execute(text('SELECT 1')); print('✅ Database connected successfully'); conn.close()"
```

**Expected output:**
```
✅ Database connected successfully
```

❌ **If error:** Check PostgreSQL is running and `.env` credentials are correct.

---

### Step 7: Run the Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Expected output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [12345]
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
==================================================
Article Summarizer API Starting
Environment: development
Database: localhost:5432/article_db
Swagger UI available at: /docs
ReDoc available at: /redoc
==================================================
INFO:     Application startup complete.
```

**The API is now running!** 🚀

---

### Step 8: Verify Installation

#### Health Check

Open browser: [http://localhost:8000/health](http://localhost:8000/health)

**Expected response:**
```json
{
  "status": "healthy",
  "database": "connected",
  "environment": "development"
}
```

#### Interactive API Documentation

Open browser: [http://localhost:8000/docs](http://localhost:8000/docs)

You should see the Swagger UI with all 4 endpoints.

---

## 📚 API Documentation

### Base URL

```
http://localhost:8000
```

---

### Endpoints

#### 1. Create Article (POST)

**Endpoint:** `POST /articles/`

**Description:** Create a new article with AI-generated summary.

**Request Body:**
```json
{
  "url": "https://example.com/article",
  "title": "Article Title",
  "content": "Full article text (minimum 10 characters)..."
}
```

**Success Response (201 Created):**
```json
{
  "id": 1,
  "url": "https://example.com/article",
  "title": "Article Title",
  "content": "Full article text...",
  "summary": "AI-generated 3-sentence summary of the article.",
  "created_at": "2026-01-07T19:30:00.123456Z",
  "updated_at": null
}
```

**Error Responses:**
- `409 Conflict` - URL already exists
- `422 Validation Error` - Invalid data (bad URL, empty title, short content)

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/articles/" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://techcrunch.com/ai-revolution",
    "title": "The AI Revolution",
    "content": "Artificial intelligence is transforming industries across the globe..."
  }'
```

---

#### 2. Get Article (GET)

**Endpoint:** `GET /articles/{article_id}`

**Description:** Retrieve a specific article by ID.

**Success Response (200 OK):**
```json
{
  "id": 1,
  "url": "https://example.com/article",
  "title": "Article Title",
  "content": "Full article text...",
  "summary": "AI-generated summary",
  "created_at": "2026-01-07T19:30:00.123456Z",
  "updated_at": null
}
```

**Error Responses:**
- `404 Not Found` - Article with given ID doesn't exist

**cURL Example:**
```bash
curl "http://localhost:8000/articles/1"
```

---

#### 3. Update Article (PUT)

**Endpoint:** `PUT /articles/{article_id}`

**Description:** Update article fields. If content is updated, summary is automatically regenerated.

**Request Body (all fields optional):**
```json
{
  "title": "Updated Title",
  "content": "Updated content triggers summary regeneration..."
}
```

**Success Response (200 OK):**
```json
{
  "id": 1,
  "url": "https://example.com/article",
  "title": "Updated Title",
  "content": "Updated content...",
  "summary": "Newly generated summary based on updated content.",
  "created_at": "2026-01-07T19:30:00.123456Z",
  "updated_at": "2026-01-07T19:35:00.789012Z"
}
```

**Error Responses:**
- `404 Not Found` - Article doesn't exist
- `422 Validation Error` - Invalid update data

**cURL Example:**
```bash
curl -X PUT "http://localhost:8000/articles/1" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Updated: The AI Revolution"
  }'
```

---

#### 4. Delete Article (DELETE)

**Endpoint:** `DELETE /articles/{article_id}`

**Description:** Permanently delete an article.

**Success Response (204 No Content):**
```
(Empty response body)
```

**Error Responses:**
- `404 Not Found` - Article doesn't exist

**cURL Example:**
```bash
curl -X DELETE "http://localhost:8000/articles/1"
```

---

### Interactive Documentation

**Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- Try out endpoints directly in browser
- See request/response schemas
- Test error cases

**ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
- Alternative documentation format
- Better for reading full API specs

## 📸 Screenshots

### Swagger UI - Interactive API Documentation
![Swagger UI](screenshots/01-swagger-ui.png)

*All 4 RESTful endpoints visible in the interactive Swagger UI interface.*

---

### Create Article with AI Summary (POST)
![POST Request Success](screenshots/02-post-request_1.png)
![POST Request Success](screenshots/02-post-request_2.png)
![POST Request Success](screenshots/02-post-request_3.png)

*Article successfully created with AI-generated 3-sentence summary. Returns `201 Created` status.*

---

### Retrieve Article (GET)
![GET Request](screenshots/03-get-request_1.png)
![GET Request](screenshots/03-get-request_2.png)
![GET Request](screenshots/03-get-request_3.png)

*Retrieved article with all details including AI summary. Returns `200 OK` status.*

---

### Update Article (PUT)
![PUT Request](screenshots/04-put-request_1.png)
![PUT Request](screenshots/04-put-request_2.png)

*Article updated successfully. Content changes trigger automatic summary regeneration. Returns `200 OK` status.*

---

### Delete Article (DELETE)
![DELETE Request](screenshots/05-delete-request_1.png)
![DELETE Request](screenshots/05-delete-request_2.png)
![DELETE Request](screenshots/05-delete-request_3.png)

*Article permanently deleted from database. Returns `204 No Content` status.*

---

### Error Handling - 404 Not Found
![404 Error](screenshots/06-error-404.png)

*Attempting to access non-existent article returns proper 404 error.*

---

### Error Handling - 409 Conflict
![409 Conflict](screenshots/07-error-409.png)

*Duplicate URL submission rejected with 409 Conflict status.*

---

### Error Handling - 422 Validation Error
![422 Validation Error](screenshots/08-error-422.png)

*Invalid input data (empty title, short content, bad URL) returns detailed validation errors.*

---

### Test Suite Results
![All Tests Passing](screenshots/09-tests-passing.png)

*Complete test suite with 27 tests passing, achieving 93% code coverage.*

---

### Database Schema
![PostgreSQL Database](screenshots/10-database.png)

*Articles table in PostgreSQL showing indexed columns and stored data.*

---

### Health Check Endpoint
![Health Check](screenshots/11-health-check.png)

*API health status showing database connectivity and environment configuration.*

---


---

## 🧪 Testing

### Run All Tests

```bash
pytest -v
```

**Expected output:**
```
============================= test session starts =============================
collected 27 items

tests/test_endpoints.py::TestArticleEndpoints::test_root_endpoint PASSED     [ 3%]
tests/test_endpoints.py::TestArticleEndpoints::test_health_check PASSED      [ 7%]
tests/test_endpoints.py::TestCreateArticle::test_create_article_success PASSED [11%]
tests/test_endpoints.py::TestCreateArticle::test_create_article_llm_failure PASSED [14%]
...
tests/test_services.py::TestLLMService::test_summarize_text_success PASSED   [85%]
...

============================= 27 passed in 3.45s =============================
```

---

### Run Tests with Coverage

```bash
pytest --cov=app --cov-report=html --cov-report=term
```

**Expected coverage:** ~93%

**View HTML report:**
```bash
# Windows
start htmlcov\index.html

# Mac
open htmlcov/index.html

# Linux
xdg-open htmlcov/index.html
```

---

### Test Categories

#### Unit Tests (`tests/test_services.py`)

Tests individual components in isolation:

- **LLM Service:**
  - ✅ Successful API call
  - ✅ Timeout handling
  - ✅ HTTP error handling

- **Article Service:**
  - ✅ Duplicate URL detection
  - ✅ 404 handling for missing articles

#### Integration Tests (`tests/test_endpoints.py`)

Tests complete request/response cycles:

- **POST /articles/:**
  - ✅ Create with AI summary (201)
  - ✅ Graceful degradation when LLM fails
  - ✅ Reject duplicate URLs (409)
  - ✅ Validation errors (422)

- **GET /articles/{id}:**
  - ✅ Retrieve existing article (200)
  - ✅ Article not found (404)

- **PUT /articles/{id}:**
  - ✅ Update title only
  - ✅ Update content (regenerates summary)
  - ✅ Article not found (404)

- **DELETE /articles/{id}:**
  - ✅ Delete article (204)
  - ✅ Article not found (404)
  - ✅ Idempotency (second delete returns 404)

---

### Mocking Strategy

**External API Mocked:**
```python
with patch('app.services.llm_service.llm_service.summarize_text', 
           new_callable=AsyncMock, return_value="Test summary"):
    response = client.post("/articles/", json=article_data)
```

**Database Mocked:**
- Tests use SQLite in-memory database
- Fast execution (~3 seconds for 27 tests)
- No need for real PostgreSQL during testing

---

## 📁 Project Structure

```
article-summarizer/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app, global handlers, startup/shutdown
│   ├── config.py                  # Pydantic Settings (env var management)
│   ├── database.py                # SQLAlchemy engine, session, dependency injection
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   └── article.py             # SQLAlchemy ORM model
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── article.py             # Pydantic models (validation schemas)
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── llm_service.py         # Groq LLM API integration
│   │   └── article_service.py     # Business logic (CRUD operations)
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── dependencies.py        # Shared dependencies
│   │   └── endpoints/
│   │       ├── __init__.py
│   │       └── articles.py        # HTTP route handlers
│   │
│   └── middleware/
│       ├── __init__.py
│       └── error_handler.py       # Global exception handlers
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                # Pytest fixtures (test DB, client)
│   ├── test_endpoints.py          # Integration tests (22 tests)
│   └── test_services.py           # Unit tests (5 tests)
│
├── .env                           # Environment variables (not in git)
├── .env.example                   # Template for environment variables
├── .gitignore                     # Git ignore patterns
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

---

## 🛠️ Technologies Used

| Category | Technology | Version | Purpose |
|----------|-----------|---------|---------|
| **Framework** | FastAPI | 0.115.0 | REST API framework |
| **Database** | PostgreSQL | 18 | Data persistence |
| **ORM** | SQLAlchemy | 2.0.36 | Database abstraction |
| **Validation** | Pydantic | 2.10.3 | Request/response validation |
| **HTTP Client** | HTTPX | 0.28.1 | Async external API calls |
| **Testing** | Pytest | 8.3.4 | Test framework |
| **ASGI Server** | Uvicorn | 0.32.1 | Production server |
| **External API** | Groq LLM | llama-3.1-8b-instant | Article summarization |

---

## 🎯 Key Features

✅ **4 RESTful Endpoints** - Complete CRUD operations  
✅ **External API Integration** - Groq LLM for AI summaries  
✅ **Comprehensive Validation** - Pydantic models + custom validators  
✅ **Error Handling** - Global handlers for 404, 409, 422, 503  
✅ **Graceful Degradation** - Articles saved even if LLM fails  
✅ **Clean Architecture** - Layered design (API, Service, Data)  
✅ **Async Operations** - Non-blocking external API calls  
✅ **Database Pooling** - Production-grade connection management  
✅ **Comprehensive Tests** - 27 tests, 93% coverage  
✅ **Interactive Docs** - Auto-generated Swagger UI  

---

## 🐛 Troubleshooting

### Issue: "Database connection failed"

**Solution:**
```bash
# Check PostgreSQL is running
# Windows (Services):
services.msc → Find "postgresql-x64-18" → Start

# Mac:
brew services list
brew services start postgresql@15

# Linux:
sudo systemctl status postgresql
sudo systemctl start postgresql

# Test connection:
psql -U articleuser -d article_db -h localhost
# Password: articlepass123
```

---

### Issue: "ModuleNotFoundError: No module named 'app'"

**Solution:**
```bash
# Ensure you're in project root directory
cd article-summarizer

# Run with module syntax
python -m uvicorn app.main:app --reload
```

---

### Issue: "Groq API errors"

**Solution:**
1. Verify API key in `.env` file
2. Check key is valid at [console.groq.com](https://console.groq.com/)
3. Articles will still save with `summary=null` (graceful degradation)

---

### Issue: "Port 8000 already in use"

**Solution:**
```bash
# Use different port
uvicorn app.main:app --reload --port 8001

# Or kill process using port 8000
# Windows:
netstat -ano | findstr :8000
taskkill /PID <process_id> /F

# Mac/Linux:
lsof -ti:8000 | xargs kill -9
```

---

## 📝 Environment Variables

Create a `.env` file with these variables:

```env
# PostgreSQL Database Connection
DATABASE_URL=postgresql://articleuser:articlepass123@localhost:5432/article_db

# Groq LLM API Configuration
GROQ_API_KEY=gsk_your_api_key_here
GROQ_API_URL=https://api.groq.com/openai/v1/chat/completions

# Application Environment
ENVIRONMENT=development
```

**Security Note:** Never commit `.env` file to Git. Use `.env.example` as template.

---

## 🚀 Future Enhancements

### Potential Improvements

1. **Pagination:** Add `GET /articles/?page=1&limit=10` for listing articles
2. **Search:** Full-text search on title/content using PostgreSQL `tsvector`
3. **Caching:** Redis cache for frequently accessed articles
4. **Rate Limiting:** Prevent API abuse with `slowapi`
5. **Authentication:** OAuth2/JWT for user-specific articles
6. **Soft Deletes:** Add `deleted_at` column instead of hard deletes
7. **Async Background Jobs:** Celery for summary regeneration queue
8. **Metrics:** Prometheus endpoint for monitoring
9. **Docker:** Containerization for easier deployment

---

## 📄 License

This project is created as a take-home assessment for a Backend Engineer position.

---

## 👤 Author

**Your Name**  
Email: santhosharun31@example.com  
GitHub: (https://github.com/santhosharun18)  
LinkedIn: https://www.linkedin.com/in/santhosh-d-2a6ba3221

---

## 🙏 Acknowledgments

- **FastAPI** - Modern, fast web framework
- **Groq** - Free LLM API for summarization
- **PostgreSQL** - Robust database system
- **Pydantic** - Data validation library

---

**Last Updated:** January 7, 2026

**Status:** ✅ Production Ready
