import streamlit as st
from snowflake.snowpark.context import get_active_session
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(
    page_title="Ticket Analytics",
    page_icon="🎫",
    layout="wide"
)

# Get Snowflake session
session = get_active_session()

st.title("🎫 Support Ticket Analytics")
st.markdown("Deep dive into support ticket data and agent performance")

# Sidebar filters
st.sidebar.header("Filters")

# Get unique values for filters
@st.cache_data(ttl=300)
def get_filter_options():
    priorities = session.sql("SELECT DISTINCT PRIORITY FROM SUPPORT_DB.RAW.SUPPORT_TICKETS WHERE PRIORITY IS NOT NULL").to_pandas()
    statuses = session.sql("SELECT DISTINCT STATUS FROM SUPPORT_DB.RAW.SUPPORT_TICKETS WHERE STATUS IS NOT NULL").to_pandas()
    categories = session.sql("SELECT DISTINCT SELF_REPORTED_CATEGORY FROM SUPPORT_DB.RAW.SUPPORT_TICKETS WHERE SELF_REPORTED_CATEGORY IS NOT NULL").to_pandas()
    agents = session.sql("SELECT DISTINCT ASSIGNED_AGENT FROM SUPPORT_DB.RAW.SUPPORT_TICKETS WHERE ASSIGNED_AGENT IS NOT NULL").to_pandas()
    return priorities, statuses, categories, agents

priorities_df, statuses_df, categories_df, agents_df = get_filter_options()

selected_priorities = st.sidebar.multiselect(
    "Priority",
    options=priorities_df['PRIORITY'].tolist(),
    default=[]
)

selected_statuses = st.sidebar.multiselect(
    "Status", 
    options=statuses_df['STATUS'].tolist(),
    default=[]
)

selected_categories = st.sidebar.multiselect(
    "Category",
    options=categories_df['SELF_REPORTED_CATEGORY'].tolist(),
    default=[]
)

selected_agents = st.sidebar.multiselect(
    "Assigned Agent",
    options=agents_df['ASSIGNED_AGENT'].tolist(),
    default=[]
)

# Build WHERE clause
where_conditions = []
if selected_priorities:
    priorities_str = "', '".join(selected_priorities)
    where_conditions.append(f"PRIORITY IN ('{priorities_str}')")
if selected_statuses:
    statuses_str = "', '".join(selected_statuses)
    where_conditions.append(f"STATUS IN ('{statuses_str}')")
if selected_categories:
    categories_str = "', '".join(selected_categories)
    where_conditions.append(f"SELF_REPORTED_CATEGORY IN ('{categories_str}')")
if selected_agents:
    agents_str = "', '".join(selected_agents)
    where_conditions.append(f"ASSIGNED_AGENT IN ('{agents_str}')")

where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"

# Main metrics - FIXED: Count both Resolved and Closed as completed
st.header("Overview Metrics")

metrics_query = f"""
SELECT 
    COUNT(*) as total_tickets,
    COUNT(CASE WHEN STATUS IN ('Resolved', 'Closed') THEN 1 END) as completed_tickets,
    COUNT(CASE WHEN STATUS IN ('Open', 'New') THEN 1 END) as open_tickets,
    COUNT(CASE WHEN STATUS = 'In Progress' THEN 1 END) as in_progress_tickets,
    COUNT(CASE WHEN PRIORITY = 'Critical' THEN 1 END) as critical_tickets,
    AVG(RESOLUTION_TIME_HOURS) as avg_resolution_time,
    AVG(CUSTOMER_SATISFACTION_SCORE) as avg_satisfaction,
    COUNT(RESOLUTION_TIME_HOURS) as has_resolution_data,
    COUNT(CUSTOMER_SATISFACTION_SCORE) as has_satisfaction_data
FROM SUPPORT_DB.RAW.SUPPORT_TICKETS
WHERE {where_clause}
"""

metrics_df = session.sql(metrics_query).to_pandas()

total = int(metrics_df['TOTAL_TICKETS'].iloc[0])
has_res = int(metrics_df['HAS_RESOLUTION_DATA'].iloc[0])
has_sat = int(metrics_df['HAS_SATISFACTION_DATA'].iloc[0])

col1, col2, col3, col4, col5, col6 = st.columns(6)
with col1:
    st.metric("Total Tickets", total)
with col2:
    st.metric("Completed", int(metrics_df['COMPLETED_TICKETS'].iloc[0]), help="Resolved + Closed")
with col3:
    st.metric("Open/New", int(metrics_df['OPEN_TICKETS'].iloc[0]))
with col4:
    st.metric("In Progress", int(metrics_df['IN_PROGRESS_TICKETS'].iloc[0]))
