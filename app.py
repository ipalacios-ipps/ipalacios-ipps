import streamlit as st
import pandas as pd
import duckdb
import google.generativeai as genai
import os
from dotenv import load_dotenv

# 1. Configuration
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-1.5-flash')

st.set_page_config(page_title="Procurement AI", layout="wide")
st.title("💼 Strategic Procurement POC")

# 2. Database Connection (Cached for Speed)
@st.cache_resource
def get_connection(uploaded_file):
    # 1. Connect to an in-memory database
    con = duckdb.connect(database=':memory:')
    
    # 2. Use Pandas to read the 'UploadedFile' object into memory
    # DuckDB cannot 'see' the object directly, but it can see a DataFrame
    df = pd.read_csv(uploaded_file)
    
    # 3. Register the DataFrame so DuckDB can query it as a table
    # DuckDB will automatically treat the 'df' variable as a table named 'spend'
    con.execute("CREATE TABLE spend AS SELECT * FROM df")
    
    return con

# 3. UI: Sidebar Upload
with st.sidebar:
    st.header("Admin Setup")
    uploaded_file = st.file_uploader("Upload Spend CSV", type="csv")
    if uploaded_file:
        con = get_connection(uploaded_file)
        schema = con.execute("DESCRIBE spend").df().to_string()
        st.success("Database Ready!")

# 4. Main Chat Interface
if uploaded_file:
    query = st.chat_input("Ask about spend optimization or contract compliance...")

    if query:
        with st.chat_message("user"):
            st.write(query)

        # STEP A: Text-to-SQL (The "Architect")
        sql_prompt = f"""
        You are a DuckDB expert. Given the schema: {schema}, 
        write a SQL query for: {query}. 
        - Table name is 'spend'.
        - Use SUM(), AVG(), etc. for aggregation.
        - Return ONLY the SQL query code, no text.
        """
        
        try:
            sql_raw = model.generate_content(sql_prompt).text.strip().replace('```sql', '').replace('```', '')
            results = con.execute(sql_raw).df()

            with st.chat_message("assistant"):
                st.subheader("📊 Query Results")
                st.dataframe(results)

                # STEP B: Strategic Insight (The "CPO")
                insight_prompt = f"""
                Analyze this data result: {results.to_string()}
                Based on the user's question: '{query}', provide:
                1. Strategic Insight: What does this mean for the business?
                2. Actionable Recommendation: What specific next step should we take?
                Focus on savings and compliance.
                """
                insight = model.generate_content(insight_prompt).text
                st.markdown("---")
                st.markdown(f"### 💡 Strategic Recommendation\n{insight}")
                
        except Exception as e:
            st.error(f"Execution Error: {e}. Try rephrasing your question.")
else:
    st.info("Please upload a spend CSV in the sidebar to begin.")