# Support Hub - AI-Powered Customer Support Analytics

A Streamlit in Snowflake (SiS) application that provides AI-powered analytics and semantic search capabilities for customer support data using Snowflake Cortex.

## Features

- **Ticket Analytics** - Interactive dashboards with priority distribution, status breakdown, and resolution metrics
- **Chat Analytics** - Analyze customer chat conversations with sentiment and category insights
- **AI-Powered Search** - RAG (Retrieval Augmented Generation) chat interface using Cortex Search + Cortex Complete
- **AI Assistant** - Multi-service assistant supporting Cortex Analyst (Text-to-SQL) and Cortex Search

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Streamlit in Snowflake                        │
├─────────────────────────────────────────────────────────────────┤
│  Home.py          │  1_Tickets.py    │  2_Chats.py              │
│  Dashboard        │  Ticket Analytics│  Chat Analytics          │
├───────────────────┼──────────────────┼──────────────────────────┤
│  3_Search.py                         │  4_Assistant.py          │
│  RAG Chat (Cortex Search + Complete) │  Multi-Service Assistant │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Snowflake Cortex Services                     │
├─────────────────────────────────────────────────────────────────┤
│  Cortex Search Services          │  Cortex LLM Functions        │
│  • TICKET_SEARCH                 │  • COMPLETE (mistral-large2) │
│  • CHAT_SEARCH                   │  • Cortex Analyst            │
│  • CX_SEARCH (Call Transcripts)  │                              │
│  • PDF_SEARCH (Documentation)    │                              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Data Layer (SUPPORT_DB.RAW)                   │
├─────────────────────────────────────────────────────────────────┤
│  SUPPORT_TICKETS  │  CHAT_LOGS  │  SUMMARIZED_RECORDS           │
│  TRANSLATED_RECORDS  │  PARSED_PDFS_FLATTENED                   │
└─────────────────────────────────────────────────────────────────┘
```

## Prerequisites

### Snowflake Requirements
- Snowflake account with Cortex enabled
- Role with permissions to:
  - Create/access databases, schemas, tables
  - Create/query Cortex Search Services
  - Use Cortex LLM functions (COMPLETE)
  - Create Streamlit apps

### Required Snowflake Objects
- **Database**: `SUPPORT_DB`
- **Schema**: `RAW`
- **Warehouse**: `XS_WH` (or any available warehouse)
- **Stage**: `SUPPORT_HUB_STAGE`

## Installation

### 1. Clone the Repository

```bash
git clone git@github.com:sfc-gh-hmukkisa/support_assitance.git
cd support_assitance
```

### 2. Create Snowflake Objects

```sql
-- Create database and schema
CREATE DATABASE IF NOT EXISTS SUPPORT_DB;
CREATE SCHEMA IF NOT EXISTS SUPPORT_DB.RAW;

-- Create stage for Streamlit app
CREATE STAGE IF NOT EXISTS SUPPORT_DB.RAW.SUPPORT_HUB_STAGE
  DIRECTORY = (ENABLE = TRUE);
```

### 3. Deploy to Snowflake Stage

```bash
# Using Snowflake CLI (snow)
snow stage copy support_app/Home.py @SUPPORT_DB.RAW.SUPPORT_HUB_STAGE/ --overwrite
snow stage copy support_app/pages/ @SUPPORT_DB.RAW.SUPPORT_HUB_STAGE/pages/ --overwrite
snow stage copy support_app/support_semantic_model.yaml @SUPPORT_DB.RAW.SUPPORT_HUB_STAGE/ --overwrite
```

### 4. Create Cortex Search Services

```sql
-- Ticket Search Service
CREATE OR REPLACE CORTEX SEARCH SERVICE SUPPORT_DB.RAW.TICKET_SEARCH
  ON DESCRIPTION
  ATTRIBUTES PRIORITY, STATUS, SELF_REPORTED_CATEGORY, PRODUCT_AFFECTED, ASSIGNED_AGENT
  WAREHOUSE = XS_WH
  TARGET_LAG = '1 hour'
  AS (
    SELECT TICKET_ID, TICKET_NUMBER, SUBJECT, DESCRIPTION, PRIORITY, STATUS,
           SELF_REPORTED_CATEGORY, PRODUCT_AFFECTED, ASSIGNED_AGENT, CUSTOMER_NAME, CREATED_DATE
    FROM SUPPORT_DB.RAW.SUPPORT_TICKETS
    WHERE DESCRIPTION IS NOT NULL
  );

