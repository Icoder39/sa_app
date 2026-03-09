"""
AI Support Assistant - Powered by Cortex Agent
Uses SUPPORT_DB.RAW.SUPPORT_HUB_AGENT via _snowflake API
Compatible with Warehouse Runtime for Streamlit in Snowflake
"""

import streamlit as st
import json
import _snowflake

st.set_page_config(
    page_title="AI Assistant | Support Hub",
    page_icon=":speech_balloon:",
    layout="wide"
)

# Agent Configuration
DATABASE = "SUPPORT_DB"
SCHEMA = "RAW"
AGENT_NAME = "SUPPORT_HUB_AGENT"


def call_agent(messages: list) -> dict:
    """
    Call the Cortex Agent using _snowflake.send_snow_api_request.
    This works in warehouse runtime for Streamlit in Snowflake.
    """
    # Build the API path
    api_path = f"/api/v2/databases/{DATABASE}/schemas/{SCHEMA}/agents/{AGENT_NAME}:run"
    
    # Build the request payload matching the expected format
    payload = {
        "messages": messages,
        "stream": False
    }
    
    try:
        # Make the API request using _snowflake module
        response = _snowflake.send_snow_api_request(
            "POST",
            api_path,
            {"Content-Type": "application/json"},
            {},
            payload,
            None,
            300  # timeout in seconds
        )
        
        # Handle response - could be tuple (status, headers, body) or dict
        if isinstance(response, tuple):
            status_code = response[0]
            response_body = response[2] if len(response) > 2 else response[1]
        elif isinstance(response, dict):
            status_code = response.get("status", 200)
            response_body = response.get("content", response)
        else:
            status_code = 200
            response_body = response
        
        # Parse response body if string
        if isinstance(response_body, str):
            try:
                data = json.loads(response_body)
            except json.JSONDecodeError:
                data = {"raw_response": response_body}
        else:
            data = response_body if isinstance(response_body, dict) else {"raw_response": str(response_body)}
        
        # Check for error status
        if status_code >= 400:
            error_msg = data.get("message", str(data))
            return {
                "success": False,
                "error": f"API returned status {status_code}: {error_msg}",
                "response": "",
                "raw": data
            }
        
        # Extract response from Cortex Agent format
        response_text = extract_response_text(data)
        sql_statements = extract_sql(data)
        
        return {
            "success": True,
            "response": response_text,
            "sql": sql_statements,
            "raw": data
        }
            
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "response": "",
            "raw": None
        }


def extract_response_text(data: dict) -> str:
    """Extract text response from various possible response structures."""
    texts = []
    
    # Structure 1: message.content[]
    message = data.get("message", {})
    if message:
        content_list = message.get("content", [])
        for content in content_list:
            if isinstance(content, dict):
                content_type = content.get("type", "")
                if content_type == "text":
                    texts.append(content.get("text", ""))
                elif content_type == "tool_result":
                    tool_content = content.get("content", [])
                    for tc in tool_content:
                        if isinstance(tc, dict) and tc.get("type") == "text":
                            texts.append(tc.get("text", ""))
                        elif isinstance(tc, dict) and tc.get("json"):
                            texts.append(json.dumps(tc.get("json"), indent=2))
    
    # Structure 2: Direct content array
    if not texts and "content" in data:
        content_list = data.get("content", [])
        if isinstance(content_list, list):
            for content in content_list:
                if isinstance(content, dict):
                    if content.get("type") == "text":
                        texts.append(content.get("text", ""))
    
    # Structure 3: messages array (conversation format)
    if not texts and "messages" in data:
        for msg in data.get("messages", []):
            if msg.get("role") == "assistant":
                msg_content = msg.get("content", [])
                if isinstance(msg_content, list):
                    for c in msg_content:
                        if isinstance(c, dict) and c.get("type") == "text":
                            texts.append(c.get("text", ""))
                elif isinstance(msg_content, str):
                    texts.append(msg_content)
    
    # Structure 4: Simple text field
    if not texts and "text" in data:
        texts.append(data.get("text", ""))
    
    # Structure 5: Response field
    if not texts and "response" in data:
        resp = data.get("response")
        if isinstance(resp, str):
            texts.append(resp)
        elif isinstance(resp, dict):
            texts.append(resp.get("text", str(resp)))
    
    return "\n".join(texts).strip()