with col5:
    avg_res = metrics_df['AVG_RESOLUTION_TIME'].iloc[0]
    if pd.notna(avg_res) and has_res > 0:
        st.metric("Avg Resolution (hrs)", f"{avg_res:.1f}", help=f"Based on {has_res}/{total} tickets with data")
    else:
        st.metric("Avg Resolution (hrs)", "N/A", help="No resolution data available")
with col6:
    avg_sat = metrics_df['AVG_SATISFACTION'].iloc[0]
    if pd.notna(avg_sat) and has_sat > 0:
        st.metric("Avg Satisfaction", f"{avg_sat:.1f}", help=f"Based on {has_sat}/{total} tickets with data")
    else:
        st.metric("Avg Satisfaction", "N/A", help="No satisfaction data available")

# Data quality warning
data_coverage = min(has_res, has_sat) / total * 100 if total > 0 else 0
if data_coverage < 50:
    st.warning(f"Data Quality Notice: Only {has_res}/{total} tickets ({has_res/total*100:.0f}%) have resolution time and {has_sat}/{total} ({has_sat/total*100:.0f}%) have satisfaction scores.")

st.divider()

# Charts row
col1, col2 = st.columns(2)

with col1:
    st.subheader("Tickets by Priority")
    priority_query = f"""
    SELECT PRIORITY, COUNT(*) as TICKET_COUNT,
           CASE PRIORITY 
               WHEN 'Critical' THEN 1 
               WHEN 'High' THEN 2 
               WHEN 'Medium' THEN 3 
               WHEN 'Low' THEN 4 
               ELSE 5 
           END as SORT_ORDER
    FROM SUPPORT_DB.RAW.SUPPORT_TICKETS
    WHERE {where_clause} AND PRIORITY IS NOT NULL
    GROUP BY PRIORITY
    ORDER BY SORT_ORDER
    """
    priority_df = session.sql(priority_query).to_pandas()
    
    if not priority_df.empty:
        colors = {'Critical': '#ff4b4b', 'High': '#ffa500', 'Medium': '#ffcc00', 'Low': '#00cc00'}
        
        fig = go.Figure(data=[go.Pie(
            labels=priority_df['PRIORITY'].tolist(),
            values=priority_df['TICKET_COUNT'].tolist(),
            hole=0.4,
            marker_colors=[colors.get(p, '#888888') for p in priority_df['PRIORITY'].tolist()],
            textinfo='label+value+percent',
            textposition='outside'
        )])
        fig.update_layout(margin=dict(t=20, b=20, l=20, r=20), showlegend=True)
        st.plotly_chart(fig, use_container_width=True)
        
        # Show data table
        with st.expander("View Data"):
            display_priority = priority_df[['PRIORITY', 'TICKET_COUNT']].copy()
            display_priority['PERCENTAGE'] = (display_priority['TICKET_COUNT'] / display_priority['TICKET_COUNT'].sum() * 100).round(1).astype(str) + '%'
            st.dataframe(display_priority, use_container_width=True)
    else:
        st.info("No data available")

