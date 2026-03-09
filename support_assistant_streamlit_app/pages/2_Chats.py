"""
Chat Logs Analytics Page
"""

import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(
    page_title="Chats | Support Hub",
    page_icon=":speech_balloon:",
    layout="wide"
)

@st.cache_resource
def get_session():
    return get_active_session()

session = get_session()

# Header
st.title(":speech_balloon: Chat Analytics")
st.markdown("Analyze customer chat conversations and agent performance")

st.divider()

# Filters in sidebar
with st.sidebar:
    st.header(":mag: Filters")
    
    # Resolution Status filter
    try:
        statuses = session.sql("SELECT DISTINCT RESOLUTION_STATUS FROM SUPPORT_DB.RAW.CHAT_LOGS ORDER BY RESOLUTION_STATUS").to_pandas()['RESOLUTION_STATUS'].tolist()
        selected_status = st.multiselect("Resolution Status", statuses, default=statuses)
    except:
        selected_status = []
    
    # Category filter
    try:
        categories = session.sql("SELECT DISTINCT SELF_REPORTED_CATEGORY FROM SUPPORT_DB.RAW.CHAT_LOGS ORDER BY SELF_REPORTED_CATEGORY").to_pandas()['SELF_REPORTED_CATEGORY'].tolist()
        selected_category = st.multiselect("Category", categories, default=categories)
    except:
        selected_category = []
    
    # Sentiment filter
    try:
        sentiments = session.sql("SELECT DISTINCT SELF_REPORTED_SENTIMENT FROM SUPPORT_DB.RAW.CHAT_LOGS WHERE SELF_REPORTED_SENTIMENT IS NOT NULL ORDER BY SELF_REPORTED_SENTIMENT").to_pandas()['SELF_REPORTED_SENTIMENT'].tolist()
        selected_sentiment = st.multiselect("Sentiment", sentiments, default=[])
    except:
        selected_sentiment = []
    
    # Agent filter
    try:
        agents = session.sql("SELECT DISTINCT AGENT_NAME FROM SUPPORT_DB.RAW.CHAT_LOGS WHERE AGENT_NAME IS NOT NULL ORDER BY AGENT_NAME").to_pandas()['AGENT_NAME'].tolist()
        selected_agent = st.multiselect("Agent", agents, default=[])
    except:
        selected_agent = []
    
    # Duration filter
    st.markdown("**Chat Duration (mins)**")
    min_duration = st.number_input("Min Duration", min_value=0, value=0)
    max_duration = st.number_input("Max Duration", min_value=0, value=100)

# Build filter clause
def build_where_clause():
    conditions = []
    
    if selected_status:
        status_list = "', '".join(selected_status)
        conditions.append(f"RESOLUTION_STATUS IN ('{status_list}')")
    
    if selected_category:
        category_list = "', '".join(selected_category)
        conditions.append(f"SELF_REPORTED_CATEGORY IN ('{category_list}')")
    
    if selected_sentiment:
        sentiment_list = "', '".join(selected_sentiment)
        conditions.append(f"SELF_REPORTED_SENTIMENT IN ('{sentiment_list}')")
    
    if selected_agent:
        agent_list = "', '".join(selected_agent)
        conditions.append(f"AGENT_NAME IN ('{agent_list}')")
    
    if min_duration > 0:
        conditions.append(f"CHAT_DURATION_MINUTES >= {min_duration}")
    
    if max_duration < 100:
        conditions.append(f"CHAT_DURATION_MINUTES <= {max_duration}")
    
    if conditions:
        return "WHERE " + " AND ".join(conditions)
    return ""

where_clause = build_where_clause()

# Metrics Row
col1, col2, col3, col4 = st.columns(4)

with col1:
    try:
        result = session.sql(f"SELECT COUNT(*) as cnt FROM SUPPORT_DB.RAW.CHAT_LOGS {where_clause}").collect()
        st.metric(":speech_balloon: Total Chats", f"{result[0]['CNT']:,}")
    except:
        st.metric(":speech_balloon: Total Chats", "N/A")

