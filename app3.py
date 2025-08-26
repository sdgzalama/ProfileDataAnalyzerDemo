import streamlit as st
import pandas as pd
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import plotly.express as px

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="HAMASA M&E Dashboard",
    layout="wide"
)

# --- HEADER ---
st.markdown("""
<div style="background-color:#0A5275;padding:15px;border-radius:8px;">
    <h2 style="color:white;text-align:center;">HAMASA PROFILE DATA MONITORING</h2>
    <p style="color:white;text-align:center;">Monitoring & Evaluation Data Analysis Platform</p>
</div>
""", unsafe_allow_html=True)

# --- SIDEBAR STYLING ---
st.markdown("""
<style>
/* Sidebar background */
[data-testid="stSidebar"] {
    background-color: #F0F2F6;
    padding: 15px;
}

/* Sidebar headers */
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: #0A5275;
}

/* Sidebar inputs spacing */
[data-testid="stSidebar"] .stTextInput, .stFileUploader, .stTextArea {
    margin-bottom: 15px;
}

/* Sidebar section titles */
.sidebar-section {
    font-weight: bold;
    color: #0A5275;
    margin-top: 10px;
    margin-bottom: 5px;
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)

# --- SIDEBAR ---
st.sidebar.markdown('<div class="sidebar-section">📁 Upload Dataset</div>', unsafe_allow_html=True)
uploaded_file = st.sidebar.file_uploader("Excel or CSV file", type=["xlsx","csv"])

st.sidebar.markdown('<div class="sidebar-section">🔑 OpenRouter API Key</div>', unsafe_allow_html=True)
api_key = st.sidebar.text_input(
    "Enter your OpenRouter API Key", type="password",
    value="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"
)

st.sidebar.markdown('<div class="sidebar-section">📝 Thematic Questions</div>', unsafe_allow_html=True)
default_questions = [
    "Identify the main topic of this row",
    "Classify the topic into one broad thematic category (Sport, Politics, Food, Health, etc.)",
    "Provide sentiment score (1=positive, 0=neutral, -1=negative)"
]
questions = st.sidebar.text_area(
    "Enter thematic questions (one per line)", 
    value="\n".join(default_questions),
    height=150
).split("\n")

# --- OPENROUTER API CALL ---
def ask_openrouter(question, row_data, api_key):
    url = "https://openrouter.ai/api/v1/chat/completions"
    payload = {
        "model": "gpt-4o-mini",
        "messages":[
            {"role":"system","content":"You are a data analysis assistant."},
            {"role":"user","content":f"Row data:\n{row_data}\nQuestion: {question}"}
        ],
        "temperature":0
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    try:
        r = requests.post(url,json=payload,headers=headers,timeout=30)
        if r.status_code == 200:
            return r.json()["choices"][0]["message"]["content"]
        else:
            return f"API Error: {r.status_code}"
    except Exception as e:
        return f"Exception: {str(e)}"

# --- ANALYZE COLUMN IN PARALLEL ---
def analyze_column(df, column, question, api_key):
    answers = [None]*len(df)
    with ThreadPoolExecutor(max_workers=8) as executor:
        future_to_idx = {executor.submit(ask_openrouter, question, str(df.iloc[i][column]), api_key): i for i in range(len(df))}
        for future in as_completed(future_to_idx):
            idx = future_to_idx[future]
            answers[idx] = future.result()
    return answers

# --- GENERAL SUMMARY ---
def summarize_text(df, column, api_key):
    text_all = "\n".join(df[column].astype(str).tolist())
    question = "Provide a concise general summary of all these text rows."
    return ask_openrouter(question, text_all, api_key)

# --- MAIN APP ---
if uploaded_file:
    file_name = uploaded_file.name.lower()
    if file_name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file, engine="openpyxl")

    st.success(f"File uploaded: {file_name}")
    st.markdown("### Data Preview")
    st.dataframe(df.head(), width='stretch')

    column = st.selectbox("Select text column for analysis", df.columns)
    date_column = st.selectbox("Select date column (optional)", [None]+list(df.columns))
    link_column = st.selectbox("Select link column (optional)", [None]+list(df.columns))

    if column and st.button("Generate Thematic Analysis") and api_key:
        st.info("Processing rows... this may take some time.")

        # Extract Topics
        topics = analyze_column(df, column, questions[0], api_key)
        # Extract Broad Thematic
        thematics = analyze_column(pd.DataFrame({column: topics}), column, questions[1], api_key)
        # Extract Sentiment Score
        sentiments = analyze_column(df, column, questions[2], api_key)
        sentiments = pd.to_numeric(pd.Series(sentiments), errors='coerce').fillna(0)

        # Build Thematic Summary Table
        result_df = pd.DataFrame({
            "Date": df[date_column] if date_column else "N/A",
            "Topic": topics,
            "Thematic": thematics,
            "Sentiment": sentiments,
            "Link": df[link_column] if link_column else "N/A"
        })

        # Make links clickable
        if link_column:
            result_df["Link"] = result_df["Link"].apply(lambda x: f'<a href="{x}" target="_blank">{x}</a>')

        st.markdown("### Thematic Summary Table")
        st.write(result_df.to_html(escape=False, index=False), unsafe_allow_html=True)

        csv = result_df.to_csv(index=False).encode("utf-8")
        st.download_button("Download Thematic Table", data=csv, file_name=f"thematic_{file_name}", mime="text/csv")

        # --- GENERAL SUMMARY ---
        st.markdown("### General Summary of All Text Rows")
        summary = summarize_text(df, column, api_key)
        st.info(summary)

        # --- INTERACTIVE THEMATIC CHART ---
        topic_summary = result_df.groupby("Thematic").agg(
            Count=('Thematic','count'),
            Avg_Sentiment=('Sentiment','mean')
        ).reset_index()

        def sentiment_color(val):
            if val > 0.1: return 'green'
            elif val < -0.1: return 'red'
            else: return 'gray'

        topic_summary['Color'] = topic_summary['Avg_Sentiment'].apply(sentiment_color)

        fig = px.pie(
            topic_summary,
            values='Count',
            names='Thematic',
            color='Color',
            color_discrete_map={'green':'green','red':'red','gray':'gray'},
            hover_data={'Count':True, 'Avg_Sentiment':True},
            title='Thematic Distribution with Sentiment'
        )
        st.plotly_chart(fig, width='stretch')

# --- FOOTER ---
st.markdown("""
<hr>
<div style="text-align:center;color:grey;">
    <p>© 2025 Government Monitoring & Evaluation Unit</p>
</div>
""", unsafe_allow_html=True)
