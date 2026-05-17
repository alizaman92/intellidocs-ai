import streamlit as st
from groq import Groq
import pdfplumber
import io
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import re
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch

# CONFIG
st.set_page_config(
    page_title="IntelliDocs AI Pro",
    page_icon="🧠",
    layout="wide"
)

# THEME
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
* { font-family: 'Inter', sans-serif; }

[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #f0f4ff 0%, #faf5ff 50%, #f0fdf4 100%);
    color: #1e293b;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1e1b4b 0%, #312e81 100%);
}
[data-testid="stSidebar"] * { color: #c7d2fe !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { color: #ffffff !important; }

.metric-card {
    background: white;
    border: 1px solid #e2e8f0;
    border-radius: 16px;
    padding: 18px 20px;
    margin: 6px 0;
    box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    transition: transform 0.2s;
}
.metric-card:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(0,0,0,0.1); }
.metric-card .label { font-size: 11px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.08em; font-weight: 600; }
.metric-card .value { font-size: 20px; font-weight: 700; color: #1e293b; margin-top: 6px; }

.section-header {
    font-size: 12px; font-weight: 700; color: #6366f1;
    text-transform: uppercase; letter-spacing: 0.12em;
    border-bottom: 2px solid #e0e7ff;
    padding-bottom: 8px; margin: 24px 0 14px 0;
}

.entity-badge {
    display: inline-block; padding: 4px 12px;
    border-radius: 20px; font-size: 12px; font-weight: 500; margin: 3px;
}
.entity-person { background: #dbeafe; color: #1e40af; }
.entity-org    { background: #dcfce7; color: #15803d; }
.entity-date   { background: #fef3c7; color: #92400e; }
.entity-money  { background: #fce7f3; color: #9d174d; }

.risk-low    { color: #16a34a; font-weight: 700; font-size: 18px; }
.risk-medium { color: #d97706; font-weight: 700; font-size: 18px; }
.risk-high   { color: #dc2626; font-weight: 700; font-size: 18px; }

.chat-user {
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
    color: white; padding: 12px 18px;
    border-radius: 18px 18px 4px 18px; margin: 8px 0; font-size: 14px;
}
.chat-ai {
    background: white; border: 1px solid #e2e8f0;
    padding: 12px 18px; border-radius: 18px 18px 18px 4px;
    margin: 8px 0; font-size: 14px; color: #334155;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05);
}
.insight-card {
    background: white; border-radius: 12px; padding: 14px 18px;
    margin: 6px 0; border-left: 4px solid #6366f1;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    color: #1e293b; font-size: 14px; line-height: 1.6;
}
.insight-card.green  { border-left-color: #16a34a; }
.insight-card.red    { border-left-color: #dc2626; }
.insight-card.yellow { border-left-color: #d97706; }
.insight-card.orange { border-left-color: #ea580c; }

.hero-banner {
    background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #06b6d4 100%);
    border-radius: 20px; padding: 36px 40px; text-align: center;
    margin-bottom: 28px; box-shadow: 0 8px 32px rgba(99,102,241,0.3);
}
.hero-banner h1 { color: white; font-size: 38px; font-weight: 800; margin: 0; }
.hero-banner p  { color: rgba(255,255,255,0.85); font-size: 15px; margin: 8px 0 0; }
.hero-badge {
    display: inline-block; background: rgba(255,255,255,0.2);
    color: white; padding: 4px 14px; border-radius: 20px;
    font-size: 11px; font-weight: 600; letter-spacing: 0.1em;
    text-transform: uppercase; margin-bottom: 12px;
}
.stat-pill {
    display: inline-block; background: white; border-radius: 50px;
    padding: 6px 16px; margin: 4px; font-size: 12px; font-weight: 600;
    color: #6366f1; box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.word-count-badge {
    background: #f0f9ff; border: 1px solid #bae6fd; color: #0369a1;
    padding: 4px 12px; border-radius: 20px; font-size: 12px;
    font-weight: 600; margin: 2px; display: inline-block;
}
.clause-danger {
    background: #fff1f2; border: 1px solid #fecdd3; border-radius: 10px;
    padding: 12px 16px; margin: 6px 0; color: #be123c; font-size: 13px;
}
.clause-warning {
    background: #fffbeb; border: 1px solid #fde68a; border-radius: 10px;
    padding: 12px 16px; margin: 6px 0; color: #92400e; font-size: 13px;
}
.clause-safe {
    background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 10px;
    padding: 12px 16px; margin: 6px 0; color: #15803d; font-size: 13px;
}
.batch-card {
    background: white; border-radius: 12px; padding: 16px 20px;
    margin: 8px 0; border: 1px solid #e2e8f0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.timeline-item {
    display: flex; gap: 12px; padding: 10px 0;
    border-bottom: 1px solid #f1f5f9;
}
.timeline-dot {
    width: 10px; height: 10px; border-radius: 50%;
    background: #6366f1; margin-top: 5px; flex-shrink: 0;
}
.timeline-text { font-size: 13px; color: #475569; line-height: 1.5; }

[data-testid="stButton"] button {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    color: white !important; border: none !important;
    border-radius: 10px !important; font-weight: 600 !important;
}
[data-testid="stDownloadButton"] button {
    background: linear-gradient(135deg, #0ea5e9, #06b6d4) !important;
    color: white !important; border: none !important;
    border-radius: 10px !important; font-weight: 600 !important;
}
[data-testid="stTextInput"] input {
    background: white !important; border: 1px solid #e2e8f0 !important;
    color: #1e293b !important; border-radius: 8px !important;
}
[data-testid="stExpander"] {
    background: white !important; border: 1px solid #e2e8f0 !important;
    border-radius: 12px !important;
}
</style>
""", unsafe_allow_html=True)

# SESSION STATE
defaults = {
    "api_key": "", "analysis_data": None, "extracted_text": "",
    "history": [], "chat_history": [], "page_risks": [],
    "entities": {}, "doc_b_text": "", "doc_b_data": None,
    "readability": {}, "timeline": [], "clauses": [],
    "batch_results": [], "format_type": "pdf",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# HERO HEADER
st.markdown("""
<div class="hero-banner">
  <div class="hero-badge">AI Productivity Tool — Vector Vision Sprint</div>
  <h1>🧠 IntelliDocs AI Pro</h1>
  <p>Upload PDF, Image, or Text → Instant risk analysis, entity extraction, clause detection & more</p>
  <div style="margin-top:16px;">
    <span class="stat-pill">⚡ Groq LLaMA 3.3</span>
    <span class="stat-pill">📄 Multi-Format</span>
    <span class="stat-pill">🔍 Risk Scoring</span>
    <span class="stat-pill">⚖️ Clause Detector</span>
    <span class="stat-pill">📦 Batch Processing</span>
    <span class="stat-pill">💬 AI Chat</span>
  </div>
</div>
""", unsafe_allow_html=True)

# SIDEBAR
with st.sidebar:
    st.markdown("## ⚙️ Configuration")
    st.session_state.api_key = st.text_input(
        "Groq API Key", type="password",
        value=st.session_state.api_key, placeholder="gsk_..."
    )
    if st.session_state.api_key:
        st.success("✓ API Key Connected")
    st.markdown("[🔑 Get Free Key](https://console.groq.com/)", unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("""
**🏆 Track:** AI Productivity

**🛠️ Tech Stack**
- Streamlit UI
- Groq LLaMA 3.3 70B
- ReportLab PDF Engine
- Plotly Charts
- PDFPlumber

**✨ Features**
- PDF, Image & Text support
- Risk scoring 0–100
- Named entity extraction
- Legal clause detector
- Page risk heatmap
- Readability analysis
- Document timeline
- Batch processing
- Multi-doc comparison
- AI Q&A chat
- Email draft generator
- PDF report export
- Session history
""")
    st.markdown("---")
    st.caption(f"Session: {datetime.now().strftime('%b %d, %H:%M')}")

# HELPER FUNCTIONS
def extract_pdf_pages(file):
    pages, full_text = [], ""
    try:
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                t = page.extract_text() or ""
                pages.append(t)
                full_text += t + "\n"
    except Exception as e:
        st.error(f"PDF read error: {e}")
    return full_text, pages


def extract_text_file(file_bytes):
    return file_bytes.decode("utf-8", errors="ignore")


def call_ai(prompt):
    if not st.session_state.api_key:
        st.error("Please enter your Groq API key.")
        return None
    try:
        client = Groq(api_key=st.session_state.api_key)
        res = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2, max_tokens=3000,
        )
        return res.choices[0].message.content
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def parse_json_safe(response):
    if not response:
        return None
    try:
        clean = re.sub(r"```json|```", "", response).strip()
        data = json.loads(clean)
        try:
            data["risk_score"] = max(0, min(100, int(data.get("risk_score", 0))))
        except (ValueError, TypeError):
            data["risk_score"] = 0
        score = data["risk_score"]
        data["risk_level"] = "Low" if score <= 30 else ("Medium" if score <= 70 else "High")
        return data
    except json.JSONDecodeError:
        return {
            "title": "Document Analysis", "document_type": "Unknown",
            "summary": response[:500], "risk_score": 0, "risk_level": "Low",
            "reasoning": "", "key_points": [], "action_items": [],
            "red_flags": [], "qa": [],
        }


def analyze_page_risks(pages):
    if not pages:
        return []
    sampled = pages[:15]
    joined = "\n---PAGE BREAK---\n".join(
        [f"PAGE {i+1}: {p[:600]}" for i, p in enumerate(sampled)]
    )
    prompt = f"""Score each page risk 0-10. Return ONLY JSON array:
[{{"page": 1, "score": 7, "reason": "contains liability clause"}}, ...]
PAGES:
{joined}"""
    resp = call_ai(prompt)
    if not resp:
        return []
    try:
        return json.loads(re.sub(r"```json|```", "", resp).strip())
    except Exception:
        return []


def extract_entities(text):
    prompt = f"""Extract named entities. Return ONLY JSON:
{{
  "people": ["name1", "name2"],
  "organizations": ["org1"],
  "dates": ["date1"],
  "money": ["$1,000"]
}}
DOCUMENT:
{text[:6000]}"""
    resp = call_ai(prompt)
    if not resp:
        return {}
    try:
        return json.loads(re.sub(r"```json|```", "", resp).strip())
    except Exception:
        return {}


def analyze_readability(text):
    words = len(text.split())
    sentences = max(1, text.count('.') + text.count('!') + text.count('?'))
    avg_words = round(words / sentences, 1)
    read_time = max(1, round(words / 200))
    grade = "Easy" if avg_words < 15 else ("Medium" if avg_words < 25 else "Complex")
    return {
        "word_count": words, "sentence_count": sentences,
        "avg_words_per_sentence": avg_words,
        "reading_time_minutes": read_time, "complexity": grade
    }


def extract_timeline(text):
    prompt = f"""Extract chronological timeline of events/dates from this document.
Return ONLY JSON array (max 8 items):
[{{"date": "Jan 2024", "event": "Contract signed"}}, ...]
If no dates found, return [].
DOCUMENT:
{text[:5000]}"""
    resp = call_ai(prompt)
    if not resp:
        return []
    try:
        return json.loads(re.sub(r"```json|```", "", resp).strip())
    except Exception:
        return []


def detect_clauses(text):
    prompt = f"""Analyze this document for legal/contractual clauses.
Return ONLY JSON array (max 12 items):
[
  {{
    "clause_type": "Liability Limitation",
    "text": "short excerpt from document",
    "risk": "High|Medium|Low",
    "explanation": "why this matters in plain English",
    "recommendation": "what to do about it"
  }}
]
Focus on: liability, indemnification, termination, payment, penalties, IP ownership, confidentiality, non-compete.
DOCUMENT:
{text[:10000]}"""
    resp = call_ai(prompt)
    if not resp:
        return []
    try:
        clean = re.sub(r"```json|```", "", resp).strip()
        result = json.loads(clean)
        return result if isinstance(result, list) else []
    except Exception:
        return []


def quick_analyze_single(text, filename):
    prompt = f"""Analyze this document quickly. Return ONLY valid JSON:
{{
  "title": "{filename}",
  "document_type": "Contract/Report/Invoice/Legal/Other",
  "summary": "2 sentence summary",
  "risk_score": 0,
  "risk_level": "Low|Medium|High",
  "key_points": ["point1", "point2"],
  "red_flags": ["flag1"]
}}
risk_score must be 0-100 integer.
DOCUMENT:
{text[:6000]}"""
    resp = call_ai(prompt)
    if not resp:
        return None
    return parse_json_safe(resp)

def generate_email_summary(data):
    prompt = f"""Write a professional email for a business stakeholder summarizing this document.
Subject line first, then body. Be concise (5 sentences).
Title: {data.get('title')}
Risk: {data.get('risk_level')} ({data.get('risk_score')}/100)
Summary: {data.get('summary','')[:400]}
Red Flags: {', '.join(data.get('red_flags', [])[:3])}
Action Items: {', '.join(data.get('action_items', [])[:3])}"""
    return call_ai(prompt)


def compare_documents(text_a, text_b):
    prompt = f"""Compare two documents. Return ONLY JSON:
{{
  "similarity_score": 0,
  "key_differences": ["diff1", "diff2", "diff3"],
  "doc_a_unique": ["point1", "point2"],
  "doc_b_unique": ["point1", "point2"],
  "recommendation": "2 sentence recommendation"
}}
DOCUMENT A: {text_a[:4000]}
DOCUMENT B: {text_b[:4000]}"""
    resp = call_ai(prompt)
    if not resp:
        return None
    try:
        return json.loads(re.sub(r"```json|```", "", resp).strip())
    except Exception:
        return None

def generate_pdf_report(data, entities, readability, timeline, clauses):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=50, leftMargin=50,
                            topMargin=50, bottomMargin=40)
    styles = getSampleStyleSheet()
    indigo = colors.HexColor("#4f46e5")
    light  = colors.HexColor("#f0f4ff")

    title_style = ParagraphStyle("Title2", parent=styles["Heading1"],
                                  alignment=TA_CENTER, fontSize=22,
                                  textColor=indigo, spaceAfter=4)
    sub_style = ParagraphStyle("Sub2", parent=styles["Normal"],
                                alignment=TA_CENTER, fontSize=10,
                                textColor=colors.grey, spaceAfter=16)
    heading_style = ParagraphStyle("Heading2b", parent=styles["Heading2"],
                                    fontSize=13, textColor=indigo,
                                    spaceBefore=14, spaceAfter=6)
    normal_style = ParagraphStyle("Normal2b", parent=styles["Normal"],
                                   fontSize=10, leading=15, spaceAfter=6)
    bullet_style = ParagraphStyle("Bullet2", parent=styles["Normal"],
                                   fontSize=10, leftIndent=16, leading=14)
    footer_style = ParagraphStyle("Footer2", parent=styles["Normal"],
                                   fontSize=9, textColor=colors.grey,
                                   alignment=TA_CENTER)

    story = []
    story.append(Paragraph("IntelliDocs AI Pro", title_style))
    story.append(Paragraph("AI-Powered Document Analysis Report", sub_style))
    story.append(HRFlowable(width="100%", color=indigo, thickness=2))
    story.append(Spacer(1, 12))

    # Info table
    info_data = [
        ["Title", data.get("title", "N/A")],
        ["Document Type", data.get("document_type", "N/A")],
        ["Risk Score", f"{data.get('risk_score', 0)}/100"],
        ["Risk Level", data.get("risk_level", "N/A")],
        ["Complexity", readability.get("complexity", "N/A")],
        ["Word Count", str(readability.get("word_count", "N/A"))],
        ["Reading Time", f"{readability.get('reading_time_minutes', 'N/A')} min"],
        ["Generated", datetime.now().strftime("%B %d, %Y %H:%M")],
    ]
    t = Table(info_data, colWidths=[2*inch, 4*inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), light),
        ('TEXTCOLOR', (0, 0), (0, -1), indigo),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor("#fafafa")]),
    ]))
    story.append(t)
    story.append(Spacer(1, 10))

    def add_section(title, items, bullet=True):
        story.append(Paragraph(title, heading_style))
        story.append(HRFlowable(width="100%", color=colors.HexColor("#e2e8f0")))
        if isinstance(items, str):
            story.append(Paragraph(items.replace("\n", "<br/>"), normal_style))
        elif isinstance(items, list):
            for item in items:
                prefix = "- " if bullet else ""
                story.append(Paragraph(f"{prefix}{str(item)}", bullet_style))

    if data.get("summary"):
        add_section("Summary", data["summary"], bullet=False)
    if data.get("reasoning"):
        add_section("AI Reasoning", data["reasoning"], bullet=False)
    if data.get("key_points"):
        add_section("Key Points", data["key_points"])
    if data.get("action_items"):
        add_section("Action Items", data["action_items"])
    if data.get("red_flags"):
        add_section("Red Flags", data["red_flags"])

    if entities:
        story.append(Paragraph("Named Entities", heading_style))
        story.append(HRFlowable(width="100%", color=colors.HexColor("#e2e8f0")))
        for etype, items in entities.items():
            if items:
                story.append(Paragraph(
                    f"<b>{etype.capitalize()}:</b> {', '.join(str(i) for i in items[:10])}",
                    normal_style))

    if clauses:
        story.append(Paragraph("Legal Clause Analysis", heading_style))
        story.append(HRFlowable(width="100%", color=colors.HexColor("#e2e8f0")))
        for c in clauses[:8]:
            risk = c.get('risk', 'Low')
            story.append(Paragraph(
                f"<b>[{risk}] {c.get('clause_type','Clause')}:</b> {c.get('explanation','')}",
                bullet_style))
            if c.get('recommendation'):
                story.append(Paragraph(
                    f"   Recommendation: {c['recommendation']}", normal_style))

    if timeline:
        story.append(Paragraph("Document Timeline", heading_style))
        story.append(HRFlowable(width="100%", color=colors.HexColor("#e2e8f0")))
        for item in timeline:
            story.append(Paragraph(
                f"- {item.get('date','')} : {item.get('event','')}", bullet_style))

    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", color=indigo, thickness=1))
    story.append(Paragraph(
        f"Generated by IntelliDocs AI Pro | {datetime.now().strftime('%B %d, %Y %H:%M')}",
        footer_style))

    doc.build(story)
    buffer.seek(0)
    return buffer

# TABS
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📄 Analyze Document",
    "⚖️ Clause Detector",
    "📦 Batch Processing",
    "🔀 Compare Documents",
    "📚 History"
])

# TAB 1: MAIN ANALYSIS
with tab1:
    st.markdown("### Upload Your Document")
    st.caption("Supports PDF, TXT, and text-based files")

    col_up, col_btn = st.columns([3, 1])
    with col_up:
        file = st.file_uploader(
            "Upload file",
            type=["pdf", "txt"],
            label_visibility="collapsed"
        )
    with col_btn:
        run = st.button("🚀 Analyze Document", use_container_width=True)

    if run:
        if not st.session_state.api_key:
            st.error("Enter your Groq API key in the sidebar.")
        elif not file:
            st.error("Please upload a file.")
        else:
            file_bytes = file.read()
            file_type  = file.type

            with st.spinner("Extracting content..."):
                if file_type == "application/pdf":
                    text, pages = extract_pdf_pages(io.BytesIO(file_bytes))
                    st.session_state.format_type = "pdf"
                else:
                    text = extract_text_file(file_bytes)
                    pages = [text]
                    st.session_state.format_type = "text"
                st.session_state.extracted_text = text

            if not text.strip():
                st.error("No text found in file.")
                st.stop()

            steps = st.empty()

            with st.spinner("Running AI analysis..."):
                steps.info("Step 1/5 — AI analysis running...")
                prompt = f"""Return ONLY valid JSON with no extra text or markdown.
JSON FORMAT:
{{
  "title": "document title",
  "document_type": "Contract/Report/Legal/Financial/Invoice/Other",
  "summary": "3-5 sentence summary",
  "risk_score": 0,
  "risk_level": "Low|Medium|High",
  "reasoning": "why this risk score in 2-3 sentences",
  "key_points": ["point1", "point2", "point3", "point4"],
  "action_items": ["action1", "action2", "action3"],
  "red_flags": ["flag1", "flag2"]
}}
risk_score MUST be integer 0-100. Low=0-30, Medium=31-70, High=71-100
DOCUMENT:
{text[:12000]}"""
                response = call_ai(prompt)
                data = parse_json_safe(response)

            if not data:
                st.error("AI analysis failed.")
                st.stop()

            with st.spinner("Extracting entities..."):
                steps.info("Step 2/5 — Extracting entities...")
                entities = extract_entities(text)
                st.session_state.entities = entities

            with st.spinner("Building page heatmap..."):
                steps.info("Step 3/5 — Building risk heatmap...")
                page_risks = analyze_page_risks(pages)
                st.session_state.page_risks = page_risks

            with st.spinner("Analyzing readability..."):
                steps.info("Step 4/5 — Readability analysis...")
                readability = analyze_readability(text)
                st.session_state.readability = readability

            with st.spinner("Extracting timeline..."):
                steps.info("Step 5/5 — Extracting timeline...")
                timeline = extract_timeline(text)
                st.session_state.timeline = timeline

            st.session_state.analysis_data = data
            st.session_state.history.append({
                **data, "_entities": entities,
                "_time": datetime.now().strftime("%H:%M"),
                "_words": readability.get("word_count", 0),
                "_filename": file.name,
            })
            steps.empty()
            st.success("✅ Analysis complete!")

    # ─── DASHBOARD ───
    if st.session_state.analysis_data:
        data       = st.session_state.analysis_data
        entities   = st.session_state.entities
        readability = st.session_state.readability
        timeline   = st.session_state.timeline
        clauses    = st.session_state.clauses

        risk_color_class = {
            "Low": "risk-low", "Medium": "risk-medium", "High": "risk-high"
        }.get(data.get("risk_level", "Low"), "risk-low")

        # ── METRIC CARDS ──
        c1, c2, c3, c4, c5 = st.columns(5)
        cards = [
            ("Document Title", data.get('title','—'), "14px"),
            ("Document Type", data.get('document_type','—'), "20px"),
            ("Risk Score", f"{data.get('risk_score',0)}<span style='font-size:13px;color:#94a3b8'>/100</span>", "20px"),
            ("Risk Level", f"<span class='{risk_color_class}'>{data.get('risk_level','—')}</span>", "20px"),
            ("Reading Time", f"{readability.get('reading_time_minutes','—')}<span style='font-size:13px;color:#94a3b8'> min</span>", "20px"),
        ]
        for col, (label, value, size) in zip([c1,c2,c3,c4,c5], cards):
            with col:
                st.markdown(f"""<div class="metric-card">
                    <div class="label">{label}</div>
                    <div class="value" style="font-size:{size}">{value}</div>
                </div>""", unsafe_allow_html=True)

        # ── READABILITY PILLS ──
        st.markdown(f"""
        <div style="margin:8px 0 20px;">
            <span class="word-count-badge">📝 {readability.get('word_count','—')} words</span>
            <span class="word-count-badge">📐 {readability.get('avg_words_per_sentence','—')} avg words/sentence</span>
            <span class="word-count-badge">🎓 {readability.get('complexity','—')} complexity</span>
            <span class="word-count-badge">📄 {readability.get('sentence_count','—')} sentences</span>
        </div>""", unsafe_allow_html=True)

        # ── CHARTS ──
        chart1, chart2 = st.columns(2)
        with chart1:
            st.markdown('<div class="section-header">Risk Gauge</div>', unsafe_allow_html=True)
            score = data.get("risk_score", 0)
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=score,
                delta={"reference": 50, "valueformat": ".0f"},
                domain={"x": [0, 1], "y": [0, 1]},
                gauge={
                    "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#6366f1"},
                    "bar": {"color": "#6366f1"},
                    "bgcolor": "white",
                    "bordercolor": "#e2e8f0",
                    "steps": [
                        {"range": [0, 30], "color": "#dcfce7"},
                        {"range": [30, 70], "color": "#fef3c7"},
                        {"range": [70, 100], "color": "#fee2e2"},
                    ],
                    "threshold": {"line": {"color": "#dc2626", "width": 3}, "value": score},
                },
                number={"font": {"color": "#4f46e5", "size": 44}, "suffix": "/100"},
            ))
            fig_gauge.update_layout(
                paper_bgcolor="white", font_color="#1e293b",
                height=240, margin=dict(t=20, b=10, l=20, r=20)
            )
            st.plotly_chart(fig_gauge, use_container_width=True)

        with chart2:
            if st.session_state.page_risks:
                st.markdown('<div class="section-header">Page-by-Page Risk Heatmap</div>', unsafe_allow_html=True)
                df_pr = pd.DataFrame(st.session_state.page_risks)
                if "page" in df_pr.columns and "score" in df_pr.columns:
                    fig_heat = px.bar(
                        df_pr, x="page", y="score", color="score",
                        color_continuous_scale=["#dcfce7", "#fef3c7", "#fee2e2"],
                        range_color=[0, 10],
                        labels={"page": "Page", "score": "Risk"},
                        hover_data=["reason"] if "reason" in df_pr.columns else None,
                    )
                    fig_heat.update_layout(
                        paper_bgcolor="white", plot_bgcolor="#f8fafc",
                        font_color="#1e293b", height=240,
                        margin=dict(t=20, b=30, l=20, r=20),
                        coloraxis_showscale=False,
                    )
                    st.plotly_chart(fig_heat, use_container_width=True)

        # ── ENTITIES ──
        if entities:
            st.markdown('<div class="section-header">Named Entities Detected</div>', unsafe_allow_html=True)
            badges_html = ""
            type_map = {"people": "entity-person", "organizations": "entity-org",
                        "dates": "entity-date", "money": "entity-money"}
            for etype, cls in type_map.items():
                for item in entities.get(etype, [])[:10]:
                    badges_html += f'<span class="entity-badge {cls}">{item}</span>'
            st.markdown(badges_html, unsafe_allow_html=True)

        # ── SUMMARY + REASONING ──
        col_s, col_r = st.columns(2)
        with col_s:
            st.markdown('<div class="section-header">Summary</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="insight-card">{data.get("summary","")}</div>', unsafe_allow_html=True)
        with col_r:
            st.markdown('<div class="section-header">AI Reasoning</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="insight-card yellow">{data.get("reasoning","")}</div>', unsafe_allow_html=True)

        # ── KEY POINTS / ACTIONS / FLAGS ─
        kp_col, ai_col, rf_col = st.columns(3)
        with kp_col:
            st.markdown('<div class="section-header">Key Points</div>', unsafe_allow_html=True)
            for k in data.get("key_points", []):
                st.markdown(f'<div class="insight-card">{k}</div>', unsafe_allow_html=True)
        with ai_col:
            st.markdown('<div class="section-header">Action Items</div>', unsafe_allow_html=True)
            for a in data.get("action_items", []):
                st.markdown(f'<div class="insight-card green">{a}</div>', unsafe_allow_html=True)
        with rf_col:
            st.markdown('<div class="section-header">Red Flags</div>', unsafe_allow_html=True)
            for r in data.get("red_flags", []):
                st.markdown(f'<div class="insight-card red">{r}</div>', unsafe_allow_html=True)

        # ── TIMELINE ──
        if timeline:
            st.markdown('<div class="section-header">Document Timeline</div>', unsafe_allow_html=True)
            tl_html = "".join([f"""
            <div class="timeline-item">
                <div class="timeline-dot"></div>
                <div class="timeline-text"><strong>{i.get('date','')}</strong> — {i.get('event','')}</div>
            </div>""" for i in timeline])
            st.markdown(f'<div style="background:white;border-radius:12px;padding:16px;border:1px solid #e2e8f0;">{tl_html}</div>',
                        unsafe_allow_html=True)

        # ── CHAT ──
        st.markdown('<div class="section-header">Chat with Document</div>', unsafe_allow_html=True)
        for c in st.session_state.chat_history:
            st.markdown(f'<div class="chat-user">You: {c["q"]}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="chat-ai">AI: {c["a"]}</div>', unsafe_allow_html=True)

        with st.form("chat_form", clear_on_submit=True):
            q = st.text_input("Ask anything about this document",
                              placeholder="e.g. What are the payment terms?")
            ask = st.form_submit_button("Ask AI")

        if ask and q:
            with st.spinner("Thinking..."):
                ans = call_ai(f"""Answer only from this document. Be concise.
DOCUMENT:
{st.session_state.extracted_text[:8000]}
QUESTION: {q}""")
            if ans:
                st.session_state.chat_history.append({"q": q, "a": ans})
                st.rerun()

        # ── EMAIL ──
        st.markdown('<div class="section-header">Generate Stakeholder Email</div>', unsafe_allow_html=True)
        if st.button("📧 Generate Email Draft"):
            with st.spinner("Drafting..."):
                email_text = generate_email_summary(data)
            if email_text:
                st.text_area("Copy and send:", email_text, height=180)

        # ── PDF DOWNLOAD ──
        st.markdown("---")
        pdf_buf = generate_pdf_report(data, entities, readability, timeline, clauses)
        st.download_button(
            label="📥 Download Full PDF Report",
            data=pdf_buf.getvalue(),
            file_name=f"IntelliDocs_{data.get('title','Report')[:25]}_{datetime.now().strftime('%Y%m%d')}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

# TAB 2: CLAUSE DETECTOR
with tab2:
    st.markdown("### ⚖️ Smart Legal Clause Detector")
    st.caption("Automatically detects dangerous, risky, or important clauses in any contract or legal document.")

    if not st.session_state.extracted_text:
        st.info("Please analyze a document in Tab 1 first, then come here for clause detection.")
    else:
        run_clause = st.button("🔍 Detect All Clauses", use_container_width=False)

        if run_clause:
            with st.spinner("Scanning document for legal clauses..."):
                clauses = detect_clauses(st.session_state.extracted_text)
                st.session_state.clauses = clauses

        if st.session_state.clauses:
            clauses = st.session_state.clauses

            # Summary counts
            high_risk   = [c for c in clauses if c.get("risk") == "High"]
            medium_risk = [c for c in clauses if c.get("risk") == "Medium"]
            low_risk    = [c for c in clauses if c.get("risk") == "Low"]

            cc1, cc2, cc3, cc4 = st.columns(4)
            with cc1:
                st.markdown(f"""<div class="metric-card">
                    <div class="label">Total Clauses</div>
                    <div class="value">{len(clauses)}</div>
                </div>""", unsafe_allow_html=True)
            with cc2:
                st.markdown(f"""<div class="metric-card">
                    <div class="label">High Risk</div>
                    <div class="value" style="color:#dc2626">{len(high_risk)}</div>
                </div>""", unsafe_allow_html=True)
            with cc3:
                st.markdown(f"""<div class="metric-card">
                    <div class="label">Medium Risk</div>
                    <div class="value" style="color:#d97706">{len(medium_risk)}</div>
                </div>""", unsafe_allow_html=True)
            with cc4:
                st.markdown(f"""<div class="metric-card">
                    <div class="label">Low Risk</div>
                    <div class="value" style="color:#16a34a">{len(low_risk)}</div>
                </div>""", unsafe_allow_html=True)

            # Clause pie chart
            if clauses:
                fig_pie = px.pie(
                    values=[len(high_risk), len(medium_risk), len(low_risk)],
                    names=["High Risk", "Medium Risk", "Low Risk"],
                    color_discrete_sequence=["#dc2626", "#d97706", "#16a34a"],
                    hole=0.4,
                )
                fig_pie.update_layout(
                    paper_bgcolor="white", font_color="#1e293b",
                    height=220, margin=dict(t=20, b=10, l=20, r=20),
                    showlegend=True,
                )
                st.plotly_chart(fig_pie, use_container_width=True)

            # Display clauses grouped by risk
            for risk_level, risk_clauses, css_class, emoji in [
                ("High", high_risk, "clause-danger", "🔴"),
                ("Medium", medium_risk, "clause-warning", "🟡"),
                ("Low", low_risk, "clause-safe", "🟢"),
            ]:
                if risk_clauses:
                    st.markdown(f'<div class="section-header">{emoji} {risk_level} Risk Clauses</div>',
                                unsafe_allow_html=True)
                    for clause in risk_clauses:
                        st.markdown(f"""
                        <div class="{css_class}">
                            <strong>📌 {clause.get('clause_type','Clause')}</strong><br>
                            <em>"{clause.get('text','')}"</em><br><br>
                            <strong>Why it matters:</strong> {clause.get('explanation','')}<br>
                            <strong>Recommendation:</strong> {clause.get('recommendation','')}
                        </div>""", unsafe_allow_html=True)

# TAB 3: BATCH PROCESSING
with tab3:
    st.markdown("### 📦 Batch Document Processing")
    st.caption("Upload multiple documents at once — AI analyzes all of them and gives a comparison summary.")

    batch_files = st.file_uploader(
        "Upload multiple PDFs or text files",
        type=["pdf", "txt"],
        accept_multiple_files=True,
        label_visibility="collapsed"
    )

    run_batch = st.button("🚀 Analyze All Documents", use_container_width=False)

    if run_batch:
        if not st.session_state.api_key:
            st.error("Enter your Groq API key in the sidebar.")
        elif not batch_files:
            st.error("Please upload at least one file.")
        else:
            batch_results = []
            progress = st.progress(0, "Starting batch analysis...")

            for i, bf in enumerate(batch_files):
                progress.progress((i) / len(batch_files), f"Analyzing {bf.name}...")
                try:
                    file_bytes = bf.read()
                    if bf.type == "application/pdf":
                        text, _ = extract_pdf_pages(io.BytesIO(file_bytes))
                    else:
                        text = extract_text_file(file_bytes)

                    if text.strip():
                        result = quick_analyze_single(text, bf.name)
                        if result:
                            result["_filename"] = bf.name
                            result["_words"] = len(text.split())
                            batch_results.append(result)
                except Exception as e:
                    st.warning(f"Could not process {bf.name}: {e}")

            progress.progress(1.0, "Done!")
            st.session_state.batch_results = batch_results
            st.success(f"✅ Analyzed {len(batch_results)} documents!")

    if st.session_state.batch_results:
        results = st.session_state.batch_results

        # Summary stats
        avg_risk = round(sum(r.get("risk_score", 0) for r in results) / len(results))
        high_count = sum(1 for r in results if r.get("risk_level") == "High")

        bs1, bs2, bs3 = st.columns(3)
        with bs1:
            st.markdown(f"""<div class="metric-card">
                <div class="label">Documents Analyzed</div>
                <div class="value">{len(results)}</div>
            </div>""", unsafe_allow_html=True)
        with bs2:
            st.markdown(f"""<div class="metric-card">
                <div class="label">Average Risk Score</div>
                <div class="value">{avg_risk}/100</div>
            </div>""", unsafe_allow_html=True)
        with bs3:
            st.markdown(f"""<div class="metric-card">
                <div class="label">High Risk Documents</div>
                <div class="value" style="color:#dc2626">{high_count}</div>
            </div>""", unsafe_allow_html=True)

        # Comparison chart
        df_batch = pd.DataFrame([{
            "File": r.get("_filename", "Doc")[:20],
            "Risk Score": r.get("risk_score", 0),
            "Risk Level": r.get("risk_level", "Low"),
            "Type": r.get("document_type", "Unknown"),
        } for r in results])

        fig_batch = px.bar(
            df_batch, x="File", y="Risk Score", color="Risk Level",
            color_discrete_map={"Low": "#16a34a", "Medium": "#d97706", "High": "#dc2626"},
            title="Risk Score Comparison Across Documents",
        )
        fig_batch.update_layout(
            paper_bgcolor="white", plot_bgcolor="#f8fafc",
            font_color="#1e293b", height=300,
        )
        st.plotly_chart(fig_batch, use_container_width=True)

        # Individual cards
        st.markdown('<div class="section-header">Individual Results</div>', unsafe_allow_html=True)
        for r in results:
            risk_emoji = {"Low": "🟢", "Medium": "🟡", "High": "🔴"}.get(r.get("risk_level"), "⚪")
            with st.expander(f"{risk_emoji} {r.get('_filename','Document')} — Risk: {r.get('risk_score',0)}/100"):
                bc1, bc2 = st.columns(2)
                with bc1:
                    st.write(f"**Type:** {r.get('document_type','—')}")
                    st.write(f"**Risk Level:** {r.get('risk_level','—')}")
                    st.write(f"**Words:** {r.get('_words','—')}")
                with bc2:
                    st.write(f"**Summary:** {r.get('summary','—')}")
                if r.get("red_flags"):
                    st.error("⚠️ " + " | ".join(r["red_flags"][:3]))
                if r.get("key_points"):
                    st.info(" | ".join(r["key_points"][:2]))

        # Download batch CSV
        csv = df_batch.to_csv(index=False)
        st.download_button(
            "📥 Download Batch Report (CSV)",
            data=csv,
            file_name=f"batch_analysis_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )

# TAB 4: COMPARE DOCUMENTS
with tab4:
    st.markdown("### 🔀 Compare Two Documents Side-by-Side")
    if not st.session_state.analysis_data:
        st.info("Analyze a document in Tab 1 first, then come here to compare.")
    else:
        file_b = st.file_uploader("Upload second PDF or text file", type=["pdf", "txt"], key="file_b")
        run_compare = st.button("⚖️ Compare Documents")

        if run_compare:
            if not file_b:
                st.error("Upload a second file.")
            else:
                file_b_bytes = file_b.read()
                with st.spinner("Extracting..."):
                    if file_b.type == "application/pdf":
                        text_b, _ = extract_pdf_pages(io.BytesIO(file_b_bytes))
                    else:
                        text_b = extract_text_file(file_b_bytes)
                    st.session_state.doc_b_text = text_b
                with st.spinner("Comparing with AI..."):
                    result = compare_documents(st.session_state.extracted_text, text_b)
                    st.session_state.doc_b_data = result

        if st.session_state.doc_b_data:
            cmp = st.session_state.doc_b_data
            sim = cmp.get("similarity_score", 0)

            cm1, cm2 = st.columns(2)
            with cm1:
                st.markdown(f"""<div class="metric-card">
                    <div class="label">Similarity Score</div>
                    <div class="value">{sim}%</div>
                </div>""", unsafe_allow_html=True)
            with cm2:
                st.markdown(f"""<div class="metric-card">
                    <div class="label">Difference</div>
                    <div class="value">{100-sim}%</div>
                </div>""", unsafe_allow_html=True)

            fig_sim = px.bar(
                x=["Similarity", "Difference"], y=[sim, 100-sim],
                color=["Similarity", "Difference"],
                color_discrete_map={"Similarity": "#6366f1", "Difference": "#f43f5e"},
            )
            fig_sim.update_layout(
                paper_bgcolor="white", plot_bgcolor="#f8fafc",
                font_color="#1e293b", showlegend=False,
                height=220, margin=dict(t=10, b=20, l=20, r=20)
            )
            st.plotly_chart(fig_sim, use_container_width=True)

            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Unique to Document A**")
                for item in cmp.get("doc_a_unique", []):
                    st.markdown(f'<div class="insight-card">{item}</div>', unsafe_allow_html=True)
            with c2:
                st.markdown("**Unique to Document B**")
                for item in cmp.get("doc_b_unique", []):
                    st.markdown(f'<div class="insight-card yellow">{item}</div>', unsafe_allow_html=True)

            st.markdown("**Key Differences**")
            for d in cmp.get("key_differences", []):
                st.markdown(f'<div class="insight-card">{d}</div>', unsafe_allow_html=True)

            st.markdown("**AI Recommendation**")
            st.markdown(f'<div class="insight-card green">{cmp.get("recommendation","")}</div>',
                        unsafe_allow_html=True)

# TAB 5: HISTORY
with tab5:
    st.markdown("### 📚 Analysis History")
    if not st.session_state.history:
        st.info("No documents analyzed yet.")
    else:
        st.caption(f"Total documents analyzed this session: {len(st.session_state.history)}")

        # Risk distribution chart
        df_hist = pd.DataFrame([{
            "Title": h.get("title","Doc")[:20],
            "Risk Score": h.get("risk_score", 0),
            "Risk Level": h.get("risk_level","Low"),
        } for h in st.session_state.history])

        fig_hist = px.line(
            df_hist, x=df_hist.index, y="Risk Score",
            markers=True, title="Risk Score Trend",
            color_discrete_sequence=["#6366f1"],
        )
        fig_hist.update_layout(
            paper_bgcolor="white", plot_bgcolor="#f8fafc",
            font_color="#1e293b", height=220,
        )
        st.plotly_chart(fig_hist, use_container_width=True)

        for h in reversed(st.session_state.history):
            risk_emoji = {"Low": "🟢", "Medium": "🟡", "High": "🔴"}.get(h.get("risk_level"), "⚪")
            with st.expander(
                f"{risk_emoji} {h.get('title','Document')} — "
                f"Risk: {h.get('risk_score',0)}/100 | {h.get('_time','')} | {h.get('_filename','')}"
            ):
                hc1, hc2 = st.columns(2)
                with hc1:
                    st.write(f"**Type:** {h.get('document_type','Unknown')}")
                    st.write(f"**Risk Level:** {h.get('risk_level','Unknown')}")
                    st.write(f"**Words:** {h.get('_words','N/A')}")
                with hc2:
                    st.write(f"**Summary:** {h.get('summary','')[:200]}...")
                if h.get("red_flags"):
                    st.error("Red Flags: " + " | ".join(h["red_flags"][:3]))
                if h.get("action_items"):
                    st.success("Actions: " + " | ".join(h["action_items"][:3]))

        if st.button("🗑️ Clear History"):
            st.session_state.history = []
            st.session_state.chat_history = []
            st.session_state.batch_results = []
            st.rerun()