with col2:
    try:
        result = session.sql(f"""
            SELECT AVG(CHAT_DURATION_MINUTES) as avg_dur 
            FROM SUPPORT_DB.RAW.CHAT_LOGS 
            {where_clause}
        """).collect()
        avg_dur = result[0]['AVG_DUR']
        if avg_dur:
            st.metric(":clock3: Avg Duration (mins)", f"{avg_dur:.1f}")
        else:
            st.metric(":clock3: Avg Duration (mins)", "N/A")
    except:
        st.metric(":clock3: Avg Duration (mins)", "N/A")

with col3:
    try:
        result = session.sql(f"""
            SELECT 
                100.0 * SUM(CASE WHEN RESOLUTION_STATUS = 'Resolved' THEN 1 ELSE 0 END) / COUNT(*) as rate
            FROM SUPPORT_DB.RAW.CHAT_LOGS 
            {where_clause}
        """).collect()
        rate = result[0]['RATE']
        if rate:
            st.metric(":white_check_mark: Resolution Rate", f"{rate:.1f}%")
        else:
            st.metric(":white_check_mark: Resolution Rate", "N/A")
    except:
        st.metric(":white_check_mark: Resolution Rate", "N/A")

with col4:
    try:
        result = session.sql(f"""
            SELECT COUNT(*) as cnt FROM SUPPORT_DB.RAW.CHAT_LOGS 
            {where_clause} {"AND" if where_clause else "WHERE"} RESOLUTION_STATUS = 'Escalated'
        """).collect()
        st.metric(":rotating_light: Escalated", f"{result[0]['CNT']:,}")
    except:
        st.metric(":rotating_light: Escalated", "N/A")

st.divider()

# Charts
col_left, col_right = st.columns(2)

with col_left:
    st.subheader(":bar_chart: Resolution Status")
    try:
        df = session.sql(f"""
            SELECT RESOLUTION_STATUS, COUNT(*) as COUNT 
            FROM SUPPORT_DB.RAW.CHAT_LOGS 
            {where_clause}
            GROUP BY RESOLUTION_STATUS 
            ORDER BY COUNT DESC
        """).to_pandas()
        if not df.empty:
            st.bar_chart(df.set_index('RESOLUTION_STATUS'))
        else:
            st.info("No data matching filters")
    except Exception as e:
        st.error(f"Error: {e}")

with col_right:
    st.subheader(":label: Chats by Category")
    try:
        df = session.sql(f"""
            SELECT SELF_REPORTED_CATEGORY as CATEGORY, COUNT(*) as COUNT 
            FROM SUPPORT_DB.RAW.CHAT_LOGS 
            {where_clause}
            GROUP BY SELF_REPORTED_CATEGORY 
            ORDER BY COUNT DESC
        """).to_pandas()
        if not df.empty:
            st.bar_chart(df.set_index('CATEGORY'))
        else:
            st.info("No data matching filters")
    except Exception as e:
        st.error(f"Error: {e}")

st.divider()

# Sentiment Distribution
col_left2, col_right2 = st.columns(2)

with col_left2:
    st.subheader(":slightly_smiling_face: Sentiment Distribution")
    try:
        df = session.sql(f"""
            SELECT SELF_REPORTED_SENTIMENT as SENTIMENT, COUNT(*) as COUNT 
            FROM SUPPORT_DB.RAW.CHAT_LOGS 
            {where_clause}
            GROUP BY SELF_REPORTED_SENTIMENT 
            ORDER BY COUNT DESC
        """).to_pandas()
        if not df.empty:
            st.bar_chart(df.set_index('SENTIMENT'))
        else:
            st.info("No data matching filters")
    except Exception as e:
        st.error(f"Error: {e}")

with col_right2:
    st.subheader(":package: Products Mentioned")
    try:
        df = session.sql(f"""
            SELECT PRODUCT_MENTIONED as PRODUCT, COUNT(*) as COUNT 
            FROM SUPPORT_DB.RAW.CHAT_LOGS 
            {where_clause}
            GROUP BY PRODUCT_MENTIONED 
            ORDER BY COUNT DESC
            LIMIT 10
        """).to_pandas()
        if not df.empty:
            st.bar_chart(df.set_index('PRODUCT'))
        else:
            st.info("No data matching filters")
    except Exception as e:
        st.error(f"Error: {e}")

st.divider()

