import streamlit as st
import sqlite3, json
import pandas as pd
from datetime import date
from pathlib import Path

DB = Path(__file__).with_name("diabetic_foot_assessment.db")
st.set_page_config(page_title="Diabetic Foot Assessment", page_icon="🦶", layout="centered")

SECTIONS = {
"Sociodemographic details": {
"Age (completed years)": ["Below 40 years","40–49 years","50–59 years","60–69 years","70 years and above"],
"Gender": ["Male","Female","Other"],
"Place of residence": ["Rural","Urban","Semi-urban"],
"Marital status": ["Married","Unmarried","Widowed","Divorced/separated"],
"Educational status": ["Illiterate","Primary education","Middle school","High school","Higher secondary","Graduate and above"],
"Occupation": ["Farmer/agricultural worker","Daily wage worker","Government employee","Private employee","Business","Homemaker","Retired","Unemployed","Others"],
"Monthly family income": ["Below ₹5,000","₹5,001–10,000","₹10,001–20,000","₹20,001–30,000","Above ₹30,000"],
"Type of family": ["Nuclear family","Joint family","Three generation family"]
},
"Clinical and diabetes-related details": {
"Duration of diabetes mellitus": ["Less than 5 years","5–10 years","11–15 years","More than 15 years"],
"Family history of diabetes": ["Yes","No","Don't know"],
"Treatment currently received": ["Oral antidiabetic drugs","Insulin","Both insulin and oral drugs","Diet and exercise alone"],
"History of hypertension": ["Yes","No"],
"History of smoking": ["Current smoker","Former smoker","Never smoked"],
"History of alcohol consumption": ["Current user","Former user","Never consumed"]
},
"Peripheral neuropathy (nerve damage)": {
"Numbness or loss of sensation in feet": ["Yes","No","Sometimes"],
"Burning sensation in feet": ["Always","Sometimes","Never"],
"Pain in feet or legs while walking or standing": ["Yes","No","Sometimes"],
"Can feel cotton ball touch on bottom of feet": ["Yes, clearly","Yes, but reduced","No","Not sure"],
"Foot injury or wound without noticing it": ["Yes","No","Not sure"],
"Most recent fasting blood glucose": ["Below 100 mg/dL","100–125 mg/dL","126–180 mg/dL","Above 180 mg/dL","Do not know"],
"HbA1c test in last 6 months": ["Yes","No","Do not remember"],
"Most recent HbA1c value": ["Below 7%","7–8%","Above 8%","Do not know"],
"Take diabetes medicines regularly": ["Always","Sometimes miss doses","Frequently miss doses","Not taking medication"],
"How often monitor blood glucose": ["Daily","Weekly","Monthly","Only when symptoms occur","Never"]
},
"Peripheral arterial disease (poor blood circulation)": {
"Calf or leg pain while walking that improves with rest": ["Yes","No","Sometimes"],
"Feet unusually cold compared with rest of body": ["Yes","No","Sometimes"],
"Change in colour of feet": ["Darkening","Bluish discoloration","Pale appearance","No change"],
"Foot wound that took a long time to heal": ["Yes","No","Previously had"],
"Reduced hair growth over feet or toes": ["Yes","No","Not sure"]
},
"Foot-care practices": {
"How often examine feet for cuts, blisters or wounds": ["Daily","Weekly","Occasionally","Never"],
"Do you walk barefoot": ["Always","Sometimes","Never"],
"Usual type of footwear": ["Properly fitting footwear","Tight footwear","Slippers","Usually barefoot"],
"How do you clean your feet": ["Wash and dry regularly, including between toes","Wash but do not dry between toes","Occasionally wash","Rarely wash"],
"How do you cut toenails": ["Straight across","Curved at the corners","Very short","Other / Not sure"],
"What do you do when you notice a foot wound": ["Consult a doctor immediately","Apply home remedies","Buy medication from a pharmacy","Ignore it"]
},
"Other risk factors / clinical history": {
"Ever diagnosed with high blood pressure": ["Yes","No","Not sure"],
"Currently smoke or use tobacco": ["Yes","No","Former user"],
"Have a foot or toe deformity": ["Yes","No","Not sure"],
"Ever undergone toe or leg amputation": ["Yes","No"],
"Previously had a diabetic foot ulcer": ["Yes","No"]
},
"Clinical examination": {
"10-g monofilament test": ["Normal sensation","Reduced/absent sensation","Not done"],
"Foot pulses (dorsalis pedis / posterior tibial)": ["Palpable","Reduced/absent","Not assessed"],
"Foot ulcer status": ["Present","Absent"]
}
}

