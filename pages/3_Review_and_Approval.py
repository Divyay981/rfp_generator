import streamlit as st
import re
import os
from datetime import datetime
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from backend.openai_client import chat_with_rfp_assistant
from backend.vector_store import fetch_from_vector_db

st.set_page_config(page_title="📝 Step 3: Review RFP", layout="wide")
st.title("📝 Step 3: Review & Approve RFP")

# Fetch data
uploads = fetch_from_vector_db(namespace="rfp-uploads", top_k=100)  # get all
chat = fetch_from_vector_db(namespace="rfp-chat", top_k=1)

if not uploads or not chat:
    st.warning("⚠️ Missing Step 1 or Step 2 data. Complete both first.")
    st.stop()

form_text = "\n".join([u['content'] for u in uploads if "content" in u])
chat_text = chat[0]['content']

# Company name from Step 1
company_name = st.session_state.get("company_name", "Unknown Company")

# Clean sections and extract
def clean_gpt_sections(raw_text):
    sections = re.split(r'(?=^##?\s*\d+\.\s+)', raw_text, flags=re.M)
    rfp_sections = {}
    for section in sections:
        match = re.match(r'^##?\s*(\d+\.\s+.+)', section.strip())
        if match:
            title = match.group(1).strip()
            body = section.replace(match.group(0), "").strip()
            rfp_sections[title] = body
    return rfp_sections

if "rfp_sections" not in st.session_state:
    with st.spinner("Generating draft RFP..."):
        final_prompt = (
            "You are a professional RFP writer.\n\n"
            f"Organisation Name: {company_name}\n\n"
            "Company Info & Uploaded Data:\n"
            + form_text + "\n\n"
            "Conversation:\n"
            + chat_text + "\n\n"
            "Using the above information, generate a detailed, self-explanatory Request for Proposal (RFP). "
            "The format MUST strictly follow this structure:\n\n"
            "📑 Generalized RFP Structure\n\n"
            "PART 1 – INTRODUCTION\n"
            "   1.1 Invitation to Proponents (Paragraph)\n"
            "   1.2 Organization Background (Paragraph)\n"
            "   1.3 Contact Information (Table: Contact Person | Title | Email | Phone)\n"
            "   1.4 Type of Contract (Paragraph)\n"
            "   1.5 Contract Terms & Duration (Paragraph)\n"
            "   1.6 No Guarantee of Volume/Exclusivity (Paragraph)\n"
            "   1.7 Legal/Trade Compliance (Paragraph)\n\n"
            "PART 2 – SCOPE OF WORK / DELIVERABLES\n"
            "   2.1 Description of Deliverables (Paragraph)\n"
            "   2.2 Project Objectives & Goals (Bullets)\n"
            "   2.3 Functional & Technical Requirements (Table)\n"
            "   2.4 Project Budget (Paragraph)\n"
            "   2.5 Project Schedule (Table)\n"
            "   2.6 Material Disclosures (Paragraph)\n"
            "   2.7 Risk & Assumptions (Paragraph)\n\n"
            "PART 3 – PROPOSAL SUBMISSION INSTRUCTIONS\n"
            "   3.1 General Instructions (Paragraph)\n"
            "   3.2 Timetable (Table)\n"
            "   3.3 Submission Format (Bullets)\n"
            "   3.4 File Requirements (Paragraph)\n"
            "   3.5 Withdrawing / Amending Proposals (Paragraph)\n"
            "   3.6 Alternate Proposals (Paragraph)\n\n"
            "PART 4 – EVALUATION OF PROPOSALS\n"
            "   4.1 Stages of Evaluation (Paragraph)\n"
            "   4.2 Stage I – Mandatory Requirements (Checklist/Table)\n"
            "   4.3 Stage II – Rated Criteria (Table)\n"
            "   4.4 Stage III – Pricing (Table)\n"
            "   4.5 Cumulative Score & Selection (Paragraph)\n"
            "   4.6 Tie-Break Rules (Paragraph)\n\n"
            "PART 5 – TERMS AND CONDITIONS\n"
            "   5.1 General Instructions (Paragraph)\n"
            "   5.2 Communication Protocol (Paragraph)\n"
            "   5.3 Confidentiality (Paragraph)\n"
            "   5.4 Non-Binding Nature of RFP (Paragraph)\n"
            "   5.5 Governing Law (Paragraph)\n"
            "   5.6 Liability & Indemnification (Paragraph)\n"
            "   5.7 Cancellation & Disqualification (Paragraph)\n\n"
            "APPENDICES\n"
            "   Appendix A – Draft Agreement (Form)\n"
            "   Appendix B – Submission Form (Form)\n"
            "   Appendix C – Rate Bid Form (Table)\n"
            "   Appendix D – Reference Form (Table)\n"
            "   Appendix E – Technical Questionnaire (Excel/Table)\n"
            "   Appendix F – Proponent’s Checklist (Table)\n\n"
            "Rules:\n"
            f"- Always mention my organisation name as {company_name}\n"
            "- Use full paragraphs unless explicitly told to use table/bullets\n"
            "- Follow numbering strictly (1.1, 2.3, etc.)\n"
            "- Maintain formal government RFP tone"
        )

        draft_rfp = chat_with_rfp_assistant([{"role": "user", "content": final_prompt}])
        st.session_state.rfp_sections = clean_gpt_sections(draft_rfp)
        st.session_state.section_approvals = {k: None for k in st.session_state.rfp_sections}
        st.session_state.edit_prompt = {k: "" for k in st.session_state.rfp_sections}
        st.session_state.show_edit_prompt = {k: False for k in st.session_state.rfp_sections}

