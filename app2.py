import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import requests
import time

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Government M&E Dashboard",
    page_icon="📊",
    layout="wide"
)

# --- HEADER ---
st.markdown(
    """
    <div style="background-color:#0A5275;padding:15px;border-radius:8px;">
        <h2 style="color:white;text-align:center;">📊 Government Monitoring & Evaluation Dashboard</h2>
        <p style="color:white;text-align:center;">Official Data Analysis & Insights Platform (Powered by OpenRouter AI)</p>
    </div>
    """,
    unsafe_allow_html=True
)

st.write("")

# --- SIDEBAR UPLOAD ---
st.sidebar.header("⚙️ Upload Dataset")
uploaded_file = st.sidebar.file_uploader(
    "Upload Excel or CSV file",
    type=["xlsx", "xls", "xlsm", "xlsb", "ods", "csv"]
)

# --- OPENROUTER API KEY ---
openrouter_api_key = st.sidebar.text_input(
    "Enter your OpenRouter API Key", type="password", value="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"
)

# --- FUNCTION TO CALL OPENROUTER ---
def ask_openrouter(question, data, api_key):
    url = "https://openrouter.ai/api/v1/chat/completions"
    payload = {
        "model": "gpt-4o-mini",  # OpenRouter model
        "messages": [
            {"role": "system", "content": "You are an AI assistant helping with Monitoring & Evaluation data analysis."},
            {"role": "user", "content": f"Here is some data:\n{data}\n\nQuestion: {question}"}
        ],
        "temperature": 0
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    try:
        r = requests.post(url, json=payload, headers=headers)
        if r.status_code == 200:
            return r.json()["choices"][0]["message"]["content"]
        else:
            return f"❌ API Error: {r.status_code} {r.text}"
    except Exception as e:
        return f"❌ Exception: {e}"

# --- MAIN APP ---
if uploaded_file:
    file_name = uploaded_file.name.lower()
    if file_name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file, engine="openpyxl")

    st.success(f"✅ File uploaded successfully: {file_name}")

    # Data preview
    st.markdown("### 📂 Data Preview")
    st.dataframe(df.head(), use_container_width=True)

    # Select column
    column = st.selectbox("🔎 Select a column for analysis", df.columns)

    if column:
        st.markdown(f"### 📑 Selected Column: **{column}**")
        st.dataframe(df[[column]].head(10), use_container_width=True)

        # Ask AI
        st.markdown("### 💬 Ask AI about this column")
        user_q = st.text_input("Type your question here")

        if st.button("Generate AI Insights") and user_q:
            if not openrouter_api_key:
                st.error("⚠️ Please enter your OpenRouter API Key to generate insights.")
            else:
                column_text = df[column].dropna().astype(str).tolist()
                sample_data = "\n".join(column_text[:200])

                # Progress bar
                progress_text = st.empty()
                progress_bar = st.progress(0)
                for i in range(1, 6):
                    progress_text.text(f"Generating AI Insights... {i*20}%")
                    progress_bar.progress(i*20)
                    time.sleep(0.3)

                ai_response = ask_openrouter(user_q, sample_data, openrouter_api_key)
                st.markdown("### 🤖 AI Insights")
                st.info(ai_response)

                progress_text.text("✅ AI Insights Generated")
                progress_bar.progress(100)

        # Visualization
        if pd.api.types.is_numeric_dtype(df[column]):
            st.markdown("### 📈 Quick Visualization")
            fig, ax = plt.subplots()
            df[column].plot(kind="hist", bins=20, ax=ax, color="#0A5275", alpha=0.8)
            ax.set_title(f"Distribution of {column}", fontsize=12)
            ax.set_xlabel(column)
            st.pyplot(fig)

# --- FOOTER ---
st.markdown(
    """
    <hr>
    <div style="text-align:center;color:grey;">
        <p>© 2025 Government Monitoring & Evaluation Unit • Powered by OpenRouter AI</p>
    </div>
    """,
    unsafe_allow_html=True
)