def init():
    with sqlite3.connect(DB) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS assessments (
        id INTEGER PRIMARY KEY AUTOINCREMENT, participant_code TEXT,
        assessment_date TEXT, height_cm REAL, weight_kg REAL, bmi REAL,
        latest_hba1c REAL, additional_findings TEXT, responses TEXT)""")
        c.commit()

def save(code, day, height, weight, hba1c, notes, answers):
    bmi = round(weight / ((height/100)**2), 1) if height > 0 and weight > 0 else None
    with sqlite3.connect(DB) as c:
        cur = c.execute("""INSERT INTO assessments
        (participant_code, assessment_date, height_cm, weight_kg, bmi,
         latest_hba1c, additional_findings, responses)
        VALUES (?,?,?,?,?,?,?,?)""",
        (code, str(day), height, weight, bmi, hba1c or None, notes, json.dumps(answers, ensure_ascii=False)))
        c.commit()
        return cur.lastrowid

init()
st.title("🦶 Diabetic Foot Assessment")
st.caption("Digital version of the supplied research questionnaire")

menu = st.sidebar.radio("Menu", ["New questionnaire", "View / export records", "About"])
if menu == "New questionnaire":
    st.header("Participant information")
    with st.form("questionnaire"):
        code = st.text_input("Participant name or study code *")
        day = st.date_input("Assessment date", date.today())
        height = st.number_input("Height (cm)", min_value=0.0, max_value=250.0, step=0.1)
        weight = st.number_input("Weight (kg)", min_value=0.0, max_value=400.0, step=0.1)
        bmi = weight / ((height/100)**2) if height > 0 and weight > 0 else 0
        st.metric("BMI (kg/m²)", f"{bmi:.1f}" if bmi else "Enter height and weight")
        hba1c = st.number_input("Latest HbA1c from report (%)", min_value=0.0, max_value=30.0, step=0.1)
        answers = {}
        for section, questions in SECTIONS.items():
            st.subheader(section)
            for question, choices in questions.items():
                answers[question] = st.radio(question, choices, key=section+question)
        notes = st.text_area("Additional findings / clinical notes")
        consent = st.checkbox("I confirm participant consent and authorization have been obtained.")
        submit = st.form_submit_button("Save assessment", type="primary", use_container_width=True)
    if submit:
        if not code.strip():
            st.error("Enter a participant name or study code.")
        elif not consent:
            st.error("Confirm consent/authorization before saving.")
        else:
            rid = save(code.strip(), day, height, weight, hba1c, notes, answers)
            st.success(f"Assessment saved. Record ID: {rid}")

elif menu == "View / export records":
    st.header("Saved assessments")
    term = st.text_input("Search participant code or record ID")
    with sqlite3.connect(DB) as c:
        if term.strip():
            df = pd.read_sql_query(
                "SELECT * FROM assessments WHERE participant_code LIKE ? OR CAST(id AS TEXT) LIKE ? ORDER BY id DESC",
                c, params=(f"%{term}%", f"%{term}%"))
        else:
            df = pd.read_sql_query("SELECT * FROM assessments ORDER BY id DESC", c)
    st.write(f"Records found: {len(df)}")
    if not df.empty:
        view = df.drop(columns=["responses"])
        st.dataframe(view, use_container_width=True, hide_index=True)
        rid = st.number_input("Record ID to view questionnaire answers", min_value=1, step=1)
        chosen = df[df.id == rid]
        if not chosen.empty:
            answers = json.loads(chosen.iloc[0]["responses"])
            for q, a in answers.items():
                st.write(f"**{q}:** {a}")
            st.write("**Additional findings:**", chosen.iloc[0]["additional_findings"])
        # Expand response JSON into separate CSV columns for research analysis.
        expanded = []
        for _, row in df.iterrows():
            item = row.drop(labels=["responses"]).to_dict()
            item.update(json.loads(row["responses"]))
            expanded.append(item)
        export_df = pd.DataFrame(expanded)
        st.download_button("Download all responses as CSV",
            export_df.to_csv(index=False).encode("utf-8-sig"),
            "diabetic_foot_research_data.csv", "text/csv")
    else:
        st.info("No saved assessments yet.")

else:
    st.header("About & safety")
    st.markdown("""
    This app digitizes the uploaded questionnaire, including demographics, diabetes history,
    neuropathy, peripheral arterial disease, foot-care practices, risk factors and clinical examination.
    Height and weight are used to calculate BMI automatically.

    **Important:** This is a research data-entry prototype, not a diagnostic or treatment tool.
    Use participant codes where possible. Obtain informed consent and follow institutional ethics
    approval. The database is local and unencrypted; the app has no login, role permissions,
    audit log or secure cloud backup. Do not collect identifiable real patient data using this
    prototype or upload sensitive data to a public GitHub repository or unsecured hosting.
    Arrange approved secure storage and privacy/security review before real-world use.
    """)
