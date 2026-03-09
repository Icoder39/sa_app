"""
Customer Support Hub - Home Page
Multi-page Streamlit app for support ticket and chat analytics
"""

import streamlit as st
from snowflake.snowpark.context import get_active_session

# Page config
st.set_page_config(
    page_title="Support Hub",
    page_icon=":house:",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Get session
@st.cache_resource
def get_session():
    return get_active_session()

session = get_session()

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.title(":house: Customer Support Hub")
st.markdown("### Unified analytics for support tickets and chat conversations")

st.divider()

# Key Metrics Row
st.subheader(":bar_chart: Overview Metrics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    try:
        result = session.sql("SELECT COUNT(*) as cnt FROM SUPPORT_DB.RAW.SUPPORT_TICKETS").collect()
        total_tickets = result[0]['CNT']
        st.metric(":ticket: Total Tickets", f"{total_tickets:,}")
    except Exception as e:
        st.metric(":ticket: Total Tickets", "N/A")

with col2:
    try:
        result = session.sql("SELECT COUNT(*) as cnt FROM SUPPORT_DB.RAW.CHAT_LOGS").collect()
        total_chats = result[0]['CNT']
        st.metric(":speech_balloon: Total Chats", f"{total_chats:,}")
    except Exception as e:
        st.metric(":speech_balloon: Total Chats", "N/A")

with col3:
    try:
        result = session.sql("""
            SELECT COUNT(*) as cnt FROM SUPPORT_DB.RAW.SUPPORT_TICKETS 
            WHERE STATUS NOT IN ('Resolved', 'Closed')
        """).collect()
        open_tickets = result[0]['CNT']
        st.metric(":rotating_light: Open Tickets", f"{open_tickets:,}")
    except Exception as e:
        st.metric(":rotating_light: Open Tickets", "N/A")

with col4:
    try:
        result = session.sql("""
            SELECT AVG(CUSTOMER_SATISFACTION_SCORE) as avg_score 
            FROM SUPPORT_DB.RAW.SUPPORT_TICKETS 
            WHERE CUSTOMER_SATISFACTION_SCORE IS NOT NULL
        """).collect()
        avg_csat = result[0]['AVG_SCORE']
        if avg_csat:
            st.metric(":star: Avg CSAT", f"{avg_csat:.1f}/5")
        else:
            st.metric(":star: Avg CSAT", "N/A")
    except Exception as e:
        st.metric(":star: Avg CSAT", "N/A")

st.divider()

# Two column layout for charts
col_left, col_right = st.columns(2)

with col_left:
    st.subheader(":ticket: Tickets by Status")
    try:
        df_status = session.sql("""
            SELECT STATUS, COUNT(*) as COUNT 
            FROM SUPPORT_DB.RAW.SUPPORT_TICKETS 
            GROUP BY STATUS 
            ORDER BY COUNT DESC
        """).to_pandas()
        st.bar_chart(df_status.set_index('STATUS'))
    except Exception as e:
        st.error(f"Error loading ticket status: {e}")

with col_right:
    st.subheader(":speech_balloon: Chats by Resolution")
    try:
        df_resolution = session.sql("""
            SELECT RESOLUTION_STATUS, COUNT(*) as COUNT 
            FROM SUPPORT_DB.RAW.CHAT_LOGS 
            GROUP BY RESOLUTION_STATUS 
            ORDER BY COUNT DESC
        """).to_pandas()
        st.bar_chart(df_resolution.set_index('RESOLUTION_STATUS'))
    except Exception as e:
        st.error(f"Error loading chat resolution: {e}")

st.divider()

# Priority and Category breakdown
col_left2, col_right2 = st.columns(2)

with col_left2:
    st.subheader(":exclamation: Tickets by Priority")
    try:
        df_priority = session.sql("""
            SELECT PRIORITY, COUNT(*) as COUNT 
            FROM SUPPORT_DB.RAW.SUPPORT_TICKETS 
            GROUP BY PRIORITY 
            ORDER BY 
                CASE PRIORITY 
                    WHEN 'Critical' THEN 1 
                    WHEN 'High' THEN 2 
                    WHEN 'Medium' THEN 3 
                    WHEN 'Low' THEN 4 
                END
        """).to_pandas()
        st.bar_chart(df_priority.set_index('PRIORITY'))
    except Exception as e:
        st.error(f"Error loading priority data: {e}")

with col_right2:
    st.subheader(":label: Top Categories")
    try:
        df_category = session.sql("""
            SELECT SELF_REPORTED_CATEGORY as CATEGORY, COUNT(*) as COUNT 
            FROM SUPPORT_DB.RAW.SUPPORT_TICKETS 
            GROUP BY SELF_REPORTED_CATEGORY 
            ORDER BY COUNT DESC
            LIMIT 10
        """).to_pandas()
        st.bar_chart(df_category.set_index('CATEGORY'))
    except Exception as e:
        st.error(f"Error loading category data: {e}")

st.divider()

# Recent Activity
st.subheader(":clock1: Recent Activity")

tab1, tab2 = st.tabs(["Recent Tickets", "Recent Chats"])

with tab1:
    try:
        df_recent_tickets = session.sql("""
            SELECT 
                TICKET_NUMBER,
                SUBJECT,
                PRIORITY,
                STATUS,
                ASSIGNED_AGENT,
                CREATED_DATE
            FROM SUPPORT_DB.RAW.SUPPORT_TICKETS 
            ORDER BY CREATED_DATE DESC
            LIMIT 10
        """).to_pandas()
        st.dataframe(df_recent_tickets, use_container_width=True)
    except Exception as e:
        st.error(f"Error loading recent tickets: {e}")

with tab2:
    try:
        df_recent_chats = session.sql("""
            SELECT 
                CHAT_ID,
                CUSTOMER_NAME,
                AGENT_NAME,
                SELF_REPORTED_CATEGORY as CATEGORY,
                RESOLUTION_STATUS,
                CHAT_DURATION_MINUTES as DURATION_MIN,
                CHAT_TIMESTAMP
            FROM SUPPORT_DB.RAW.CHAT_LOGS 
            ORDER BY CHAT_TIMESTAMP DESC
            LIMIT 10
        """).to_pandas()
        st.dataframe(df_recent_chats, use_container_width=True)
    except Exception as e:
        st.error(f"Error loading recent chats: {e}")

# Sidebar navigation info
with st.sidebar:
    st.header(":compass: Navigation")
    st.markdown("""
    Use the sidebar to navigate between pages:
    
    - **Home** - Overview dashboard
    - **Tickets** - Support ticket analytics
    - **Chats** - Chat conversation analytics  
    - **Search** - AI-powered search
    - **Assistant** - Chat with your data
    """)
    
    st.divider()
    
    st.markdown("**Data Sources:**")
    st.markdown("- `SUPPORT_TICKETS` - 100 records")
    st.markdown("- `CHAT_LOGS` - 100 records")