# Section viewer + editor
for title, content in st.session_state.rfp_sections.items():
    with st.expander(f"📄 {title}", expanded=True):
        st.markdown(f"### {title}")
        st.markdown(content)

        col1, col2 = st.columns([1, 1])
        approve_key = f"approve_{title}"
        disapprove_key = f"disapprove_{title}"

        with col1:
            if st.button(f"✅ Approve '{title}'", key=approve_key):
                st.session_state.section_approvals[title] = True
                st.session_state.show_edit_prompt[title] = False
                st.success("✅ Approved")

        with col2:
            if st.button(f"❌ Disapprove '{title}'", key=disapprove_key):
                st.session_state.section_approvals[title] = False
                st.session_state.show_edit_prompt[title] = True
                st.warning("❌ Disapproved")

            # 👇 Add this block so approvals persist visually
            if st.session_state.section_approvals[title] is True:
                st.success("✅ Approved")
            elif st.session_state.section_approvals[title] is False:
                st.warning("❌ Disapproved")

        if st.session_state.show_edit_prompt[title]:
            prompt_text = st.text_area(
                f"✍️ Edit instructions for '{title}':",
                value=st.session_state.edit_prompt[title],
                key=f"edit_input_{title}"
            )
            st.session_state.edit_prompt[title] = prompt_text

            if st.button(f"♻️ Regenerate '{title}'", key=f"regen_{title}"):
                if prompt_text.strip():
                    regen_prompt = (
                        f"You are rewriting ONLY the RFP section titled '{title}'.\n\n"
                        f"Original {title} Section:\n{content}\n\n"
                        f"Rewrite Instructions:\n{prompt_text}\n\n"
                        f"Strict Rules:\n"
                        f"- Only write the '{title}' section, nothing else.\n"
                        f"- Maintain the section heading.\n"
                        f"- Write in formal government proposal style."
                    )
                    with st.spinner(f"Regenerating '{title}'..."):
                        updated_section = chat_with_rfp_assistant([{"role": "user", "content": regen_prompt}])
                    st.session_state.rfp_sections[title] = updated_section.strip()
                    st.session_state.section_approvals[title] = None
                    st.session_state.edit_prompt[title] = ""
                    st.session_state.show_edit_prompt[title] = False
                    st.success(f"✅ '{title}' updated.")

st.divider()

# -------------------
# ✅ New Review Flow
# -------------------
all_approved = all(v is True for v in st.session_state.section_approvals.values())

if all_approved:
    if "review_submitted" not in st.session_state:
        st.session_state.review_submitted = False
    if "rfp_final_approved" not in st.session_state:
        st.session_state.rfp_final_approved = False

    if not st.session_state.review_submitted:
        if st.button("🚀 Submit for Review"):
            st.session_state.review_submitted = True
            st.success("✅ Submitted for review. Please take final action below.")

    if st.session_state.review_submitted:
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("✅ Approve RFP"):
                st.session_state.rfp_final_approved = True
                st.success("🎉 RFP Approved Successfully!")

        with col2:
            if st.button("📢 Publish"):
                st.info("📌 Publish clicked (no action taken).")

