import streamlit as st
import pandas as pd
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import plotly.express as px
import plotly.graph_objects as go

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Government M&E Dashboard",
    layout="wide"
)

# --- HEADER ---
st.markdown("""
<div style="background-color:#0A5275;padding:15px;border-radius:8px;">
    <h2 style="color:white;text-align:center;">Government Monitoring & Evaluation Dashboard</h2>
    <p style="color:white;text-align:center;">Monitoring & Evaluation Data Analysis Platform</p>
</div>
""", unsafe_allow_html=True)

# --- SIDEBAR ---
st.sidebar.header("Upload Dataset")
uploaded_file = st.sidebar.file_uploader("Upload Excel or CSV file", type=["xlsx","csv"])

api_key = st.sidebar.text_input(
    "Enter your OpenRouter API Key", type="password", value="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"
)

st.sidebar.header("Thematic Analysis Question")
default_question = "Identify the main topic or theme discussed in this text"
thematic_question = st.sidebar.text_input("Question for AI", value=default_question)

# --- OPENROUTER API CALL ---
def ask_openrouter(question, row_data, api_key):
    url = "https://openrouter.ai/api/v1/chat/completions"
    payload = {
        "model": "gpt-4o-mini",
        "messages":[
            {"role":"system","content":"You are a data analysis assistant."},
            {"role":"user","content":f"{row_data}\nQuestion: {question}"}
        ],
        "temperature":0
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    try:
        r = requests.post(url,json=payload,headers=headers,timeout=30)
        if r.status_code == 200:
            return r.json()["choices"][0]["message"]["content"]
        else:
            return f"API Error: {r.status_code}"
    except Exception as e:
        return f"Exception: {str(e)}"

# --- ANALYZE COLUMN PARALLEL ---
def analyze_column(df, column, question, api_key):
    results = [None]*len(df)
    with ThreadPoolExecutor(max_workers=8) as executor:
        future_to_idx = {executor.submit(ask_openrouter, question, str(df.iloc[i][column]), api_key): i for i in range(len(df))}
        for future in as_completed(future_to_idx):
            idx = future_to_idx[future]
            results[idx] = future.result()
    return results

# --- GENERAL SUMMARY ---
def summarize_text(df, column, api_key):
    all_text = "\n".join(df[column].astype(str).tolist())
    summary_question = "Provide a concise general summary of the following text data, highlighting main topics mentioned."
    return ask_openrouter(summary_question, all_text, api_key)

# --- MAIN APP ---
if uploaded_file:
    file_name = uploaded_file.name.lower()
    if file_name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file, engine="openpyxl")

    st.success(f"File uploaded: {file_name}")
    st.markdown("### Data Preview")
    st.dataframe(df.head(), use_container_width=True)

    # Select columns
    column = st.selectbox("Select the text column to analyze", df.columns)
    date_column = st.selectbox("Select date column (optional)", [None]+list(df.columns))
    link_column = st.selectbox("Select link column (optional)", [None]+list(df.columns))

    if column and st.button("Generate Thematic Table & Summary") and api_key:
        st.info("Processing rows... this may take a few minutes.")
        topics = analyze_column(df, column, thematic_question, api_key)

        # Build the result table
        result_df = pd.DataFrame({
            "Date": df[date_column] if date_column else "N/A",
            "Topic": topics,
            "Link": df[link_column] if link_column else "N/A"
        })

        # Make links clickable
        if link_column:
            result_df["Link"] = result_df["Link"].apply(lambda x: f'<a href="{x}" target="_blank">{x}</a>')

        st.markdown("### Thematic Summary Table")
        st.write(result_df.to_html(escape=False, index=False), unsafe_allow_html=True)

        csv = result_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download Thematic Table",
            data=csv,
            file_name=f"thematic_{file_name}",
            mime="text/csv"
        )

        # --- GENERAL SUMMARY ---
        st.markdown("### General Summary of All Text Rows")
        summary = summarize_text(df, column, api_key)
        st.info(summary)

        # --- INTERACTIVE TOPIC COUNT CHART ---
        topic_counts = result_df['Topic'].value_counts().reset_index()
        topic_counts.columns = ['Topic', 'Count']

        fig = px.bar(
            topic_counts,
            x='Topic',
            y='Count',
            hover_data=['Topic','Count'],
            title='Frequency of Topics Discussed',
            text='Count'
        )
        st.plotly_chart(fig, use_container_width=True)

# --- FOOTER ---
st.markdown("""
<hr>
<div style="text-align:center;color:grey;">
    <p>© 2025 Government Monitoring & Evaluation Unit</p>
</div>
""", unsafe_allow_html=True)