def extract_sql(data: dict) -> list:
    """Extract SQL statements from response."""
    sql_statements = []
    
    message = data.get("message", {})
    content_list = message.get("content", []) if message else []
    
    for content in content_list:
        if isinstance(content, dict):
            if content.get("type") == "sql":
                sql_statements.append(content.get("statement", ""))
            elif content.get("type") == "tool_result":
                tool_content = content.get("content", [])
                for tc in tool_content:
                    if isinstance(tc, dict) and tc.get("type") == "sql":
                        sql_statements.append(tc.get("statement", ""))
    
    return sql_statements


def init_session_state():
    """Initialize session state."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "api_messages" not in st.session_state:
        st.session_state.api_messages = []
    if "debug_mode" not in st.session_state:
        st.session_state.debug_mode = False


def render_message(msg: dict):
    """Render a single message."""
    if msg["role"] == "user":
        st.markdown("**You:**")
        st.info(msg["content"])
    else:
        st.markdown("**Assistant:**")
        st.success(msg["content"])
        
        if msg.get("sql"):
            with st.expander("Generated SQL"):
                for sql in msg["sql"]:
                    st.code(sql, language="sql")
        
        if st.session_state.debug_mode and msg.get("raw"):
            with st.expander("Debug: Raw Response"):
                st.json(msg["raw"])


def main():
    """Main application."""
    init_session_state()
    
    # Header
    st.title("🧠 AI Support Assistant")
    st.markdown(f"Powered by **{AGENT_NAME}**")
    
    # Sidebar
    with st.sidebar:
        st.header("Settings")
        st.markdown(f"**Agent:** `{AGENT_NAME}`")
        st.markdown(f"**Location:** `{DATABASE}.{SCHEMA}`")
        
        st.markdown("---")
        
        st.session_state.debug_mode = st.checkbox("Debug Mode", value=st.session_state.debug_mode)
        
        if st.button("Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.api_messages = []
            st.rerun()
        
        st.markdown("---")
        
        st.markdown("**Agent Tools:**")
        st.markdown("""
        - **Analyst** - SQL queries
        - **TicketSearch** - Search tickets
        - **ChatSearch** - Search chats
        - **CallSearch** - Search calls
        - **DocSearch** - Search docs
        """)
        
        st.markdown("---")
        st.markdown("**Example Questions:**")
        st.caption("""
        - How many open tickets?
        - Find tickets about login issues
        - What are the top issues?
        - Show critical tickets
        """)
    
    # Chat history
    st.markdown("---")
    
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.messages:
            render_message(msg)
    
    # Input form - text_input submits on Enter key
    st.markdown("---")
    
    with st.form("chat_form", clear_on_submit=True):
        col1, col2 = st.columns([9, 1])
        with col1:
            user_input = st.text_input(
                "Your question:",
                placeholder="Ask a question... (Press Enter to send)",
                label_visibility="collapsed"
            )
        with col2:
            submitted = st.form_submit_button("➤", type="primary")
    
    # Quick suggestions
    if not st.session_state.messages:
        st.markdown("**Quick questions:**")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("How many tickets are open?", use_container_width=True):
                user_input = "How many support tickets are currently open?"
                submitted = True
            if st.button("Find login issues", use_container_width=True):
                user_input = "Find tickets about login or authentication issues"
                submitted = True
        
        with col2:
            if st.button("Top 5 issues reported", use_container_width=True):
                user_input = "What are the top 5 issues reported in support tickets?"
                submitted = True
            if st.button("Show critical tickets", use_container_width=True):
                user_input = "Show me all critical priority tickets"
                submitted = True
    
    # Process input
    if submitted and user_input and user_input.strip():
        user_input = user_input.strip()
        
        # Add user message
        st.session_state.messages.append({
            "role": "user",
            "content": user_input
        })
        
        # Build API message format
        st.session_state.api_messages.append({
            "role": "user",
            "content": [{"type": "text", "text": user_input}]
        })
        
        # Call agent
        with st.spinner("Thinking..."):
            result = call_agent(st.session_state.api_messages)
        
        if result["success"]:
            response_text = result["response"]
            
            if not response_text:
                response_text = "I received a response but couldn't extract text. Enable Debug Mode to see raw response."
            
            # Add assistant message
            st.session_state.messages.append({
                "role": "assistant",
                "content": response_text,
                "sql": result.get("sql", []),
                "raw": result.get("raw")
            })
            
            # Add to API messages for context
            st.session_state.api_messages.append({
                "role": "assistant",
                "content": [{"type": "text", "text": response_text}]
            })
        else:
            # Show error
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"Error: {result.get('error', 'Unknown error')}",
                "raw": result.get("raw")
            })
            # Remove last user message from API context on error
            st.session_state.api_messages.pop()
        
        st.rerun()


if __name__ == "__main__":
    main()