# Agent Performance
st.subheader(":busts_in_silhouette: Agent Performance")

try:
    df_agents = session.sql(f"""
        SELECT 
            AGENT_NAME as AGENT,
            COUNT(*) as TOTAL_CHATS,
            SUM(CASE WHEN RESOLUTION_STATUS = 'Resolved' THEN 1 ELSE 0 END) as RESOLVED,
            SUM(CASE WHEN RESOLUTION_STATUS = 'Escalated' THEN 1 ELSE 0 END) as ESCALATED,
            AVG(CHAT_DURATION_MINUTES) as AVG_DURATION_MIN,
            ROUND(100.0 * SUM(CASE WHEN RESOLUTION_STATUS = 'Resolved' THEN 1 ELSE 0 END) / COUNT(*), 1) as RESOLUTION_RATE
        FROM SUPPORT_DB.RAW.CHAT_LOGS 
        {where_clause}
        GROUP BY AGENT_NAME
        ORDER BY TOTAL_CHATS DESC
    """).to_pandas()
    
    if not df_agents.empty:
        st.dataframe(
            df_agents,
            use_container_width=True
        )
    else:
        st.info("No data matching filters")
except Exception as e:
    st.error(f"Error loading agent data: {e}")

st.divider()

# Chat Details Table
st.subheader(":clipboard: Chat Details")

try:
    df_chats = session.sql(f"""
        SELECT 
            CHAT_ID,
            CUSTOMER_NAME,
            AGENT_NAME,
            SELF_REPORTED_CATEGORY as CATEGORY,
            SELF_REPORTED_SENTIMENT as SENTIMENT,
            RESOLUTION_STATUS,
            CHAT_DURATION_MINUTES as DURATION_MIN,
            PRODUCT_MENTIONED as PRODUCT,
            CHAT_TIMESTAMP
        FROM SUPPORT_DB.RAW.CHAT_LOGS 
        {where_clause}
        ORDER BY CHAT_TIMESTAMP DESC
    """).to_pandas()
    
    if not df_chats.empty:
        st.dataframe(df_chats, use_container_width=True)
    else:
        st.info("No chats matching filters")
except Exception as e:
    st.error(f"Error loading chats: {e}")

# Chat Conversation Viewer
st.divider()
st.subheader(":mag_right: View Chat Conversation")

chat_id = st.text_input("Enter Chat ID to view conversation:")

if chat_id:
    try:
        chat = session.sql(f"""
            SELECT * FROM SUPPORT_DB.RAW.CHAT_LOGS 
            WHERE CHAT_ID = '{chat_id}'
        """).to_pandas()
        
        if not chat.empty:
            row = chat.iloc[0]
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"**Customer:** {row['CUSTOMER_NAME']}")
                st.markdown(f"**Email:** {row['CUSTOMER_EMAIL']}")
            with col2:
                st.markdown(f"**Agent:** {row['AGENT_NAME']}")
                st.markdown(f"**Category:** {row['SELF_REPORTED_CATEGORY']}")
            with col3:
                st.markdown(f"**Status:** {row['RESOLUTION_STATUS']}")
                st.markdown(f"**Duration:** {row['CHAT_DURATION_MINUTES']} mins")
            
            st.markdown("---")
            st.markdown("**Conversation:**")
            
            # Display messages in chat format
            messages = row['MESSAGES']
            if messages:
                import json
                try:
                    msg_list = json.loads(messages)
                    for msg in msg_list:
                        sender = msg.get('sender', 'unknown')
                        text = msg.get('message', '')
                        timestamp = msg.get('timestamp', '')
                        
                        if sender == 'customer':
                            st.markdown(f"**:bust_in_silhouette: Customer** _{timestamp}_")
                            st.info(text)
                        else:
                            st.markdown(f"**:headphones: Agent** _{timestamp}_")
                            st.success(text)
                except json.JSONDecodeError:
                    st.text_area("", messages, height=300, disabled=True)
            else:
                st.info("No messages available")
            
            if row['TAGS']:
                st.markdown(f"**Tags:** {row['TAGS']}")
        else:
            st.warning(f"Chat {chat_id} not found")
    except Exception as e:
        st.error(f"Error loading chat: {e}")