with col2:
    st.subheader("Tickets by Status")
    try:
        status_query = f"""
        SELECT STATUS, COUNT(*) as TICKET_COUNT,
               CASE STATUS
                   WHEN 'New' THEN 1
                   WHEN 'Open' THEN 2
                   WHEN 'In Progress' THEN 3
                   WHEN 'Pending Customer' THEN 4
                   WHEN 'Resolved' THEN 5
                   WHEN 'Closed' THEN 6
                   ELSE 7
               END as SORT_ORDER
        FROM SUPPORT_DB.RAW.SUPPORT_TICKETS
        WHERE {where_clause} AND STATUS IS NOT NULL
        GROUP BY STATUS
        ORDER BY SORT_ORDER
        """
        status_df = session.sql(status_query).to_pandas()
        
        if not status_df.empty and len(status_df) > 0:
            # Color code by status type
            status_colors = {
                'New': '#17becf',
                'Open': '#1f77b4', 
                'In Progress': '#ff7f0e',
                'Pending Customer': '#9467bd',
                'Resolved': '#2ca02c',
                'Closed': '#7f7f7f'
            }
            colors = [status_colors.get(s, '#888888') for s in status_df['STATUS']]
            
            fig = go.Figure(data=[go.Bar(
                x=status_df['STATUS'],
                y=status_df['TICKET_COUNT'],
                marker_color=colors,
                text=status_df['TICKET_COUNT'],
                textposition='auto'
            )])
            fig.update_layout(
                margin=dict(t=20, b=40, l=20, r=20),
                xaxis_title="Status",
                yaxis_title="Ticket Count"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Show data table
            with st.expander("View Data"):
                st.dataframe(status_df[['STATUS', 'TICKET_COUNT']], use_container_width=True)
        else:
            st.info("No data available")
    except Exception as e:
        st.error(f"Error loading status chart: {e}")

# Category breakdown - FIXED: Removed misleading color scale
st.subheader("Tickets by Category")
category_query = f"""
SELECT SELF_REPORTED_CATEGORY as CATEGORY, 
       COUNT(*) as COUNT,
       AVG(RESOLUTION_TIME_HOURS) as AVG_RESOLUTION_TIME,
       COUNT(RESOLUTION_TIME_HOURS) as HAS_RES_DATA
FROM SUPPORT_DB.RAW.SUPPORT_TICKETS
WHERE {where_clause} AND SELF_REPORTED_CATEGORY IS NOT NULL
GROUP BY SELF_REPORTED_CATEGORY
ORDER BY COUNT DESC
"""
category_df = session.sql(category_query).to_pandas()

if not category_df.empty:
    # Check data quality for color scale
    categories_with_data = (category_df['HAS_RES_DATA'] > 0).sum()
    total_categories = len(category_df)
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        if categories_with_data >= total_categories * 0.5:
            # Use color scale only if >50% categories have data
            fig = px.bar(category_df, x='CATEGORY', y='COUNT', 
                         color='AVG_RESOLUTION_TIME',
                         color_continuous_scale='RdYlGn_r',
                         labels={'AVG_RESOLUTION_TIME': 'Avg Resolution (hrs)', 'COUNT': 'Ticket Count'},
                         text='COUNT')
        else:
            # Simple bar chart without misleading colors
            fig = px.bar(category_df, x='CATEGORY', y='COUNT',
                         labels={'COUNT': 'Ticket Count'},
                         text='COUNT')
            fig.update_traces(marker_color='#1f77b4')
        
        fig.update_layout(margin=dict(t=20, b=40, l=20, r=20), xaxis_tickangle=-45)
        fig.update_traces(textposition='outside')
        st.plotly_chart(fig, use_container_width=True)
        
        if categories_with_data < total_categories * 0.5:
            st.caption(f"Color scale disabled: Only {categories_with_data}/{total_categories} categories have resolution time data")
    
    with col2:
        st.markdown("**Category Summary**")
        display_cat = category_df[['CATEGORY', 'COUNT']].copy()
        display_cat = display_cat.rename(columns={'CATEGORY': 'Category', 'COUNT': 'Tickets'})
        st.dataframe(display_cat, use_container_width=True)
else:
    st.info("No data available")

st.divider()

# Agent Performance - FIXED: Removed misleading color scale
st.header("Agent Performance")

agent_query = f"""
SELECT 
    ASSIGNED_AGENT,
    COUNT(*) as TICKETS_HANDLED,
    COUNT(CASE WHEN STATUS IN ('Resolved', 'Closed') THEN 1 END) as COMPLETED,
    AVG(RESOLUTION_TIME_HOURS) as AVG_RESOLUTION_TIME,
    AVG(CUSTOMER_SATISFACTION_SCORE) as AVG_SATISFACTION,
    COUNT(CUSTOMER_SATISFACTION_SCORE) as HAS_SAT_DATA
FROM SUPPORT_DB.RAW.SUPPORT_TICKETS
WHERE {where_clause} AND ASSIGNED_AGENT IS NOT NULL
GROUP BY ASSIGNED_AGENT
ORDER BY TICKETS_HANDLED DESC
"""
agent_df = session.sql(agent_query).to_pandas()

if not agent_df.empty:
    # Check data quality
    agents_with_sat = (agent_df['HAS_SAT_DATA'] > 0).sum()
    total_agents = len(agent_df)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Tickets per Agent")
        
        # Show top 15 agents for readability
        top_agents = agent_df.head(15).copy()
        
        if agents_with_sat >= total_agents * 0.5:
            # Use color only if >50% have satisfaction data
            fig = px.bar(top_agents, x='ASSIGNED_AGENT', y='TICKETS_HANDLED',
                         color='AVG_SATISFACTION', color_continuous_scale='RdYlGn',
                         labels={'AVG_SATISFACTION': 'Avg Satisfaction', 'TICKETS_HANDLED': 'Tickets'},
                         text='TICKETS_HANDLED')
        else:
            # Simple bar chart - color by completion rate instead
            top_agents['COMPLETION_RATE'] = (top_agents['COMPLETED'] / top_agents['TICKETS_HANDLED'] * 100).round(1)
            fig = px.bar(top_agents, x='ASSIGNED_AGENT', y='TICKETS_HANDLED',
                         color='COMPLETION_RATE', color_continuous_scale='Blues',
                         labels={'COMPLETION_RATE': 'Completion %', 'TICKETS_HANDLED': 'Tickets'},
                         text='TICKETS_HANDLED')
            st.caption(f"Showing completion rate instead of satisfaction (only {agents_with_sat}/{total_agents} agents have satisfaction data)")
        
        fig.update_layout(margin=dict(t=20, b=80, l=20, r=20), xaxis_tickangle=-45)
        fig.update_traces(textposition='outside')
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Agent Metrics Table")
        display_df = agent_df.copy()
        display_df['COMPLETION_RATE'] = (display_df['COMPLETED'] / display_df['TICKETS_HANDLED'] * 100).round(1).astype(str) + '%'
        display_df['AVG_RESOLUTION_TIME'] = display_df['AVG_RESOLUTION_TIME'].apply(lambda x: f"{x:.1f}" if pd.notna(x) else "N/A")
        display_df['AVG_SATISFACTION'] = display_df['AVG_SATISFACTION'].apply(lambda x: f"{x:.2f}" if pd.notna(x) else "N/A")
        
        display_cols = ['ASSIGNED_AGENT', 'TICKETS_HANDLED', 'COMPLETED', 'COMPLETION_RATE', 'AVG_RESOLUTION_TIME', 'AVG_SATISFACTION']
        display_df = display_df[display_cols].rename(columns={
            'ASSIGNED_AGENT': 'Agent',
            'TICKETS_HANDLED': 'Tickets',
            'COMPLETED': 'Completed',
            'COMPLETION_RATE': 'Rate',
            'AVG_RESOLUTION_TIME': 'Avg Res (hrs)',
            'AVG_SATISFACTION': 'Avg Sat'
        })
        st.dataframe(display_df, use_container_width=True, height=400)
else:
    st.info("No agent data available")

st.divider()

# Ticket Details
st.header("Ticket Details")

detail_query = f"""
SELECT 
    TICKET_NUMBER,
    SUBJECT,
    SELF_REPORTED_CATEGORY as CATEGORY,
    PRIORITY,
    STATUS,
    ASSIGNED_AGENT,
    CREATED_DATE,
    RESOLUTION_TIME_HOURS,
    CUSTOMER_SATISFACTION_SCORE as SATISFACTION_SCORE
FROM SUPPORT_DB.RAW.SUPPORT_TICKETS
WHERE {where_clause}
ORDER BY CREATED_DATE DESC
LIMIT 100
"""
details_df = session.sql(detail_query).to_pandas()

if not details_df.empty:
    st.dataframe(details_df, use_container_width=True)
    
    # Ticket detail viewer
    st.subheader("View Ticket Details")
    ticket_list = details_df['TICKET_NUMBER'].tolist()
    selected_ticket = st.selectbox("Select a ticket", ticket_list)
    
    if selected_ticket:
        ticket_detail = session.sql(f"""
        SELECT * FROM SUPPORT_DB.RAW.SUPPORT_TICKETS 
        WHERE TICKET_NUMBER = '{selected_ticket}'
        """).to_pandas()
        
        if not ticket_detail.empty:
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Subject:** {ticket_detail['SUBJECT'].iloc[0]}")
                st.markdown(f"**Category:** {ticket_detail['SELF_REPORTED_CATEGORY'].iloc[0]}")
                st.markdown(f"**Priority:** {ticket_detail['PRIORITY'].iloc[0]}")
                st.markdown(f"**Status:** {ticket_detail['STATUS'].iloc[0]}")
            with col2:
                st.markdown(f"**Assigned Agent:** {ticket_detail['ASSIGNED_AGENT'].iloc[0]}")
                st.markdown(f"**Created:** {ticket_detail['CREATED_DATE'].iloc[0]}")
                res_time = ticket_detail['RESOLUTION_TIME_HOURS'].iloc[0]
                st.markdown(f"**Resolution Time:** {res_time:.1f} hrs" if pd.notna(res_time) else "**Resolution Time:** N/A")
                sat_score = ticket_detail['CUSTOMER_SATISFACTION_SCORE'].iloc[0]
                st.markdown(f"**Satisfaction:** {sat_score:.1f}" if pd.notna(sat_score) else "**Satisfaction:** N/A")
            
            st.markdown("**Description:**")
            st.text_area("", value=ticket_detail['DESCRIPTION'].iloc[0] if 'DESCRIPTION' in ticket_detail.columns else "No description", height=150, disabled=True, label_visibility="collapsed")
else:
    st.info("No tickets found with current filters")
