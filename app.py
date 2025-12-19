import streamlit as st
import pandas as pd
import duckdb
from openai import OpenAI  # Use the latest 2025 OpenAI client

# 1. Configuration - Read from Streamlit Secrets
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])
# Using gpt-5-mini for maximum speed and lowest token cost
MODEL_ID = "gpt-5-mini" 

st.set_page_config(page_title="Procurement AI (OpenAI)", layout="wide")
st.title("💼 Strategic Procurement POC")

@st.cache_resource
def get_connection(uploaded_file):
    con = duckdb.connect(database=':memory:')
    df = pd.read_csv(uploaded_file)
    con.execute("CREATE TABLE spend AS SELECT * FROM df")
    return con

# Sidebar for Admin setup
with st.sidebar:
    st.header("Admin Setup")
    uploaded_file = st.file_uploader("Upload Spend CSV", type="csv")
    if uploaded_file:
        con = get_connection(uploaded_file)
        schema = con.execute("DESCRIBE spend").df().to_string()
        st.success("Database Ready!")

# Main Chat
if uploaded_file:
    query = st.chat_input("Ask a procurement question...")
    if query:
        with st.chat_message("user"):
            st.write(query)

        try:
            # STEP A: Text-to-SQL
            sql_response = client.chat.completions.create(
                model=MODEL_ID,
                messages=[
                    {"role": "system", "content": f"You are a DuckDB expert. Table is 'spend'. Schema: {schema}. Return ONLY SQL."},
                    {"role": "user", "content": query}
                ]
            )
            sql_raw = sql_response.choices[0].message.content.strip().replace('```sql', '').replace('```', '')
            results = con.execute(sql_raw).df()

            with st.chat_message("assistant"):
                st.subheader("📊 Query Results")
                st.dataframe(results)

                # STEP B: Strategic Insight
                insight_response = client.chat.completions.create(
                    model=MODEL_ID,
                    messages=[
                        {"role": "system", "content": "You are a Chief Procurement Officer. Analyze data for savings and compliance."},
                        {"role": "user", "content": f"User Asked: {query}\nData Result: {results.to_string()}"}
                    ]
                )
                st.markdown("---")
                st.markdown(f"### 💡 Strategic Recommendation\n{insight_response.choices[0].message.content}")
                
        except Exception as e:
            st.error(f"Error: {e}")