st.divider()

# DOCX Export Function
def generate_docx(sections):
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    import re
    import os

    # Use custom template if available
    if "template_path" in st.session_state:
        template_path = st.session_state["template_path"]
    else:
        template_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "templates", "Final_RFP_Template.docx"))

    if not os.path.exists(template_path):
        st.error("❌ Template file not found.")
        st.stop()

    final_doc = Document(template_path)

    # --- Keep only the first page ---
    first_page_elements = []
    for element in final_doc.element.body:
        first_page_elements.append(element)
        if element.tag.endswith("sectPr"):  # first section break
            break

    for element in list(final_doc.element.body):
        final_doc.element.body.remove(element)

    for element in first_page_elements:
        final_doc.element.body.append(element)

    # --- Insert TOC ---
    toc_paragraph = final_doc.add_paragraph()
    run = toc_paragraph.add_run()
    fldChar = OxmlElement('w:fldChar')
    fldChar.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.text = 'TOC \\o "1-3" \\h \\z \\u'
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    run._r.extend([fldChar, instrText, fldChar2, fldChar3])
    final_doc.add_page_break()

    # --- Add RFP sections (with proper table parsing) ---
    for title, content in sections.items():
        final_doc.add_heading(title, level=1)

        lines = content.strip().split("\n")
        buffer_lines = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Detect potential table rows (markdown style or tab-separated)
            if re.match(r'^(\|.+\|)$', line) or ("\t" in line):
                buffer_lines.append(line)
                continue

            # Flush any buffered table rows
            if buffer_lines:
                rows = []
                for row in buffer_lines:
                    delimiter = "|" if "|" in row else "\t"
                    cells = [c.strip() for c in row.strip().strip("|").split(delimiter)]
                    if all(re.match(r"^-+$", c) for c in cells):
                        continue
                    rows.append(cells)

                if rows:
                    num_cols = max(len(r) for r in rows)
                    table = final_doc.add_table(rows=1, cols=num_cols)
                    try:
                        table.style = "Table Grid"
                    except KeyError:
                        table.style = "Normal Table"
                    table.alignment = WD_TABLE_ALIGNMENT.CENTER

                    # Header row
                    for i in range(num_cols):
                        table.rows[0].cells[i].text = rows[0][i] if i < len(rows[0]) else ""

                    # Data rows
                    for r in rows[1:]:
                        row_cells = table.add_row().cells
                        for i in range(num_cols):
                            row_cells[i].text = r[i] if i < len(r) else ""

                buffer_lines = []
                continue

            # Normal text (clean markdown)
            clean_line = re.sub(r"(\*\*|__)(.*?)\1", r"\2", line)
            clean_line = re.sub(r"[*_](.*?)\1", r"\1", clean_line)
            clean_line = re.sub(r"^[-*•]\s+", "", clean_line)

            final_doc.add_paragraph(clean_line)

        # Any leftover table at end
        if buffer_lines:
            rows = []
            for row in buffer_lines:
                delimiter = "|" if "|" in row else "\t"
                cells = [c.strip() for c in row.strip().strip("|").split(delimiter)]
                if all(re.match(r"^-+$", c) for c in cells):
                    continue
                rows.append(cells)

            if rows:
                num_cols = max(len(r) for r in rows)
                table = final_doc.add_table(rows=1, cols=num_cols)
                table.style = "Table Grid"
                table.alignment = WD_TABLE_ALIGNMENT.CENTER

                for i in range(num_cols):
                    table.rows[0].cells[i].text = rows[0][i] if i < len(rows[0]) else ""

                for r in rows[1:]:
                    row_cells = table.add_row().cells
                    for i in range(num_cols):
                        row_cells[i].text = r[i] if i < len(r) else ""

    return final_doc


# UI button for exporting
if st.button("📄 Download DOCX"):
    doc = generate_docx(st.session_state.rfp_sections)
    path = f"output/RFP_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
    os.makedirs("output", exist_ok=True)
    doc.save(path)
    with open(path, "rb") as f:
        st.download_button("📥 Download DOCX", f, file_name="Final_RFP.docx")
