# Support Hub Application - Implementation Guide

A comprehensive AI-powered customer support analytics application built on Snowflake using Cortex AI services.

---

## Table of Contents

1. [Application Overview](#application-overview)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Implementation Steps](#implementation-steps)
   - [Step 1: Create Database and Schema](#step-1-create-database-and-schema)
   - [Step 2: Create Warehouse](#step-2-create-warehouse)
   - [Step 3: Create Role and Grants](#step-3-create-role-and-grants)
   - [Step 4: Create Stages and File Formats](#step-4-create-stages-and-file-formats)
   - [Step 5: Create Tables](#step-5-create-tables)
   - [Step 6: Load Sample Data](#step-6-load-sample-data)
   - [Step 7: Create Snowpipes for Auto-Ingestion](#step-7-create-snowpipes-for-auto-ingestion)
   - [Step 8: Process Audio with Cortex AI](#step-8-process-audio-with-cortex-ai)
   - [Step 9: Parse Documents with Cortex AI](#step-9-parse-documents-with-cortex-ai)
   - [Step 10: Create View](#step-10-create-view)
   - [Step 11: Create Cortex Search Services](#step-11-create-cortex-search-services)
   - [Step 12: Upload Semantic Model](#step-12-upload-semantic-model)
   - [Step 13: Create Cortex Agent](#step-13-create-cortex-agent)
   - [Step 14: Create Git Integration](#step-14-create-git-integration)
   - [Step 15: Create Git Repository](#step-15-create-git-repository)
   - [Step 16: Deploy Streamlit Application from Git](#step-16-deploy-streamlit-application-from-git)
5. [Object Reference](#object-reference)
6. [Application Pages](#application-pages)
7. [Troubleshooting](#troubleshooting)

---

## Application Overview

The **Support Hub** is an AI-powered customer support analytics application that provides:

- **Ticket Analytics**: Interactive dashboards for support ticket metrics, agent performance, and category analysis
- **Chat Analytics**: Analysis of customer chat conversations with sentiment tracking
- **AI Assistant**: Natural language interface powered by Cortex Agent that can query structured data (via Cortex Analyst) and search unstructured content (via Cortex Search)

### Key Features

| Feature | Technology | Description |
|---------|------------|-------------|
| Text-to-SQL | Cortex Analyst | Convert natural language to SQL queries |
| Semantic Search | Cortex Search | Search tickets, chats, calls, and documents |
| AI Orchestration | Cortex Agent | Intelligent routing across multiple tools |
| Dashboards | Streamlit in Snowflake | Interactive visualizations |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         STREAMLIT APPLICATION (from Git)                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │    Home      │  │   Tickets    │  │    Chats     │  │  Assistant   │        │
│  │  (Home.py)   │  │(1_Tickets.py)│  │ (2_Chats.py) │  │(3_Assistant) │        │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────┬───────┘        │
└────────────────────────────────────────────────────────────────┼────────────────┘
                                                                 │
                                                                 ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                            CORTEX AGENT                                         │
│                      (SUPPORT_HUB_AGENT / claude-3-5-sonnet)                    │
│  ┌────────────────────────────────────────────────────────────────────────┐     │
│  │                         Tool Orchestration                             │     │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │     │
│  │  │ Analyst  │ │ Ticket   │ │  Chat    │ │  Call    │ │   Doc    │   │     │
│  │  │  (SQL)   │ │ Search   │ │ Search   │ │ Search   │ │ Search   │   │     │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘   │     │
│  └───────┼────────────┼────────────┼────────────┼────────────┼──────────┘     │
└──────────┼────────────┼────────────┼────────────┼────────────┼────────────────┘
           │            │            │            │            │
           ▼            ▼            ▼            ▼            ▼
┌──────────────────┐  ┌──────────────────────────────────────────────────────────┐
│  SEMANTIC MODEL  │  │              CORTEX SEARCH SERVICES                      │
│  (YAML on stage) │  │  ┌─────────────┐ ┌─────────────┐ ┌──────────────┐      │
│                  │  │  │TICKET_SEARCH│ │ CHAT_SEARCH │ │  CX_SEARCH   │      │
│                  │  │  └──────┬──────┘ └──────┬──────┘ └──────┬───────┘      │
│                  │  │  ┌─────────────┐                                        │
│                  │  │  │ PDF_SEARCH  │                                        │
│                  │  │  └──────┬──────┘                                        │
└────────┬─────────┘  └────────┼───────────────┼───────────────┼────────────────┘
         │                     │               │               │
         ▼                     ▼               ▼               ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              DATA TABLES                                        │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐  ┌────────────────┐  │
│  │SUPPORT_TICKETS│  │   CHAT_LOGS   │  │  SUMMARIZED_  │  │PARSED_PDFS_    │  │
│  │  (from CSV)   │  │  (from CSV)   │  │  RECORDS      │  │FLATTENED (view)│  │
│  └───────────────┘  └───────────────┘  └───────┬───────┘  └───────┬────────┘  │
└────────────────────────────────────────────────┼──────────────────┼────────────┘
                                                 │                  │
                      ┌──────────────────────────┘                  │
                      ▼                                             ▼
┌─────────────────────────────────────────┐  ┌────────────────────────────────────┐
│         AUDIO AI PIPELINE (Step 8)      │  │   DOCUMENT PIPELINE (Step 9)       │
│                                         │  │                                    │
│  Audio Files (CS_CALLS stage)           │  │  PDF Files (CS_DOCS stage)         │
│         │                               │  │         │                          │
│         ▼  AI_TRANSCRIBE                │  │         ▼  AI_PARSE_DOCUMENT       │
│  RAW_TRANSCRIBE_RECORDS                 │  │  PARSED_PDFS_RAW                   │
│         │                               │  │         │                          │
│         ▼  FLATTEN + ARRAY_AGG          │  │         ▼  FLATTEN (view)          │
│  TRANSCRIPTS                            │  │  PARSED_PDFS_FLATTENED             │
│         │                               │  │                                    │
│         ▼  AI_TRANSLATE                 │  └────────────────────────────────────┘
│  TRANSLATED_RECORDS                     │
│         │                               │
│         ▼  AI_SENTIMENT + AI_CLASSIFY   │
│         ▼  + AI_COMPLETE                │
│  SUMMARIZED_RECORDS                     │
└─────────────────────────────────────────┘
                      ▲
                      │
┌─────────────────────────────────────────────────────────────────────────────────┐
│                          EXTERNAL DATA SOURCES                                  │
│  ┌─────────────────────────┐  ┌──────────────────┐  ┌───────────────────────┐  │
│  │   DATA_STAGE (S3)       │  │  AUDIO_RAW_STG   │  │COMPANY_DOCUMENTS_EXT  │  │
│  │  CSV / Audio / Docs     │  │  (sample data)   │  │  (sample data)        │  │
│  └─────────────────────────┘  └──────────────────┘  └───────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Prerequisites

### Required Snowflake Features

- **Snowflake Account** with access to:
  - Cortex AI (Cortex Analyst, Cortex Search, Cortex Agent)
  - Streamlit in Snowflake
  - Warehouse compute

### Required Privileges

- `ACCOUNTADMIN` or role with:
  - `CREATE DATABASE`
  - `CREATE WAREHOUSE`
  - `CREATE ROLE`
  - `CREATE CORTEX SEARCH SERVICE`
  - `CREATE AGENT`
  - `CREATE STREAMLIT`

### Snowflake Region Requirements

Cortex features availability varies by region. Check:
- [Cortex LLM Functions Availability](https://docs.snowflake.com/en/user-guide/snowflake-cortex/llm-functions#availability)
- [Cortex Search Availability](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-search/cortex-search-overview#region-availability)

---

## Implementation Steps

### Step 1: Create Database and Schema

Create the database and schema to hold all application objects.

```sql
-- Create database
CREATE DATABASE IF NOT EXISTS SUPPORT_DB
    COMMENT = 'Database for Support Hub Application';

-- Create schema
CREATE SCHEMA IF NOT EXISTS SUPPORT_DB.RAW
    COMMENT = 'Schema for raw support data and application objects';

-- Set context
USE DATABASE SUPPORT_DB;
USE SCHEMA RAW;
```

**Documentation**: [CREATE DATABASE](https://docs.snowflake.com/en/sql-reference/sql/create-database) | [CREATE SCHEMA](https://docs.snowflake.com/en/sql-reference/sql/create-schema)

---

### Step 2: Create Warehouse

Create a warehouse for query execution and Cortex services.

```sql
-- Create warehouse for the application
CREATE WAREHOUSE IF NOT EXISTS SUPPORT_AGENT_WH
    WAREHOUSE_SIZE = 'X-SMALL'
    AUTO_SUSPEND = 300
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
    COMMENT = 'Warehouse for Support Hub application';

-- Set as default
USE WAREHOUSE SUPPORT_AGENT_WH;
```

**Documentation**: [CREATE WAREHOUSE](https://docs.snowflake.com/en/sql-reference/sql/create-warehouse)

---

### Step 3: Create Role and Grants

Create a dedicated role for the application with necessary privileges.

```sql
-- Create application role
CREATE ROLE IF NOT EXISTS SUPPORT_AGENT_RL
    COMMENT = 'Role for Support Hub application';

-- Grant warehouse usage
GRANT USAGE ON WAREHOUSE SUPPORT_AGENT_WH TO ROLE SUPPORT_AGENT_RL;
GRANT OPERATE ON WAREHOUSE SUPPORT_AGENT_WH TO ROLE SUPPORT_AGENT_RL;

-- Grant database and schema access
GRANT USAGE ON DATABASE SUPPORT_DB TO ROLE SUPPORT_AGENT_RL;
GRANT ALL PRIVILEGES ON SCHEMA SUPPORT_DB.RAW TO ROLE SUPPORT_AGENT_RL;

-- Grant Streamlit creation privilege
GRANT CREATE STREAMLIT ON SCHEMA SUPPORT_DB.RAW TO ROLE SUPPORT_AGENT_RL;

-- Grant Cortex privileges (account level)
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE SUPPORT_AGENT_RL;

-- Grant role to your user
GRANT ROLE SUPPORT_AGENT_RL TO USER <YOUR_USERNAME>;

-- Set as primary role (optional)
-- ALTER USER <YOUR_USERNAME> SET DEFAULT_ROLE = SUPPORT_AGENT_RL;
```

**Documentation**: [CREATE ROLE](https://docs.snowflake.com/en/sql-reference/sql/create-role) | [GRANT](https://docs.snowflake.com/en/sql-reference/sql/grant-privilege)

---

### Step 4: Create Stages and File Formats

Create stages for data ingestion, file storage, and application configuration. Stages act as landing zones for data -- external stages point to S3 buckets, while internal stages store files within Snowflake.

```sql
-- Switch to application role
USE ROLE SUPPORT_AGENT_RL;
USE DATABASE SUPPORT_DB;
USE SCHEMA RAW;

-- ============================================================
-- INTERNAL STAGES
-- ============================================================

-- Internal stage for semantic model and agent configuration
CREATE STAGE IF NOT EXISTS SUPPORT_HUB_STAGE
    DIRECTORY = (ENABLE = TRUE)
    COMMENT = 'Stage for semantic model YAML used by Cortex Analyst';

-- Internal stage for PDF documents (source for Cortex Search)
CREATE STAGE IF NOT EXISTS CS_DOCS
    DIRECTORY = (ENABLE = TRUE)
    COMMENT = 'Stage for PDF documentation files parsed by AI_PARSE_DOCUMENT';

-- Internal stage for audio files (copied from external for AI_TRANSCRIBE)
CREATE OR REPLACE STAGE CS_CALLS
    ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE')
    DIRECTORY = (ENABLE = TRUE)
    COMMENT = 'Internal stage for audio files used by AI_TRANSCRIBE';

-- ============================================================
-- EXTERNAL STAGES
-- ============================================================

-- External stage for all data files (CSV, audio, documents) via storage integration
CREATE OR REPLACE STAGE DATA_STAGE
    URL = 's3://hmukkisa-use1/support_assistant/'
    STORAGE_INTEGRATION = USE1_STORAGE1_INT
    DIRECTORY = (ENABLE = TRUE)
    COMMENT = 'Primary external stage for all data files';

-- External stage for sample audio data (public S3 bucket)
CREATE OR REPLACE STAGE AUDIO_RAW_STG
    URL = 's3://sfquickstarts/extracting-insights-from-multimodal-customer-data/AUDIO_DATA/'
    DIRECTORY = (ENABLE = TRUE)
    COMMENT = 'External stage for sample audio data';

-- External stage for sample PDF documents (public S3 bucket)
CREATE OR REPLACE STAGE COMPANY_DOCUMENTS_EXTERNAL
    URL = 's3://sfquickstarts/extracting-insights-from-multimodal-customer-data/DOCUMENT_DATA/'
    DIRECTORY = (ENABLE = TRUE)
    COMMENT = 'External stage for sample PDF documents';

-- ============================================================
-- FILE FORMATS
-- ============================================================

-- CSV file format for loading tabular data
CREATE OR REPLACE FILE FORMAT CSV_FORMAT
    TYPE = 'CSV'
    PARSE_HEADER = TRUE
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    TRIM_SPACE = TRUE
    EMPTY_FIELD_AS_NULL = TRUE;
```

**Why multiple stages?**
- **`DATA_STAGE`**: Central external stage with storage integration for secure, credential-free S3 access to your own data
- **`AUDIO_RAW_STG`** / **`COMPANY_DOCUMENTS_EXTERNAL`**: Point to public S3 buckets for sample data
- **`CS_CALLS`** / **`CS_DOCS`**: Internal stages where files are copied for processing by Cortex AI functions (`AI_TRANSCRIBE`, `AI_PARSE_DOCUMENT`). Cortex AI functions require files to be in internal stages or accessible via `TO_FILE()`
- **`SUPPORT_HUB_STAGE`**: Holds the semantic model YAML file used by Cortex Analyst for text-to-SQL

**Documentation**: [CREATE STAGE](https://docs.snowflake.com/en/sql-reference/sql/create-stage) | [CREATE FILE FORMAT](https://docs.snowflake.com/en/sql-reference/sql/create-file-format)

---

### Step 5: Create Tables

Create all required data tables. The tables fall into three categories:

1. **Source Data Tables** -- loaded directly from CSV files (SUPPORT_TICKETS, CHAT_LOGS)
2. **AI Pipeline Intermediate Tables** -- populated by Cortex AI functions during audio processing (AUDIO_FILES, RAW_TRANSCRIBE_RECORDS, TRANSCRIPTS, TRANSLATED_RECORDS, SUMMARIZED_RECORDS)
3. **Document Processing Tables** -- populated by AI_PARSE_DOCUMENT (PARSED_PDFS_RAW)

```sql
-- ============================================================
-- SOURCE DATA TABLES (loaded from CSV in Step 6)
-- ============================================================

-- Support Tickets table
-- Contains customer support tickets with priority, status, resolution metrics.
-- Used by: Tickets dashboard page, Cortex Analyst, TICKET_SEARCH service
CREATE OR REPLACE TABLE SUPPORT_TICKETS (
    TICKET_ID VARCHAR(16777216),
    TICKET_NUMBER VARCHAR(16777216),
    CREATED_DATE TIMESTAMP_NTZ(9),
    UPDATED_DATE TIMESTAMP_NTZ(9),
    CLOSED_DATE TIMESTAMP_NTZ(9),
    CUSTOMER_NAME VARCHAR(16777216),
    CUSTOMER_EMAIL VARCHAR(16777216),
    CUSTOMER_COMPANY VARCHAR(16777216),
    CUSTOMER_PHONE VARCHAR(16777216),
    SUBJECT VARCHAR(16777216),
    DESCRIPTION VARCHAR(16777216),
    PRIORITY VARCHAR(16777216),
    STATUS VARCHAR(16777216),
    SELF_REPORTED_CATEGORY VARCHAR(16777216),
    SUBCATEGORY VARCHAR(16777216),
    ASSIGNED_AGENT VARCHAR(16777216),
    ASSIGNED_TEAM VARCHAR(16777216),
    PRODUCT_AFFECTED VARCHAR(16777216),
    INVOICE_NUMBER VARCHAR(16777216),
    RESOLUTION_TIME_HOURS NUMBER(3,0),
    FIRST_RESPONSE_TIME_HOURS NUMBER(1,0),
    CUSTOMER_SATISFACTION_SCORE NUMBER(1,0),
    TAGS VARCHAR(16777216),
    COMMENTS VARCHAR(16777216),
    ATTACHMENTS VARCHAR(16777216),
    RECORD_CREATED_AT TIMESTAMP_NTZ(9)
);

ALTER TABLE SUPPORT_TICKETS SET CHANGE_TRACKING = TRUE;

-- Chat Logs table
-- Contains customer chat conversations with sentiment and resolution status.
-- Used by: Chats dashboard page, Cortex Analyst, CHAT_SEARCH service
CREATE OR REPLACE TABLE CHAT_LOGS (
    CHAT_ID VARCHAR(16777216),
    TICKET_ID VARCHAR(16777216),
    CHAT_TIMESTAMP TIMESTAMP_NTZ(9),
    CUSTOMER_NAME VARCHAR(16777216),
    CUSTOMER_EMAIL VARCHAR(16777216),
    AGENT_NAME VARCHAR(16777216),
    CHAT_DURATION_MINUTES NUMBER(2,0),
    SELF_REPORTED_CATEGORY VARCHAR(16777216),
    SELF_REPORTED_SENTIMENT VARCHAR(16777216),
    RESOLUTION_STATUS VARCHAR(16777216),
    PRODUCT_MENTIONED VARCHAR(16777216),
    MESSAGES VARCHAR(16777216),
    TAGS VARCHAR(16777216),
    CREATED_AT TIMESTAMP_NTZ(9)
);

ALTER TABLE CHAT_LOGS SET CHANGE_TRACKING = TRUE;

-- ============================================================
-- AI PIPELINE TABLES (populated in Steps 8-9)
-- These tables form a processing pipeline where each step
-- enriches the data using a different Cortex AI function.
-- ============================================================

-- Audio Files list
-- Contains the list of audio file names from the CS_CALLS stage directory.
-- This is the starting point for the audio processing pipeline.
CREATE OR REPLACE TABLE AUDIO_FILES (
    FILE_NAME VARCHAR(16777216)
);

-- Raw Transcription Records
-- Contains raw output from AI_TRANSCRIBE. Each row holds the complete
-- transcription result (as a VARIANT object) for one audio file, including
-- speaker segments, timestamps, and audio duration.
CREATE OR REPLACE TABLE RAW_TRANSCRIBE_RECORDS (
    FILE_NAME VARCHAR(16777216),
    TRANS_RESULT OBJECT
);

-- Transcripts
-- Contains flattened transcription segments joined into full transcript text.
-- Created by extracting individual speaker segments from RAW_TRANSCRIBE_RECORDS
-- using FLATTEN and concatenating them with ARRAY_AGG into a single readable text.
CREATE OR REPLACE TABLE TRANSCRIPTS (
    FILE_NAME VARCHAR(16777216),
    TRANS_RESULT OBJECT,
    FULL_TRANSCRIPT VARCHAR(16777216)
);

-- Translated Records
-- Contains transcripts translated to English using AI_TRANSLATE.
-- Handles multilingual audio by auto-detecting the source language
-- and translating to English for consistent downstream processing.
CREATE OR REPLACE TABLE TRANSLATED_RECORDS (
    FILE_NAME VARCHAR(16777216),
    TRANS_RESULT OBJECT,
    FULL_TRANSCRIPT VARCHAR(16777216),
    TRANSLATED_TRANSCRIPT VARCHAR(16777216)
);

-- Summarized Records (final enriched table)
-- The fully processed output of the audio AI pipeline. Contains the original
-- transcription metadata plus AI-generated enrichments:
--   - TRANSLATED_TEXT: English translation (from AI_TRANSLATE)
--   - SENTIMENT_LABEL: positive/negative/neutral/mixed (from AI_SENTIMENT)
--   - CALL_CATEGORY: issue classification (from AI_CLASSIFY)
--   - CALL_SUMMARY: 50-word summary (from AI_COMPLETE)
-- Used by: Cortex Analyst, CX_SEARCH service
CREATE OR REPLACE TABLE SUMMARIZED_RECORDS (
    STAGE_LOCATION VARCHAR(16777216),
    FILE_NAME VARCHAR(16777216),
    TIMESTAMP_GRANULARITY VARCHAR(7),
    AUDIO_DURATION FLOAT,
    SEGMENTS VARIANT,
    RAW_RESPONSE OBJECT,
    TRANSLATED_TEXT VARCHAR(16777216),
    SENTIMENT_LABEL VARCHAR(16777216),
    CALL_CATEGORY VARCHAR(16777216),
    CALL_SUMMARY VARIANT,
    TRANSCRIPTION_COMPLETED_AT TIMESTAMP_LTZ(9)
);

ALTER TABLE SUMMARIZED_RECORDS SET CHANGE_TRACKING = TRUE;

-- ============================================================
-- DOCUMENT PROCESSING TABLES (populated in Step 9)
-- ============================================================

-- Parsed PDFs Raw
-- Contains the output of AI_PARSE_DOCUMENT for each PDF file.
-- PARSED_OUTPUT is a structured OBJECT with a "pages" array, where each
-- element contains the page index and extracted text content.
-- Used by: PARSED_PDFS_FLATTENED view -> PDF_SEARCH service
CREATE OR REPLACE TABLE PARSED_PDFS_RAW (
    FILE_NAME VARCHAR(16777216),
    FILE_PATH VARCHAR(16777216),
    FILE_SIZE_BYTES NUMBER(38,0),
    LAST_MODIFIED TIMESTAMP_TZ(3),
    PARSED_OUTPUT OBJECT
);

ALTER TABLE PARSED_PDFS_RAW SET CHANGE_TRACKING = TRUE;
```

> **Why enable Change Tracking?** Cortex Search Services use change tracking to incrementally update their search indexes. When rows are inserted, updated, or deleted in the source table, the search service detects the changes and refreshes only the affected records, rather than rebuilding the entire index.

**Documentation**: [CREATE TABLE](https://docs.snowflake.com/en/sql-reference/sql/create-table) | [Change Tracking](https://docs.snowflake.com/en/user-guide/streams-change-tracking)

---

### Step 6: Load Sample Data

Load source data from external stages into tables. This step handles three types of data:
- **Tabular data** (CSV) -- loaded directly into tables using COPY INTO
- **Audio files** -- copied to an internal stage for AI processing in Step 8
- **PDF documents** -- copied to an internal stage for AI processing in Step 9

```sql
-- ============================================================
-- 6a: Load CSV data into tables
-- ============================================================

-- Load Support Tickets from CSV
COPY INTO SUPPORT_TICKETS
FROM @DATA_STAGE/data/support_tickets/
FILE_FORMAT = (FORMAT_NAME = 'CSV_FORMAT')
MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE;

-- Load Chat Logs from CSV
COPY INTO CHAT_LOGS
FROM @DATA_STAGE/data/chat_logs/
FILE_FORMAT = (FORMAT_NAME = 'CSV_FORMAT')
MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE;

-- ============================================================
-- 6b: Copy audio files to internal stage for AI_TRANSCRIBE
-- Audio files must be in an internal stage to be referenced
-- by TO_FILE() which is required by AI_TRANSCRIBE.
-- ============================================================

COPY FILES
    INTO @CS_CALLS
    FROM @DATA_STAGE/data/calls_data/;

ALTER STAGE CS_CALLS REFRESH;

-- Build the audio file list from the stage directory
-- This table drives the AI processing pipeline in Step 8
CREATE OR REPLACE TABLE AUDIO_FILES AS
SELECT RELATIVE_PATH AS FILE_NAME
FROM DIRECTORY(@CS_CALLS);

-- ============================================================
-- 6c: Copy PDF documents to internal stage for AI_PARSE_DOCUMENT
-- ============================================================

COPY FILES
    INTO @CS_DOCS
    FROM @DATA_STAGE/data/parse_documents/;

ALTER STAGE CS_DOCS REFRESH;

-- ============================================================
-- Verify data loaded
-- ============================================================

SELECT 'SUPPORT_TICKETS' AS table_name, COUNT(*) AS row_count FROM SUPPORT_TICKETS
UNION ALL
SELECT 'CHAT_LOGS', COUNT(*) FROM CHAT_LOGS
UNION ALL
SELECT 'AUDIO_FILES', COUNT(*) FROM AUDIO_FILES;

-- Verify files in stages
LS @CS_CALLS;
LS @CS_DOCS;
```

> **Note**: `MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE` maps CSV headers to table columns by name regardless of case, so column order in the CSV does not need to match the table definition. The `COPY FILES` command copies files between stages without downloading them locally. `ALTER STAGE ... REFRESH` updates the directory table metadata so `DIRECTORY()` reflects the newly copied files.

**Documentation**: [COPY INTO](https://docs.snowflake.com/en/sql-reference/sql/copy-into-table) | [COPY FILES](https://docs.snowflake.com/en/sql-reference/sql/copy-files) | [DIRECTORY](https://docs.snowflake.com/en/sql-reference/functions/directory-table)

---

### Step 7: Create Snowpipes for Auto-Ingestion

Step 6 loaded sample data using manual `COPY INTO` commands. To enable **continuous, automatic ingestion** as new files land in S3, create Snowpipes. Snowpipe uses serverless compute to detect new files via S3 event notifications and load them into tables automatically -- no warehouse required for the ingestion itself.

**How it works:**
```
S3 Bucket → SQS Event Notification → Snowpipe → Target Table
```

1. A new file lands in the S3 path
2. S3 sends an event notification to an SQS queue (managed by Snowflake)
3. Snowpipe detects the event and loads the file into the target table
4. Cortex Search services pick up the new rows via change tracking

#### 7a: Create Snowpipe for Support Tickets

```sql
-- Snowpipe for auto-ingesting new support ticket CSV files
CREATE OR REPLACE PIPE SUPPORT_DB.RAW.SUPPORT_TICKETS_PIPE
    AUTO_INGEST = TRUE
    COMMENT = 'Auto-ingest new support ticket CSV files from S3'
AS
COPY INTO SUPPORT_DB.RAW.SUPPORT_TICKETS
FROM @DATA_STAGE/data/support_tickets/
FILE_FORMAT = (FORMAT_NAME = 'CSV_FORMAT')
MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE;
```

#### 7b: Create Snowpipe for Chat Logs

```sql
-- Snowpipe for auto-ingesting new chat log CSV files
CREATE OR REPLACE PIPE SUPPORT_DB.RAW.CHAT_LOGS_PIPE
    AUTO_INGEST = TRUE
    COMMENT = 'Auto-ingest new chat log CSV files from S3'
AS
COPY INTO SUPPORT_DB.RAW.CHAT_LOGS
FROM @DATA_STAGE/data/chat_logs/
FILE_FORMAT = (FORMAT_NAME = 'CSV_FORMAT')
MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE;
```

#### 7c: Configure S3 Event Notifications

After creating the pipes, retrieve the SQS queue ARN for each pipe and configure S3 event notifications in AWS.

```sql
-- Get the notification channel (SQS queue ARN) for each pipe
SHOW PIPES IN SCHEMA SUPPORT_DB.RAW;

-- Or get details for a specific pipe
DESC PIPE SUPPORT_DB.RAW.SUPPORT_TICKETS_PIPE;
DESC PIPE SUPPORT_DB.RAW.CHAT_LOGS_PIPE;
```

Copy the `notification_channel` value from the output. Then configure S3 event notifications in the AWS Console:

1. Go to **S3 → your bucket → Properties → Event notifications**
2. Click **Create event notification**
3. Set **Event types** to `s3:ObjectCreated:*`
4. Set **Prefix** to `support_assistant/data/support_tickets/` (for tickets) or `support_assistant/data/chat_logs/` (for chats)
5. Set **Destination** to **SQS queue** and paste the `notification_channel` ARN
6. Repeat for each pipe with the corresponding prefix

> **Note**: The `notification_channel` is a Snowflake-managed SQS queue. You do not need to create or manage the SQS queue yourself -- Snowflake provisions it automatically when `AUTO_INGEST = TRUE` is set. You only need to configure the S3 bucket to send events to this queue.

#### 7d: Grant Pipe Privileges to Application Role

```sql
-- Grant pipe privileges to the application role
GRANT MONITOR, OPERATE ON PIPE SUPPORT_DB.RAW.SUPPORT_TICKETS_PIPE TO ROLE SUPPORT_AGENT_RL;
GRANT MONITOR, OPERATE ON PIPE SUPPORT_DB.RAW.CHAT_LOGS_PIPE TO ROLE SUPPORT_AGENT_RL;
```

#### 7e: Verify and Monitor Snowpipes

```sql
-- Check pipe status
SELECT SYSTEM$PIPE_STATUS('SUPPORT_DB.RAW.SUPPORT_TICKETS_PIPE');
SELECT SYSTEM$PIPE_STATUS('SUPPORT_DB.RAW.CHAT_LOGS_PIPE');

-- View recent ingestion history (last 24 hours)
SELECT *
FROM TABLE(INFORMATION_SCHEMA.COPY_HISTORY(
    TABLE_NAME => 'SUPPORT_TICKETS',
    START_TIME => DATEADD(HOUR, -24, CURRENT_TIMESTAMP())
))
ORDER BY LAST_LOAD_TIME DESC;

SELECT *
FROM TABLE(INFORMATION_SCHEMA.COPY_HISTORY(
    TABLE_NAME => 'CHAT_LOGS',
    START_TIME => DATEADD(HOUR, -24, CURRENT_TIMESTAMP())
))
ORDER BY LAST_LOAD_TIME DESC;

-- If needed, manually refresh a pipe to pick up files already in the stage
ALTER PIPE SUPPORT_DB.RAW.SUPPORT_TICKETS_PIPE REFRESH;
ALTER PIPE SUPPORT_DB.RAW.CHAT_LOGS_PIPE REFRESH;
```

> **Cost Note**: Snowpipe uses serverless compute billed per-second based on file size and volume. For low-to-moderate ingestion rates typical of support data, costs are minimal. Monitor usage via `PIPE_USAGE_HISTORY` in `SNOWFLAKE.ACCOUNT_USAGE`.

> **End-to-End Flow**: Once Snowpipe loads new rows into `SUPPORT_TICKETS` or `CHAT_LOGS`, the Cortex Search services (`TICKET_SEARCH`, `CHAT_SEARCH`) automatically detect the changes via change tracking (enabled in Step 5) and update their search indexes within the configured `TARGET_LAG` (1 hour). No manual refresh is needed for the search services.

**Documentation**: [Snowpipe Overview](https://docs.snowflake.com/en/user-guide/data-load-snowpipe-intro) | [CREATE PIPE](https://docs.snowflake.com/en/sql-reference/sql/create-pipe) | [Automating Snowpipe for Amazon S3](https://docs.snowflake.com/en/user-guide/data-load-snowpipe-auto-s3) | [SYSTEM$PIPE_STATUS](https://docs.snowflake.com/en/sql-reference/functions/system_pipe_status)

---

### Step 8: Process Audio with Cortex AI

This is the core AI enrichment pipeline. It processes raw audio files through a series of Snowflake Cortex AI functions to produce fully enriched call records. Each step builds on the previous one, progressively adding intelligence to the raw audio data.

**Pipeline Flow:**
```
Audio Files → AI_TRANSCRIBE → FLATTEN → AI_TRANSLATE → AI_SENTIMENT + AI_CLASSIFY + AI_COMPLETE → SUMMARIZED_RECORDS
```

#### 8a: Transcribe Audio with AI_TRANSCRIBE

**[AI_TRANSCRIBE](https://docs.snowflake.com/en/sql-reference/functions/ai_transcribe)** converts audio files to text using Snowflake's built-in speech-to-text model. It supports multiple languages and returns structured output with speaker segments, timestamps, and audio duration. The `TO_FILE()` function creates a file reference from the stage path.

```sql
-- Transcribe all audio files using AI_TRANSCRIBE
-- Each audio file is converted to text with speaker diarization
INSERT INTO RAW_TRANSCRIBE_RECORDS (FILE_NAME, TRANS_RESULT)
SELECT
    FILE_NAME,
    AI_TRANSCRIBE(
        TO_FILE('@SUPPORT_DB.RAW.CS_CALLS/' || FILE_NAME),
        OBJECT_CONSTRUCT('timestamp_granularity', 'speaker')
    ) AS TRANS_RESULT
FROM AUDIO_FILES;

-- Verify: check a sample transcription
SELECT FILE_NAME, TRANS_RESULT:audio_duration::FLOAT AS duration_sec
FROM RAW_TRANSCRIBE_RECORDS LIMIT 5;
```

#### 8b: Flatten Transcription Segments

The transcription output contains an array of speaker segments (e.g., `[{text: "Hello...", speaker: "SPEAKER_00"}, ...]`). This step uses **FLATTEN** to explode the array and **ARRAY_AGG** to concatenate all segment text into a single readable transcript per file.

```sql
-- Flatten segments and concatenate into full transcript text
INSERT INTO TRANSCRIPTS (FILE_NAME, TRANS_RESULT, FULL_TRANSCRIPT)
SELECT
    FILE_NAME,
    TRANS_RESULT,
    ARRAY_TO_STRING(
        ARRAY_AGG(seg.value:text::VARCHAR) WITHIN GROUP (ORDER BY seg.index),
        ' '
    ) AS FULL_TRANSCRIPT
FROM RAW_TRANSCRIBE_RECORDS,
     TABLE(FLATTEN(input => TRANS_RESULT:segments)) seg
GROUP BY FILE_NAME, TRANS_RESULT;
```

#### 8c: Translate to English with AI_TRANSLATE

**[AI_TRANSLATE](https://docs.snowflake.com/en/sql-reference/functions/ai_translate)** translates text between languages. By passing an empty string `''` as the source language, it auto-detects the input language. All transcripts are translated to English (`'en'`) for consistent downstream analysis regardless of the original language.

```sql
-- Translate all transcripts to English (auto-detect source language)
INSERT INTO TRANSLATED_RECORDS (FILE_NAME, TRANS_RESULT, FULL_TRANSCRIPT, TRANSLATED_TRANSCRIPT)
SELECT
    FILE_NAME,
    TRANS_RESULT,
    FULL_TRANSCRIPT,
    AI_TRANSLATE(FULL_TRANSCRIPT, '', 'en') AS TRANSLATED_TRANSCRIPT
FROM TRANSCRIPTS;
```

#### 8d: Enrich and Summarize with AI_SENTIMENT, AI_CLASSIFY, AI_COMPLETE

The final step applies three AI functions to each translated transcript and inserts the fully enriched records into `SUMMARIZED_RECORDS`:

- **[AI_SENTIMENT](https://docs.snowflake.com/en/sql-reference/functions/ai_sentiment)**: Analyzes the emotional tone of the transcript and returns a sentiment label (positive, negative, neutral, or mixed). This helps identify unhappy customers and track service quality trends.

- **[AI_CLASSIFY](https://docs.snowflake.com/en/sql-reference/functions/ai_classify)**: Categorizes each call into predefined issue types using label descriptions. Categories include: Fraud & Security Issues, Technical & System Errors, Payment & Transaction Problems, Account Changes & Modifications, and General Inquiries. This enables automatic routing and trend analysis.

- **[AI_COMPLETE](https://docs.snowflake.com/en/sql-reference/functions/ai_complete)**: Uses an LLM (claude-3-5-sonnet) to generate a concise 50-word summary of each call. This provides quick-glance understanding without reading the full transcript.

```sql
-- Final enrichment: sentiment + classification + summary -> SUMMARIZED_RECORDS
INSERT INTO SUMMARIZED_RECORDS (
    STAGE_LOCATION, FILE_NAME, TIMESTAMP_GRANULARITY, AUDIO_DURATION,
    SEGMENTS, RAW_RESPONSE, TRANSLATED_TEXT, SENTIMENT_LABEL,
    CALL_CATEGORY, CALL_SUMMARY, TRANSCRIPTION_COMPLETED_AT
)
SELECT
    '@SUPPORT_DB.RAW.CS_CALLS/' || FILE_NAME AS STAGE_LOCATION,
    FILE_NAME,
    'speaker' AS TIMESTAMP_GRANULARITY,
    TRANS_RESULT:audio_duration::FLOAT AS AUDIO_DURATION,
    TRANS_RESULT:segments AS SEGMENTS,
    TRANS_RESULT AS RAW_RESPONSE,
    TRANSLATED_TRANSCRIPT AS TRANSLATED_TEXT,
    -- Sentiment analysis: returns positive/negative/neutral/mixed
    AI_SENTIMENT(TRANSLATED_TRANSCRIPT):categories[0]:sentiment::VARCHAR AS SENTIMENT_LABEL,
    -- Classification: categorize into predefined issue types
    AI_CLASSIFY(
        TRANSLATED_TRANSCRIPT,
        [
            OBJECT_CONSTRUCT('label', 'Fraud & Security Issues',
                'description', 'Unauthorized transactions, identity theft, account freezes, fraudulent charges'),
            OBJECT_CONSTRUCT('label', 'Technical & System Errors',
                'description', 'Auto-pay failures, system glitches, login problems, display issues, platform malfunctions'),
            OBJECT_CONSTRUCT('label', 'Payment & Transaction Problems',
                'description', 'Duplicate charges, failed payments, processing errors, fee disputes, rate increases'),
            OBJECT_CONSTRUCT('label', 'Account Changes & Modifications',
                'description', 'Investment reallocation, policy modifications, coverage changes, fund transfers, limit adjustments'),
            OBJECT_CONSTRUCT('label', 'General Inquiries & Information Requests',
                'description', 'Status checks, documentation requests, simple questions, coverage verification, timeline questions')
        ],
        OBJECT_CONSTRUCT('task_description', 'Classify customer service calls into issue categories based on the main problem discussed')
    ):labels[0]::VARCHAR AS CALL_CATEGORY,
    -- LLM summarization: 50-word summary of each call
    AI_COMPLETE(
        'claude-3-5-sonnet',
        CONCAT('Summarize this call in 50 words: ', TRANSLATED_TRANSCRIPT)
    ) AS CALL_SUMMARY,
    CURRENT_TIMESTAMP() AS TRANSCRIPTION_COMPLETED_AT
FROM TRANSLATED_RECORDS;

-- Verify results
SELECT FILE_NAME, SENTIMENT_LABEL, CALL_CATEGORY,
       CALL_SUMMARY::VARCHAR AS SUMMARY
FROM SUMMARIZED_RECORDS LIMIT 5;
```

> **Performance Note**: This step processes all audio files through multiple AI models. For 101 audio files, expect this to take several minutes. Each AI function call is a separate model invocation. You can process files in batches if needed by adding `WHERE FILE_NAME IN (...)` filters.

**Documentation**: [AI_TRANSCRIBE](https://docs.snowflake.com/en/sql-reference/functions/ai_transcribe) | [AI_TRANSLATE](https://docs.snowflake.com/en/sql-reference/functions/ai_translate) | [AI_SENTIMENT](https://docs.snowflake.com/en/sql-reference/functions/ai_sentiment) | [AI_CLASSIFY](https://docs.snowflake.com/en/sql-reference/functions/ai_classify) | [AI_COMPLETE](https://docs.snowflake.com/en/sql-reference/functions/ai_complete)

---

### Step 9: Parse Documents with Cortex AI

**[AI_PARSE_DOCUMENT](https://docs.snowflake.com/en/sql-reference/functions/ai_parse_document)** extracts structured text from PDF documents. It uses OCR and document intelligence to read each page, returning a structured OBJECT with a `pages` array containing the extracted text per page. This makes unstructured PDF content searchable via Cortex Search.

```sql
-- Parse all PDF documents in the CS_DOCS stage
INSERT INTO PARSED_PDFS_RAW (FILE_NAME, FILE_PATH, FILE_SIZE_BYTES, LAST_MODIFIED, PARSED_OUTPUT)
SELECT
    RELATIVE_PATH AS FILE_NAME,
    BUILD_SCOPED_FILE_URL(@CS_DOCS, RELATIVE_PATH) AS FILE_PATH,
    SIZE AS FILE_SIZE_BYTES,
    LAST_MODIFIED,
    AI_PARSE_DOCUMENT(
        TO_FILE('@SUPPORT_DB.RAW.CS_DOCS/' || RELATIVE_PATH),
        OBJECT_CONSTRUCT('mode', 'LAYOUT')
    ) AS PARSED_OUTPUT
FROM DIRECTORY(@CS_DOCS)
WHERE RELATIVE_PATH LIKE '%.pdf';

-- Verify: check parsed page count per document
SELECT FILE_NAME, ARRAY_SIZE(PARSED_OUTPUT:pages) AS page_count
FROM PARSED_PDFS_RAW
ORDER BY page_count DESC LIMIT 10;
```

> **Layout Mode**: The `'mode': 'LAYOUT'` option preserves the spatial layout of the document, maintaining tables, columns, and formatting structure. This produces higher quality text extraction compared to plain text mode, especially for documents with complex layouts.

**Documentation**: [AI_PARSE_DOCUMENT](https://docs.snowflake.com/en/sql-reference/functions/ai_parse_document) | [TO_FILE](https://docs.snowflake.com/en/sql-reference/functions/to_file)

---

### Step 10: Create View

Create the flattened view for PDF search. This view explodes the `pages` array from `PARSED_PDFS_RAW` into one row per page, making each page individually searchable by Cortex Search.

```sql
-- Create view to flatten parsed PDF pages
CREATE OR REPLACE VIEW PARSED_PDFS_FLATTENED AS
SELECT 
    FILE_NAME,
    FILE_PATH,
    p.value:index::INTEGER AS PAGE_INDEX,
    p.value:content::VARCHAR AS PAGE_CONTENT,
    FILE_NAME || '_page_' || p.value:index::VARCHAR AS CHUNK_ID
FROM SUPPORT_DB.RAW.PARSED_PDFS_RAW,
LATERAL FLATTEN(input => PARSED_OUTPUT:pages) p
WHERE PARSED_OUTPUT:pages IS NOT NULL;
```

**Documentation**: [CREATE VIEW](https://docs.snowflake.com/en/sql-reference/sql/create-view) | [FLATTEN](https://docs.snowflake.com/en/sql-reference/functions/flatten)

---

### Step 11: Create Cortex Search Services

Create **[Cortex Search Services](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-search/cortex-search-overview)** for semantic search across each data source. Cortex Search uses embedding models (e.g., `snowflake-arctic-embed-m-v1.5`) to create vector indexes over text columns, enabling natural language search queries. The `TARGET_LAG` setting controls how frequently the index refreshes from the source table -- this relies on **change tracking** enabled in Step 5.

Each search service is configured with:
- **ON column**: The primary text column to embed and search
- **ATTRIBUTES**: Additional columns returned with search results for filtering
- **TARGET_LAG**: Maximum staleness before the index refreshes

```sql
-- Cortex Search for Support Tickets
CREATE OR REPLACE CORTEX SEARCH SERVICE TICKET_SEARCH
    ON DESCRIPTION
    ATTRIBUTES PRIORITY, STATUS, SELF_REPORTED_CATEGORY, PRODUCT_AFFECTED, ASSIGNED_AGENT
    WAREHOUSE = SUPPORT_AGENT_WH
    TARGET_LAG = '1 hour'
AS (
    SELECT
        TICKET_ID,
        TICKET_NUMBER,
        SUBJECT,
        DESCRIPTION,
        PRIORITY,
        STATUS,
        SELF_REPORTED_CATEGORY,
        PRODUCT_AFFECTED,
        ASSIGNED_AGENT,
        CUSTOMER_NAME,
        CREATED_DATE
    FROM SUPPORT_DB.RAW.SUPPORT_TICKETS
    WHERE DESCRIPTION IS NOT NULL
);

-- Cortex Search for Chat Logs
CREATE OR REPLACE CORTEX SEARCH SERVICE CHAT_SEARCH
    ON MESSAGES
    ATTRIBUTES SELF_REPORTED_CATEGORY, SELF_REPORTED_SENTIMENT, RESOLUTION_STATUS, PRODUCT_MENTIONED
    WAREHOUSE = SUPPORT_AGENT_WH
    TARGET_LAG = '1 hour'
AS (
    SELECT
        CHAT_ID,
        CUSTOMER_NAME,
        AGENT_NAME,
        SELF_REPORTED_CATEGORY,
        SELF_REPORTED_SENTIMENT,
        RESOLUTION_STATUS,
        PRODUCT_MENTIONED,
        MESSAGES,
        CHAT_TIMESTAMP
    FROM SUPPORT_DB.RAW.CHAT_LOGS
    WHERE MESSAGES IS NOT NULL
);

-- Cortex Search for Call Transcripts
CREATE OR REPLACE CORTEX SEARCH SERVICE CX_SEARCH
    ON TRANSLATED_TEXT
    ATTRIBUTES CALL_CATEGORY, SENTIMENT_LABEL
    WAREHOUSE = SUPPORT_AGENT_WH
    TARGET_LAG = '1 hour'
AS (
    SELECT
        FILE_NAME,
        TRANSLATED_TEXT,
        CALL_CATEGORY,
        SENTIMENT_LABEL,
        CALL_SUMMARY::VARCHAR AS CALL_SUMMARY
    FROM SUPPORT_DB.RAW.SUMMARIZED_RECORDS
    WHERE TRANSLATED_TEXT IS NOT NULL
);

-- Cortex Search for PDF Documents
CREATE OR REPLACE CORTEX SEARCH SERVICE PDF_SEARCH
    ON PAGE_CONTENT
    ATTRIBUTES FILE_NAME, PAGE_INDEX
    WAREHOUSE = SUPPORT_AGENT_WH
    TARGET_LAG = '1 hour'
AS (
    SELECT
        CHUNK_ID,
        FILE_NAME,
        FILE_PATH,
        PAGE_INDEX,
        PAGE_CONTENT
    FROM SUPPORT_DB.RAW.PARSED_PDFS_FLATTENED
    WHERE PAGE_CONTENT IS NOT NULL
);

-- Verify search services
SHOW CORTEX SEARCH SERVICES IN SCHEMA SUPPORT_DB.RAW;
```

**Documentation**: [Cortex Search Overview](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-search/cortex-search-overview) | [CREATE CORTEX SEARCH SERVICE](https://docs.snowflake.com/en/sql-reference/sql/create-cortex-search)

---

### Step 12: Upload Semantic Model

Create and upload the semantic model YAML file for Cortex Analyst.

```sql
-- First, create the semantic model file locally, then upload:
-- PUT file:///path/to/support_semantic_model.yaml @SUPPORT_HUB_STAGE/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

-- Verify upload
LIST @SUPPORT_HUB_STAGE;
```

**Semantic Model File** (`support_semantic_model.yaml`):

See the complete semantic model in the repository at `support_app/support_semantic_model.yaml`.

Key sections include:
- **Tables**: SUPPORT_TICKETS, CHAT_LOGS, SUMMARIZED_RECORDS
- **Dimensions**: Categorical fields for filtering
- **Measures**: Aggregations like ticket_count, avg_resolution_time
- **Time Dimensions**: Date fields for time-based analysis

**Documentation**: [Cortex Analyst Semantic Model](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst/semantic-model-specification)

---

### Step 13: Create Cortex Agent

Create the AI agent that orchestrates Cortex Analyst and Cortex Search.

```sql
CREATE OR REPLACE AGENT SUPPORT_DB.RAW.SUPPORT_HUB_AGENT
    COMMENT = 'AI-powered support assistant using Cortex Analyst and Cortex Search'
    PROFILE = '{"display_name":"Support_Assistant_Agent","color":"blue"}'
    FROM SPECIFICATION
$$
models:
  orchestration: claude-3-5-sonnet

orchestration:
  budget:
    seconds: 300
    tokens: 50000

instructions:
  response: |
    Provide clear, concise responses based on tool results.
    Format numbers nicely.
    Use bullet points for lists.
    Always cite which data source the information came from.
  orchestration: |
    MANDATORY: Use tools for EVERY user question. Never respond without using a tool first.

    Step 1: Identify the question type
    Step 2: Select the appropriate tool(s)
    Step 3: Execute the tool(s)
    Step 4: Synthesize results into a clear response

    Tool mapping:
    - Numbers/statistics/analytics -> Analyst
    - Support tickets details -> TicketSearch  
    - Chat summaries -> ChatSearch
    - Call summaries -> CallSearch
    - Documentation/how-to -> DocSearch

    Always try to use the tools to answer questions.
    If unclear ask follow up questions for better response.
  sample_questions:
    - question: "What questions can I ask"
    - question: "What are the common issues reported"

tools:
  - tool_spec:
      type: cortex_analyst_text_to_sql
      name: Analyst
      description: |
        Use this tool for ALL analytical questions including counts, averages, totals, trends, rankings, and comparisons.
        This tool converts natural language to SQL and queries support data tables.
        Tables available: SUPPORT_TICKETS, CHAT_LOGS, SUMMARIZED_RECORDS.
        Use for: "How many...", "What is the average...", "Top X by...", "Distribution of...", "Compare..."
  - tool_spec:
      type: cortex_search
      name: TicketSearch
      description: |
        Use this tool to search and find specific support tickets by content.
        Searches ticket descriptions, subjects, and comments.
        Use for: "Find tickets about...", "Search for issues with...", "Tickets mentioning..."
  - tool_spec:
      type: cortex_search
      name: ChatSearch
      description: |
        Use this tool to search customer chat conversations.
        Searches chat messages and conversation content.
        Use for: "Find chats about...", "Customer conversations mentioning...", "Chat discussions about..."
  - tool_spec:
      type: cortex_search
      name: CallSearch
      description: |
        Use this tool to search customer call transcripts and summaries.
        Searches call transcripts, summaries, and categories.
        Use for: "Find calls about...", "Calls with negative sentiment...", "Phone conversations mentioning..."
  - tool_spec:
      type: cortex_search
      name: DocSearch
      description: |
        Use this tool to search product documentation, manuals, and troubleshooting guides.
        Searches PDF documentation pages.
        Use for: "How to...", "Troubleshooting steps for...", "Documentation about...", "Fix procedure for..."

tool_resources:
  Analyst:
    semantic_model_file: "@SUPPORT_DB.RAW.SUPPORT_HUB_STAGE/support_semantic_model.yaml"
    execution_environment:
      type: warehouse
      warehouse: SUPPORT_AGENT_WH
      query_timeout: 120
  TicketSearch:
    search_service: SUPPORT_DB.RAW.TICKET_SEARCH
    max_results: 5
  ChatSearch:
    search_service: SUPPORT_DB.RAW.CHAT_SEARCH
    max_results: 5
  CallSearch:
    search_service: SUPPORT_DB.RAW.CX_SEARCH
    max_results: 5
  DocSearch:
    search_service: SUPPORT_DB.RAW.PDF_SEARCH
    max_results: 5
$$;

-- Verify agent creation
DESC AGENT SUPPORT_DB.RAW.SUPPORT_HUB_AGENT;
```

**Documentation**: [Cortex Agents Overview](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents) | [CREATE AGENT](https://docs.snowflake.com/en/sql-reference/sql/create-agent)

---

### Step 14: Create Git Integration

Create an API integration to allow Snowflake to connect to your GitHub repository.

```sql
-- Create a git API integration (requires ACCOUNTADMIN)
USE ROLE ACCOUNTADMIN;

CREATE OR REPLACE API INTEGRATION SUPPORT_GIT_INTEGRATION
    API_PROVIDER = GIT_HTTPS_API
    API_ALLOWED_PREFIXES = ('https://github.com/sfc-gh-hmukkisa/')
    ENABLED = TRUE
    COMMENT = 'Git integration for Support Hub application repository';

-- Grant usage to the application role
GRANT USAGE ON INTEGRATION SUPPORT_GIT_INTEGRATION TO ROLE SUPPORT_AGENT_RL;
```

> **Note**: Update `API_ALLOWED_PREFIXES` to match your GitHub organization or user URL prefix. This controls which repositories Snowflake is allowed to access.

**Documentation**: [CREATE API INTEGRATION (Git)](https://docs.snowflake.com/en/sql-reference/sql/create-api-integration)

---

### Step 15: Create Git Repository

Create a git repository object in Snowflake that syncs with your GitHub repository.

```sql
-- Switch to application role
USE ROLE SUPPORT_AGENT_RL;
USE DATABASE SUPPORT_DB;
USE SCHEMA RAW;

-- Create the git repository
CREATE OR REPLACE GIT REPOSITORY SUPPORT_ASSISTANT_GIT_REPO
    API_INTEGRATION = SUPPORT_GIT_INTEGRATION
    ORIGIN = 'https://github.com/sfc-gh-hmukkisa/support_assitance.git'
    COMMENT = 'Git repository for Support Hub Streamlit application';

-- Fetch the latest from the remote repository
ALTER GIT REPOSITORY SUPPORT_ASSISTANT_GIT_REPO FETCH;

-- Verify the repository contents
LS @SUPPORT_ASSISTANT_GIT_REPO/branches/main/support_app/;
```

The git repository creates a stage-like object (`@SUPPORT_ASSISTANT_GIT_REPO`) that mirrors the contents of your GitHub repository. Snowflake syncs the files automatically, and you can reference specific branches, tags, or commits:

- **Branch**: `@SUPPORT_ASSISTANT_GIT_REPO/branches/main/`
- **Tag**: `@SUPPORT_ASSISTANT_GIT_REPO/tags/v1.0/`
- **Commit**: `@SUPPORT_ASSISTANT_GIT_REPO/commits/<hash>/`

To pull the latest changes after a `git push`, run:
```sql
ALTER GIT REPOSITORY SUPPORT_ASSISTANT_GIT_REPO FETCH;
```

**Documentation**: [CREATE GIT REPOSITORY](https://docs.snowflake.com/en/sql-reference/sql/create-git-repository) | [Git Integration Overview](https://docs.snowflake.com/en/developer-guide/git/git-overview)

---

### Step 16: Deploy Streamlit Application from Git

Create the Streamlit application pointing directly to the git repository. This eliminates the need to manually upload files to a stage -- Streamlit reads the application files directly from the git repository.

```sql
-- Create Streamlit application from git repository
CREATE OR REPLACE STREAMLIT SUPPORT_DB.RAW.SUPPORT_ASSISTANT
    FROM '@SUPPORT_DB.RAW.SUPPORT_ASSISTANT_GIT_REPO/branches/main/support_app'
    MAIN_FILE = 'Home.py'
    QUERY_WAREHOUSE = SUPPORT_AGENT_WH
    TITLE = 'Support Assistant';

-- Verify Streamlit created
SHOW STREAMLITS IN SCHEMA SUPPORT_DB.RAW;
```

**How Streamlit reads from Git:**

- The `FROM` clause points to a path inside the git repository stage, specifying the branch (`branches/main`) and the subdirectory (`support_app`) containing the app files.
- Streamlit automatically discovers the multi-page structure: `Home.py` as the entry point, and any files in the `pages/` subdirectory as additional pages.
- When you push changes to the `main` branch on GitHub, run `ALTER GIT REPOSITORY SUPPORT_ASSISTANT_GIT_REPO FETCH;` to sync, and the Streamlit app picks up the latest code on next load.
- The `environment.yml` file in the same directory is automatically used for Python dependencies.

**Advantages over stage-based deployment:**
- No manual `PUT` commands to upload files
- Version-controlled -- every change is tracked in git
- Easy rollback by pointing to a different branch, tag, or commit
- Team collaboration through standard git workflows (branches, pull requests)

**Documentation**: [Streamlit in Snowflake](https://docs.snowflake.com/en/developer-guide/streamlit/about-streamlit) | [CREATE STREAMLIT](https://docs.snowflake.com/en/sql-reference/sql/create-streamlit)

---

## Object Reference

### Tables

#### Source Data Tables

| Table | Purpose | Rows | Created In | Used By |
|-------|---------|------|------------|---------|
| `SUPPORT_TICKETS` | Customer support tickets with priority, status, resolution metrics | ~100 | Step 5/6 | Tickets page, Analyst, TICKET_SEARCH |
| `CHAT_LOGS` | Customer chat conversations with sentiment and resolution | ~100 | Step 5/6 | Chats page, Analyst, CHAT_SEARCH |

#### AI Pipeline Tables (Audio Processing)

| Table | Purpose | Rows | Created In | Used By |
|-------|---------|------|------------|---------|
| `AUDIO_FILES` | List of audio file names from CS_CALLS stage directory | ~101 | Step 6b | Drives pipeline in Step 8 |
| `RAW_TRANSCRIBE_RECORDS` | Raw AI_TRANSCRIBE output (VARIANT) per audio file | ~101 | Step 8a | Input to Step 8b |
| `TRANSCRIPTS` | Flattened transcription segments joined into full text | ~101 | Step 8b | Input to Step 8c |
| `TRANSLATED_RECORDS` | English-translated transcripts via AI_TRANSLATE | ~101 | Step 8c | Input to Step 8d |
| `SUMMARIZED_RECORDS` | Fully enriched call records with sentiment, category, summary | ~101 | Step 8d | Analyst, CX_SEARCH |

#### Document Processing Tables

| Table | Purpose | Rows | Created In | Used By |
|-------|---------|------|------------|---------|
| `PARSED_PDFS_RAW` | AI_PARSE_DOCUMENT output with pages array per PDF | ~70 | Step 9 | PARSED_PDFS_FLATTENED view |

#### Application Tables

| Table | Purpose | Rows | Notes |
|-------|---------|------|-------|
| `CHAT_MESSAGES` | Chat message history from Streamlit assistant | ~100 | Application-generated |
| `CHAT_VALIDATION_RESULTS` | Validation results for chat interactions | ~100 | Application-generated |
| `CS_DOCS_PRESIGNED_PDF_URLS` | Pre-signed URLs for PDF document access | ~71 | Application-generated |
| `TRANSCRIPTIONS` | Reserved for additional transcription workflows | 0 | Unused |

### Views

| View | Purpose | Source | Created In |
|------|---------|--------|------------|
| `PARSED_PDFS_FLATTENED` | Flattens PDF pages into one row per page for search indexing | PARSED_PDFS_RAW | Step 10 |

### Stages

#### Internal Stages

| Stage | Purpose | Created In |
|-------|---------|------------|
| `SUPPORT_HUB_STAGE` | Semantic model YAML for Cortex Analyst | Step 4 |
| `CS_DOCS` | PDF documents (copied from external) for AI_PARSE_DOCUMENT | Step 4 |
| `CS_CALLS` | Audio files (copied from external) for AI_TRANSCRIBE | Step 4 |
| `STREAMLIT_APP_STAGE` | Default Streamlit application stage | Auto-created |
| `RAW_DATA` | General-purpose internal data stage | Manual |
| `SUPPORT_ASSISTANCE_0221V1` | Legacy/versioned application stage | Manual |

#### External Stages

| Stage | URL | Purpose | Created In |
|-------|-----|---------|------------|
| `DATA_STAGE` | `s3://hmukkisa-use1/support_assistant/` | Primary external stage for all data (CSV, audio, docs) via `USE1_STORAGE1_INT` | Step 4 |
| `AUDIO_RAW_STG` | `s3://sfquickstarts/.../AUDIO_DATA/` | Public sample audio data | Step 4 |
| `COMPANY_DOCUMENTS_EXTERNAL` | `s3://sfquickstarts/.../DOCUMENT_DATA/` | Public sample PDF documents | Step 4 |

### File Formats

| Format | Type | Purpose | Created In |
|--------|------|---------|------------|
| `CSV_FORMAT` | CSV | Parse header, field enclosed by `"`, trim space, null handling | Step 4 |

### Snowpipes

| Pipe | Target Table | Source Stage Path | Auto-Ingest | Created In |
|------|-------------|-------------------|-------------|------------|
| `SUPPORT_TICKETS_PIPE` | SUPPORT_TICKETS | `@DATA_STAGE/data/support_tickets/` | Yes | Step 7 |
| `CHAT_LOGS_PIPE` | CHAT_LOGS | `@DATA_STAGE/data/chat_logs/` | Yes | Step 7 |

### Git Integration & Repository

| Object | Type | Purpose | Created In |
|--------|------|---------|------------|
| `SUPPORT_GIT_INTEGRATION` | API Integration | Allows Snowflake to connect to GitHub via HTTPS | Step 14 |
| `SUPPORT_ASSISTANT_GIT_REPO` | Git Repository | Syncs with GitHub repo; serves as stage for Streamlit app files | Step 15 |

### Cortex Search Services

| Service | Search Column | Source | Target Lag | Purpose | Created In |
|---------|--------------|--------|------------|---------|------------|
| `TICKET_SEARCH` | DESCRIPTION | SUPPORT_TICKETS | 1 hour | Semantic search on ticket descriptions | Step 11 |
| `CHAT_SEARCH` | MESSAGES | CHAT_LOGS | 1 hour | Semantic search on chat messages | Step 11 |
| `CX_SEARCH` | TRANSLATED_TEXT | SUMMARIZED_RECORDS | 1 hour | Semantic search on call transcripts | Step 11 |
| `PDF_SEARCH` | PAGE_CONTENT | PARSED_PDFS_FLATTENED | 1 hour | Semantic search on PDF documentation | Step 11 |
| `SUPPORT_TICKETS_SEARCH_V2` | DESCRIPTION | SUPPORT_TICKETS | 1 hour | Alternative ticket search service | Manual |

### Cortex Agents

| Agent | Model | Tools | Purpose | Created In |
|-------|-------|-------|---------|------------|
| `SUPPORT_HUB_AGENT` | claude-3-5-sonnet | Analyst, TicketSearch, ChatSearch, CallSearch, DocSearch | Primary AI assistant for the Support Hub app | Step 13 |
| `TICKETS_SEARCH_AGENT` | — | — | Dedicated ticket search agent | Manual |

### Streamlit Application

| Object | Main File | Warehouse | Source | Created In |
|--------|-----------|-----------|--------|------------|
| `SUPPORT_ASSISTANT` | Home.py | SUPPORT_AGENT_WH | `@SUPPORT_ASSISTANT_GIT_REPO/branches/main/support_app` | Step 16 |

---

## Application Pages

### Home (`Home.py`)
- Overview dashboard with key metrics
- Quick navigation to other pages
- Summary statistics

### Tickets (`1_Tickets.py`)
- Interactive ticket analytics
- Charts: Priority distribution, Status breakdown, Category analysis
- Agent performance metrics
- Ticket detail viewer
- Filters: Priority, Status, Category, Agent

### Chats (`2_Chats.py`)
- Chat conversation analytics
- Sentiment analysis
- Resolution status tracking
- Agent performance for chats

### Assistant (`3_Assistant.py`)
- AI-powered natural language interface
- Powered by Cortex Agent API
- Can answer analytical questions (via Cortex Analyst)
- Can search unstructured content (via Cortex Search)
- Conversation history maintained

---

## Troubleshooting

### Common Issues

#### 1. Cortex Search Service Not Active
```sql
-- Check service status
SHOW CORTEX SEARCH SERVICES IN SCHEMA SUPPORT_DB.RAW;

-- Ensure change tracking is enabled on source tables
ALTER TABLE SUPPORT_TICKETS SET CHANGE_TRACKING = TRUE;
```

#### 2. Agent Query Timeout
- Maximum query_timeout is 300 seconds
- Reduce timeout in agent specification if needed

#### 3. Streamlit Compatibility
- Use `st.rerun()` instead of `st.experimental_rerun()`
- Avoid `hide_index=True` in `st.dataframe()` for older Streamlit versions

#### 4. Missing Cortex Privileges
```sql
-- Grant Cortex user role
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE SUPPORT_AGENT_RL;
```

### Useful Commands

```sql
-- Check object ownership
SHOW GRANTS ON SCHEMA SUPPORT_DB.RAW;

-- Test Cortex Search
SELECT SNOWFLAKE.CORTEX.SEARCH_PREVIEW(
    'SUPPORT_DB.RAW.TICKET_SEARCH',
    '{"query": "login issues", "columns": ["TICKET_NUMBER", "SUBJECT", "DESCRIPTION"], "limit": 5}'
);

-- Test Cortex Agent via SQL (basic)
-- Note: Full agent interaction requires REST API
DESC AGENT SUPPORT_DB.RAW.SUPPORT_HUB_AGENT;
```

---

## Documentation Links

| Topic | URL |
|-------|-----|
| Cortex Analyst | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst |
| Cortex Search | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-search/cortex-search-overview |
| Cortex Agents | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents |
| Semantic Model Spec | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst/semantic-model-specification |
| Streamlit in Snowflake | https://docs.snowflake.com/en/developer-guide/streamlit/about-streamlit |
| CREATE AGENT | https://docs.snowflake.com/en/sql-reference/sql/create-agent |
| CREATE CORTEX SEARCH SERVICE | https://docs.snowflake.com/en/sql-reference/sql/create-cortex-search |
| Snowpipe Overview | https://docs.snowflake.com/en/user-guide/data-load-snowpipe-intro |
| CREATE PIPE | https://docs.snowflake.com/en/sql-reference/sql/create-pipe |

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-02-23 | Initial implementation guide |
| 1.1 | 2026-03-02 | Added Step 7: Snowpipe auto-ingestion for support tickets and chat logs |

---

*Generated for Support Hub Application*