-- Chat Search Service
CREATE OR REPLACE CORTEX SEARCH SERVICE SUPPORT_DB.RAW.CHAT_SEARCH
  ON MESSAGES
  ATTRIBUTES SELF_REPORTED_CATEGORY, RESOLUTION_STATUS, PRODUCT_MENTIONED, SELF_REPORTED_SENTIMENT
  WAREHOUSE = XS_WH
  TARGET_LAG = '1 hour'
  AS (
    SELECT CHAT_ID, CUSTOMER_NAME, AGENT_NAME, SELF_REPORTED_CATEGORY, SELF_REPORTED_SENTIMENT,
           RESOLUTION_STATUS, PRODUCT_MENTIONED, MESSAGES, CHAT_TIMESTAMP
    FROM SUPPORT_DB.RAW.CHAT_LOGS
    WHERE MESSAGES IS NOT NULL
  );

-- Call Transcript Search Service
CREATE OR REPLACE CORTEX SEARCH SERVICE SUPPORT_DB.RAW.CX_SEARCH
  ON TRANSLATED_TEXT
  ATTRIBUTES CALL_CATEGORY, SENTIMENT_LABEL
  WAREHOUSE = XS_WH
  TARGET_LAG = '1 hour'
  AS (
    SELECT FILE_NAME, TRANSLATED_TEXT, CALL_CATEGORY, SENTIMENT_LABEL, 
           CALL_SUMMARY::VARCHAR AS CALL_SUMMARY
    FROM SUPPORT_DB.RAW.SUMMARIZED_RECORDS
    WHERE TRANSLATED_TEXT IS NOT NULL
  );

-- Documentation Search Service
CREATE OR REPLACE CORTEX SEARCH SERVICE SUPPORT_DB.RAW.PDF_SEARCH
  ON PAGE_CONTENT
  ATTRIBUTES FILE_NAME, PAGE_INDEX
  WAREHOUSE = XS_WH
  TARGET_LAG = '1 hour'
  AS (
    SELECT CHUNK_ID, FILE_NAME, FILE_PATH, PAGE_INDEX, PAGE_CONTENT
    FROM SUPPORT_DB.RAW.PARSED_PDFS_FLATTENED
    WHERE PAGE_CONTENT IS NOT NULL
  );
```

### 5. Create Streamlit App in Snowflake

```sql
CREATE OR REPLACE STREAMLIT SUPPORT_DB.RAW.SUPPORT_HUB_APP
  ROOT_LOCATION = '@SUPPORT_DB.RAW.SUPPORT_HUB_STAGE'
  MAIN_FILE = 'Home.py'
  QUERY_WAREHOUSE = 'XS_WH'
  COMMENT = 'AI-Powered Support Hub with Cortex Search and Analytics';
```

## Project Structure

```
support_assitance/
├── support_app/
│   ├── Home.py                         # Main dashboard
│   ├── support_semantic_model.yaml     # Cortex Analyst semantic model
│   └── pages/
│       ├── 1_Tickets.py                # Ticket analytics
│       ├── 2_Chats.py                  # Chat analytics
│       ├── 3_Search.py                 # RAG chat interface
│       └── 4_Assistant.py              # Multi-service AI assistant
├── .gitignore
└── README.md
```

## Usage

### RAG Chat (3_Search.py)
The AI-powered search page provides a conversational interface to query your support data:

1. Select a data source (Call Transcripts, Support Tickets, or Chat Logs)
2. Ask questions in natural language
3. The system retrieves relevant context using Cortex Search
4. Generates responses using Cortex Complete (LLM)

**Configuration Options:**
- **Model**: Select LLM (mistral-large2, llama3.1-70b, etc.)
- **Context Chunks**: Number of documents to retrieve (1-10)
- **Chat History**: Include conversation context for follow-up questions
- **Debug Mode**: View retrieved context documents

### AI Assistant (4_Assistant.py)
Multi-service assistant supporting:
- **Cortex Analyst**: Text-to-SQL queries for analytics
- **Cortex Search**: Semantic search across all data sources

## Configuration

### Supported LLM Models
- `mistral-large2` (default)
- `llama3.1-70b`
- `llama3.1-8b`
- `mistral-7b`

### Cortex Search Services
| Service | Description | Search Column |
|---------|-------------|---------------|
| TICKET_SEARCH | Support tickets | DESCRIPTION |
| CHAT_SEARCH | Chat conversations | MESSAGES |
| CX_SEARCH | Call transcripts | TRANSLATED_TEXT |
| PDF_SEARCH | Documentation | PAGE_CONTENT |

## Troubleshooting

### Common Issues

1. **"Cortex Search service not found"**
   - Ensure the search services are created (see Installation step 4)
   - Verify the service names match the constants in the code

2. **"Model not available"**
   - Check model availability in your Snowflake region
   - Try a different model from the dropdown

3. **Streamlit errors**
   - Streamlit in Snowflake uses older APIs
   - Use `st.experimental_rerun()` instead of `st.rerun()`

## License

Internal use only. Snowflake proprietary.

## Contributing

1. Create a feature branch
2. Make changes
3. Test in Snowflake
4. Submit pull request
