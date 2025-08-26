import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Government M&E Dashboard",
    layout="wide"
)

# --- HEADER ---
st.markdown(
    """
    <div style="background-color:#0A5275;padding:15px;border-radius:8px;">
        <h2 style="color:white;text-align:center;">Government Monitoring & Evaluation Dashboard</h2>
        <p style="color:white;text-align:center;">Monitoring & Evaluation Data Analysis Platform</p>
    </div>
    """,
    unsafe_allow_html=True
)

# --- SIDEBAR UPLOAD ---
st.sidebar.header("Upload Dataset")
uploaded_file = st.sidebar.file_uploader(
    "Upload Excel or CSV file",
    type=["xlsx", "xls", "xlsm", "xlsb", "ods", "csv"]
)

# --- OPENROUTER API KEY ---
api_key = st.sidebar.text_input(
    "Enter your OpenRouter API Key", type="password", value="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"
)
# --- CLIENT THEMATIC QUESTIONS ---
st.sidebar.header("Thematic Questions")
default_questions = [
    "Summarize this row",
    "Identify any patterns or trends",
    "Highlight any outliers or unusual data",
    "Provide recommendations based on this row"
]
questions = st.sidebar.text_area(
    "Enter thematic questions (one per line)", 
    value="\n".join(default_questions)
).split("\n")

# --- FUNCTION TO CALL OPENROUTER ---
def ask_openrouter(question, row_data, api_key):
    url = "https://openrouter.ai/api/v1/chat/completions"
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": "You are a data analysis assistant."},
            {"role": "user", "content": f"Row data:\n{row_data}\nQuestion: {question}"}
        ],
        "temperature": 0
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    try:
        r = requests.post(url, json=payload, headers=headers, timeout=30)
        if r.status_code == 200:
            return r.json()["choices"][0]["message"]["content"]
        else:
            return f"API Error: {r.status_code}"
    except Exception as e:
        return f"Exception: {str(e)}"

# --- PROCESS ROWS IN PARALLEL ---
def analyze_column(df, column, questions, api_key):
    results = {}
    total_tasks = len(df) * len(questions)
    progress_bar = st.progress(0)
    task_count = 0

    for q_idx, question in enumerate(questions, 1):
        answers = [None] * len(df)
        # Use ThreadPoolExecutor to call API in parallel
        with ThreadPoolExecutor(max_workers=8) as executor:
            future_to_idx = {
                executor.submit(ask_openrouter, question, str(df.iloc[i][column]), api_key): i
                for i in range(len(df))
            }
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                answers[idx] = future.result()
                task_count += 1
                progress_bar.progress(int(task_count / total_tasks * 100))
        col_name = f"{column} - {question}"
        results[col_name] = answers
    return results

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

    column = st.selectbox("Select a column for analysis", df.columns)

    if column and st.button("Generate Thematic Analysis") and api_key:
        st.info("Processing rows in parallel... Please wait.")
        results = analyze_column(df, column, questions, api_key)

        for col, ans in results.items():
            df[col] = ans

        st.markdown("### Enriched Data")
        st.dataframe(df.head(), use_container_width=True)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download Enriched Dataset",
            data=csv,
            file_name=f"enriched_{file_name}",
            mime="text/csv"
        )

    # Visualization
    if pd.api.types.is_numeric_dtype(df[column]):
        st.markdown("### Column Distribution")
        fig, ax = plt.subplots()
        df[column].plot(kind="hist", bins=20, ax=ax, color="#0A5275", alpha=0.8)
        ax.set_title(f"{column} Distribution")
        ax.set_xlabel(column)
        st.pyplot(fig)

# --- FOOTER ---
st.markdown(
    """
    <hr>
    <div style="text-align:center;color:grey;">
        <p>© 2025 Government Monitoring & Evaluation Unit</p>
    </div>
    """,
    unsafe_allow_html=True
)
