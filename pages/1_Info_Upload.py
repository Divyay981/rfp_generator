import streamlit as st
from backend.vector_store import save_to_vector_db
from backend.parser_utils import extract_text_from_docx
import os

st.set_page_config(page_title="📤 Step 1: Upload Info", layout="wide")
st.title("📤 Step 1: Company Info & Template")

# Input: Company name and logo
company_name = st.text_input("🏢 Company Name")

# Security compliance info
security_compliance = st.text_area("🔐 Security Compliance Description")

# ⚡ Allow any file type for security compliance
compliance_docs = st.file_uploader("📎 Upload Security Documents (Any Format)", type=None)

# Template selection
template_choice = st.selectbox(
    "🧾 Choose a Template",
    [
        "Default: Home Charger",
        "IT/Software Procurement",
        "Infrastructure Projects",
        "Consulting Services",
        "Facility Management",
        "Upload Custom Template"
    ]
)

custom_template_text = ""
if template_choice == "Upload Custom Template":
    # ✅ Restrict only template upload to DOCX
    uploaded_template = st.file_uploader("📤 Upload Custom Template (DOCX Only)", type=["docx"])
    if uploaded_template:
        os.makedirs("templates", exist_ok=True)
        template_path = os.path.join("templates", uploaded_template.name)

        # Save file inside templates/ folder
        with open(template_path, "wb") as f:
            f.write(uploaded_template.read())

        # Store path & extracted text for Step 3
        st.session_state["template_path"] = template_path
        custom_template_text = extract_text_from_docx(template_path)
        st.session_state["custom_template_text"] = custom_template_text

# Confidentiality level
confidentiality = st.selectbox("🔒 Confidentiality Level", ["Confidential", "Internal Use", "Public"])

# Save Button
if st.button("💾 Save & Continue"):
    # Save summary info
    info_data = (
        f"Company Name: {company_name}\n"
        f"Confidentiality: {confidentiality}\n"
        f"Security Compliance (Text): {security_compliance}\n"
        f"Template: {template_choice}\n"
    )
    save_to_vector_db("rfp-uploads", info_data, metadata={"source": "company-info"})

    # Save company name separately for later use (Step 3)
    st.session_state["company_name"] = company_name
    st.session_state["confidentiality"] = confidentiality

    # Save Security Compliance Text
    if security_compliance.strip():
        save_to_vector_db("rfp-uploads", security_compliance, metadata={"source": "security-desc"})

    # Save Security Compliance File (any format)
    if compliance_docs:
        os.makedirs("uploads", exist_ok=True)
        doc_path = os.path.join("uploads", compliance_docs.name)
        with open(doc_path, "wb") as f:
            f.write(compliance_docs.read())

        # Only extract text if it's a DOCX, otherwise skip
        if compliance_docs.name.lower().endswith(".docx"):
            extracted_text = extract_text_from_docx(doc_path)
            if extracted_text.strip():
                save_to_vector_db("rfp-uploads", extracted_text, metadata={"source": "security-doc"})

    # Save Custom Template if uploaded
    if custom_template_text:
        save_to_vector_db("rfp-uploads", custom_template_text, metadata={"source": "custom-template"})

    st.success("✅ Info saved! Please proceed to **Step 2: Chat**.")
