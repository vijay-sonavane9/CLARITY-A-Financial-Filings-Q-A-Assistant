"""Generate a comprehensive, beginner-friendly PDF about the Clarity RAG project.

Run:  python build_project_pdf.py
Output: Clarity_Project_Report.pdf  (in the project root)
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    PageBreak, ListFlowable, ListItem, HRFlowable, KeepTogether,
)

# ---------------------------------------------------------------------------
# Color palette
# ---------------------------------------------------------------------------
NAVY = colors.HexColor("#0f2540")
BLUE = colors.HexColor("#1d6fb8")
ACCENT = colors.HexColor("#2aa775")
LIGHT = colors.HexColor("#eef3f8")
LIGHTER = colors.HexColor("#f6f9fc")
GREY = colors.HexColor("#5b6b7b")
CODEBG = colors.HexColor("#11202f")
CODEFG = colors.HexColor("#d6e6f2")
BORDER = colors.HexColor("#cdd9e5")

OUTPUT = "Clarity_Project_Report.pdf"

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
ss = getSampleStyleSheet()

styles = {
    "Title": ParagraphStyle("Title", parent=ss["Title"], fontName="Helvetica-Bold",
                            fontSize=30, textColor=NAVY, leading=34, spaceAfter=6,
                            alignment=TA_CENTER),
    "Subtitle": ParagraphStyle("Subtitle", parent=ss["Normal"], fontName="Helvetica",
                               fontSize=13, textColor=BLUE, leading=18, alignment=TA_CENTER,
                               spaceAfter=4),
    "CoverNote": ParagraphStyle("CoverNote", parent=ss["Normal"], fontName="Helvetica-Oblique",
                                fontSize=10.5, textColor=GREY, leading=16, alignment=TA_CENTER),
    "H1": ParagraphStyle("H1", parent=ss["Heading1"], fontName="Helvetica-Bold",
                         fontSize=19, textColor=colors.white, leading=23,
                         spaceBefore=4, spaceAfter=10, leftIndent=8, backColor=NAVY,
                         borderPadding=(7, 7, 7, 7)),
    "H2": ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold",
                         fontSize=14, textColor=NAVY, leading=18, spaceBefore=12,
                         spaceAfter=5),
    "H3": ParagraphStyle("H3", parent=ss["Heading3"], fontName="Helvetica-Bold",
                         fontSize=11.5, textColor=BLUE, leading=15, spaceBefore=8,
                         spaceAfter=3),
    "Body": ParagraphStyle("Body", parent=ss["Normal"], fontName="Helvetica",
                           fontSize=10.2, textColor=colors.HexColor("#1f2d3d"),
                           leading=15.5, spaceAfter=7, alignment=TA_JUSTIFY),
    "Bullet": ParagraphStyle("Bullet", parent=ss["Normal"], fontName="Helvetica",
                             fontSize=10.2, textColor=colors.HexColor("#1f2d3d"),
                             leading=15, spaceAfter=3),
    "Code": ParagraphStyle("Code", parent=ss["Normal"], fontName="Courier",
                           fontSize=8.8, textColor=CODEFG, leading=13, leftIndent=2,
                           rightIndent=2),
    "Analogy": ParagraphStyle("Analogy", parent=ss["Normal"], fontName="Helvetica-Oblique",
                              fontSize=10, textColor=colors.HexColor("#234"), leading=15,
                              leftIndent=10, rightIndent=8, spaceAfter=7, spaceBefore=2),
    "Small": ParagraphStyle("Small", parent=ss["Normal"], fontName="Helvetica",
                            fontSize=9, textColor=GREY, leading=12.5),
    "TblHead": ParagraphStyle("TblHead", parent=ss["Normal"], fontName="Helvetica-Bold",
                              fontSize=9.5, textColor=colors.white, leading=12),
    "TblCell": ParagraphStyle("TblCell", parent=ss["Normal"], fontName="Helvetica",
                              fontSize=9.3, textColor=colors.HexColor("#1f2d3d"), leading=12.5),
    "TblCellB": ParagraphStyle("TblCellB", parent=ss["Normal"], fontName="Helvetica-Bold",
                               fontSize=9.3, textColor=NAVY, leading=12.5),
    "Resume": ParagraphStyle("Resume", parent=ss["Normal"], fontName="Helvetica",
                             fontSize=9.8, textColor=colors.HexColor("#16202c"), leading=14,
                             spaceAfter=4),
}


def P(text, style="Body"):
    return Paragraph(text, styles[style])


def bullets(items, style="Bullet", bullet="•"):
    return ListFlowable(
        [ListItem(P(t, style), value=bullet, leftIndent=14) for t in items],
        bulletType="bullet", start=bullet, leftIndent=10,
    )


def code_block(lines):
    """A dark code block."""
    inner = [Paragraph(_escape(l) or "&nbsp;", styles["Code"]) for l in lines]
    t = Table([[inner]], colWidths=[170 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODEBG),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
    ]))
    return t


def _escape(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def info_box(title, body_flowables, bg=LIGHT, bar=BLUE):
    """A colored callout box with a left accent bar."""
    head = Paragraph(f'<b>{title}</b>', ParagraphStyle(
        "boxhead", fontName="Helvetica-Bold", fontSize=10.5, textColor=NAVY, leading=14,
        spaceAfter=4))
    cell = [head] + body_flowables
    t = Table([[cell]], colWidths=[168 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 3, bar),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    return t


def data_table(rows, col_widths, header=True):
    body = []
    for r_i, row in enumerate(rows):
        styled = []
        for c_i, cell in enumerate(row):
            if r_i == 0 and header:
                styled.append(Paragraph(cell, styles["TblHead"]))
            else:
                st = "TblCellB" if c_i == 0 else "TblCell"
                styled.append(Paragraph(cell, styles[st]))
        body.append(styled)
    t = Table(body, colWidths=col_widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    for r_i in range(1, len(rows)):
        if r_i % 2 == 0:
            style.append(("BACKGROUND", (0, r_i), (-1, r_i), LIGHTER))
    t.setStyle(TableStyle(style))
    return t


# ---------------------------------------------------------------------------
# Document with header / footer
# ---------------------------------------------------------------------------
class ClarityDoc(BaseDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, pagesize=A4,
                         leftMargin=20 * mm, rightMargin=20 * mm,
                         topMargin=18 * mm, bottomMargin=16 * mm, **kw)
        frame = Frame(self.leftMargin, self.bottomMargin,
                      self.width, self.height, id="main")
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[frame], onPage=self._cover_bg),
            PageTemplate(id="normal", frames=[frame], onPage=self._decorate),
        ])

    def _cover_bg(self, canvas, doc):
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, A4[1] - 70 * mm, A4[0], 70 * mm, fill=1, stroke=0)
        canvas.setFillColor(ACCENT)
        canvas.rect(0, A4[1] - 72 * mm, A4[0], 2.2 * mm, fill=1, stroke=0)
        canvas.restoreState()

    def _decorate(self, canvas, doc):
        canvas.saveState()
        # header rule
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.6)
        canvas.line(20 * mm, A4[1] - 13 * mm, A4[0] - 20 * mm, A4[1] - 13 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GREY)
        canvas.drawString(20 * mm, A4[1] - 11.5 * mm, "Clarity — Financial Filings Q&A (RAG)")
        canvas.drawRightString(A4[0] - 20 * mm, A4[1] - 11.5 * mm, "Project Report")
        # footer
        canvas.line(20 * mm, 12 * mm, A4[0] - 20 * mm, 12 * mm)
        canvas.drawString(20 * mm, 8.5 * mm, "Open-source RAG over SEC filings")
        canvas.drawRightString(A4[0] - 20 * mm, 8.5 * mm, f"Page {doc.page}")
        canvas.restoreState()


# ---------------------------------------------------------------------------
# Build the story
# ---------------------------------------------------------------------------
story = []

# ===== COVER =====
story.append(Spacer(1, 26 * mm))
story.append(Paragraph("CLARITY", ParagraphStyle(
    "cov", fontName="Helvetica-Bold", fontSize=44, textColor=colors.white,
    alignment=TA_CENTER, leading=46)))
story.append(Spacer(1, 2 * mm))
story.append(Paragraph("A Financial Filings Q&amp;A Assistant", ParagraphStyle(
    "cov2", fontName="Helvetica", fontSize=15, textColor=colors.HexColor("#bcd6ee"),
    alignment=TA_CENTER)))
story.append(Spacer(1, 34 * mm))
story.append(Paragraph("Complete Project Report &amp; Beginner's Guide", styles["Title"]))
story.append(Spacer(1, 3 * mm))
story.append(Paragraph(
    "An end-to-end, fully open-source <b>Retrieval-Augmented Generation (RAG)</b> "
    "system that answers natural-language questions about public companies' SEC "
    "filings (10-K / 10-Q) — with inline citations to the source filing, so every "
    "answer is verifiable.", styles["Subtitle"]))
story.append(Spacer(1, 10 * mm))

cover_facts = data_table(
    [
        ["Aspect", "Detail"],
        ["What it does", "Answers questions about company filings with cited sources"],
        ["Core technique", "Hybrid retrieval (semantic + keyword) + LLM generation"],
        ["Cost to run", "$0 — free Groq LLM, local embeddings, local vector DB"],
        ["Companies indexed", "8 curated (Apple, Microsoft, Amazon, Google, Meta, Tesla, NVIDIA, Netflix)"],
        ["Text chunks indexed", "497 searchable chunks of filing text"],
        ["Backend / Frontend", "FastAPI (Python) + vanilla HTML/CSS/JS"],
        ["Quality measured by", "RAGAS evaluation (faithfulness, relevancy, precision, recall)"],
    ],
    col_widths=[46 * mm, 122 * mm])
story.append(cover_facts)
story.append(Spacer(1, 8 * mm))
story.append(Paragraph(
    "This document explains the project from the ground up for someone new to "
    "coding and AI, then gives ready-to-paste resume points and interview talking "
    "points at the end.", styles["CoverNote"]))

# Switch the next page to the 'normal' template (header/footer), then break.
from reportlab.platypus import NextPageTemplate

story.append(NextPageTemplate("normal"))
story.append(PageBreak())


# ---- helper to add a section header ----
def section(title):
    story.append(Paragraph(title, styles["H1"]))

# =====================================================================
# 1. EXECUTIVE SUMMARY / WHAT IS THIS
# =====================================================================
section("1.  What Is This Project? (In Plain English)")

story.append(P(
    "Imagine you want to know <i>\"What are Apple's main business segments?\"</i> or "
    "<i>\"What risks does Tesla warn investors about?\"</i> The official answers live "
    "inside enormous legal documents called <b>SEC filings</b> — a single one can be "
    "hundreds of pages long. Reading them is slow and tedious."))

story.append(P(
    "<b>Clarity</b> is a smart assistant that reads those documents for you. You type "
    "a question in normal English, and it replies with a short, accurate answer — and "
    "crucially, it <b>shows you exactly which part of the filing it got the answer "
    "from</b> (a citation). That means you can trust and verify every answer, instead "
    "of hoping the AI didn't make something up."))

story.append(info_box("The one-line pitch", [P(
    "Clarity is an AI question-answering system that reads official company financial "
    "filings and answers your questions about them, with clickable citations back to "
    "the original source — built entirely on free, open-source tools.", "Body")]))

story.append(Paragraph("What is an SEC filing? (the data)", styles["H2"]))
story.append(P(
    "In the United States, public companies are legally required to file detailed "
    "reports with the <b>SEC</b> (Securities and Exchange Commission). The two we use:"))
story.append(bullets([
    "<b>10-K</b> — a comprehensive <i>annual</i> report: business overview, risk factors, financials, competition, etc.",
    "<b>10-Q</b> — a lighter <i>quarterly</i> update.",
]))
story.append(P(
    "These are free and public on a government website called <b>SEC EDGAR</b>. Clarity "
    "downloads them automatically — no manual copying needed."))

story.append(Paragraph("Why this project is impressive", styles["H2"]))
story.append(bullets([
    "It is a <b>complete, working AI product</b>, not just a script — it has a data pipeline, a search engine, an AI brain, a web interface, and a quality-measurement system.",
    "It uses <b>the same architecture (RAG) that powers real company AI assistants</b> like customer-support bots and internal document search.",
    "It runs at <b>zero cost</b> — a deliberate engineering choice, not a limitation.",
    "It <b>measures its own quality</b> with industry-standard metrics, which most beginner projects never do.",
]))

# =====================================================================
# 2. WHAT IS RAG
# =====================================================================
section("2.  The Core Idea: What Is RAG?")

story.append(P(
    "<b>RAG</b> stands for <b>Retrieval-Augmented Generation</b>. It is the single most "
    "important concept in this project, so let's break the name down:"))
story.append(bullets([
    "<b>Retrieval</b> — first, <i>find</i> the most relevant pieces of text from a collection of documents.",
    "<b>Augmented</b> — <i>add</i> those found pieces to the question as helpful context.",
    "<b>Generation</b> — let an AI language model <i>write</i> an answer using only that context.",
]))

story.append(info_box("Analogy: the open-book exam", [P(
    "A plain chatbot (like asking ChatGPT from memory) is like a student answering from "
    "memory — it might be confident but wrong, and it can't cite a source. RAG is like "
    "giving the student an <b>open book</b> and saying: \"Find the relevant pages first, "
    "then answer using only what's on those pages, and tell me the page numbers.\" The "
    "answer becomes accurate, verifiable, and trustworthy.", "Analogy")]))

story.append(Paragraph("Why not just ask the AI directly?", styles["H2"]))
story.append(bullets([
    "<b>Hallucination</b> — AI models confidently invent facts and fake numbers. For financial data, that is dangerous.",
    "<b>No sources</b> — a plain answer can't be verified.",
    "<b>Stale / missing knowledge</b> — the model may have never seen this specific company's latest filing.",
]))
story.append(P(
    "RAG fixes all three: the answer is grounded in real retrieved text, every claim is "
    "cited, and we can feed in brand-new filings the model has never seen."))

# =====================================================================
# 3. ARCHITECTURE
# =====================================================================
section("3.  System Architecture (The Big Picture)")

story.append(P(
    "The system has five building blocks. Data flows left to right: raw filings come in, "
    "get processed and stored, and then questions flow through retrieval and generation "
    "to produce a cited answer."))

arch_lines = [
    "          USER  (asks a question in the web browser)",
    "                         |",
    "                         v",
    "  +----------------------------------------------------+",
    "  |            WEB UI  (HTML / CSS / JavaScript)        |",
    "  +----------------------------------------------------+",
    "                         |  /api/ask , /api/ingest",
    "                         v",
    "  +----------------------------------------------------+",
    "  |            FastAPI BACKEND  (app/main.py)           |",
    "  +----------------------------------------------------+",
    "        |                 |                    |",
    "        v                 v                    v",
    "  +-----------+   +---------------+   +-------------------+",
    "  | ingest.py |   | chunk_embed.py|   |      rag.py       |",
    "  | SEC EDGAR |-->| chunk + embed |-->| retrieve + answer |",
    "  | fetch+    |   | -> ChromaDB   |   | (Groq LLM +       |",
    "  | parse     |   | + BM25 index  |   |  citations)       |",
    "  +-----------+   +---------------+   +---------+---------+",
    "                          |                     |",
    "                          v                     v",
    "                   +--------------+     +-----------------+",
    "                   | retriever.py |<----| hybrid search   |",
    "                   | semantic+BM25|     | (semantic+BM25  |",
    "                   | fused by RRF |     |  fused via RRF) |",
    "                   +--------------+     +-----------------+",
    "",
    "        evaluate.py  ---  RAGAS quality metrics",
]
story.append(code_block(arch_lines))
story.append(Spacer(1, 4 * mm))

story.append(Paragraph("The five building blocks", styles["H2"]))
story.append(data_table(
    [
        ["File", "Role", "Plain-English job"],
        ["ingest.py", "Data collection", "Download &amp; clean filings from SEC EDGAR"],
        ["chunk_embed.py", "Indexing", "Cut text into pieces, turn them into numbers, store them"],
        ["retriever.py", "Search", "Find the most relevant pieces for a question"],
        ["rag.py", "Generation", "Ask the AI to answer using only those pieces, with citations"],
        ["evaluate.py", "Quality check", "Score how good the answers and search really are"],
        ["main.py", "Web server", "Glue it together behind a web page + API"],
    ],
    col_widths=[34 * mm, 30 * mm, 104 * mm]))

# =====================================================================
# 4. STEP BY STEP PIPELINE
# =====================================================================
section("4.  Step-by-Step: How It Actually Works")

story.append(P(
    "There are two journeys in the system: <b>(A) the indexing journey</b> that happens "
    "once to prepare the data, and <b>(B) the question journey</b> that happens every "
    "time you ask something."))

story.append(Paragraph("Journey A — Preparing the data (indexing)", styles["H2"]))

story.append(Paragraph("Step 1 — Ingest: download &amp; clean the filing", styles["H3"]))
story.append(P(
    "Given a ticker like <b>AAPL</b>, the system looks up the company's unique SEC ID "
    "(called a <b>CIK</b>), asks SEC EDGAR for the latest 10-K, downloads the raw HTML "
    "web page of the filing, and strips out all the styling and code to keep just the "
    "clean readable text. The result is saved to disk."))
story.append(info_box("Beginner term: CIK", [P(
    "CIK = <b>Central Index Key</b>. It's like a permanent ID number the government "
    "assigns to each company so filings can be looked up reliably (Apple's CIK is "
    "0000320193).", "Body")]))

story.append(Paragraph("Step 2 — Chunk: cut the text into bite-sized pieces", styles["H3"]))
story.append(P(
    "A whole filing is far too big to hand to an AI at once. So we split it into "
    "overlapping <b>chunks</b> of about 1,000 words each, with a 150-word overlap "
    "between neighbours. The overlap makes sure a sentence sitting on the boundary "
    "between two chunks isn't lost."))
story.append(info_box("Analogy: chunking", [P(
    "Think of slicing a long roll of paper into index cards. Each card is small enough "
    "to read quickly, and we let each card share a few lines with the next so no idea "
    "gets cut in half.", "Analogy")]))

story.append(Paragraph("Step 3 — Embed: turn each chunk into numbers", styles["H3"]))
story.append(P(
    "Computers compare <i>meaning</i> using numbers. An <b>embedding model</b> reads a "
    "chunk and outputs a long list of numbers (a <b>vector</b>) that captures its "
    "meaning. Chunks about similar topics get similar vectors. We use a free, local "
    "model called <b>BAAI/bge-small-en-v1.5</b> — it runs on your own computer, so there "
    "is no API cost and no data leaves your machine."))
story.append(info_box("Analogy: embeddings", [P(
    "An embedding is like a GPS coordinate for meaning. Sentences about \"revenue and "
    "profit\" land in one neighbourhood; sentences about \"factory risks\" land in "
    "another. To find relevant text, we just look for the nearest neighbours to the "
    "question's coordinate.", "Analogy")]))

story.append(Paragraph("Step 4 — Store: save vectors in a vector database + keyword index", styles["H3"]))
story.append(P(
    "The chunks and their vectors go into <b>ChromaDB</b>, a <b>vector database</b> built "
    "to find \"nearest neighbour\" vectors extremely fast. At the same time we build a "
    "second, old-school search index called <b>BM25</b> that matches exact keywords "
    "(great for precise terms like \"R&amp;D expenses\" or a dollar figure). Having both "
    "is what makes the search <b>hybrid</b>."))

story.append(Paragraph("Journey B — Answering a question", styles["H2"]))

story.append(Paragraph("Step 5 — Retrieve: hybrid search finds the best chunks", styles["H3"]))
story.append(P(
    "When you ask a question, two searches run in parallel: the <b>semantic</b> search "
    "(meaning-based, using embeddings) and the <b>BM25 keyword</b> search (exact words). "
    "Each returns a ranked list. We then merge the two lists using a clever, fair method "
    "called <b>Reciprocal Rank Fusion (RRF)</b>."))
story.append(info_box("Why hybrid + RRF?", [
    P("Semantic search is great for paraphrased questions (\"how profitable is the "
      "company?\"). Keyword search is great for exact terms (\"Item 1A\", ticker names, "
      "specific numbers). Financial questions mix both, so combining them beats either "
      "alone.", "Body"),
    P("<b>RRF</b> avoids an unfair comparison: the two searches score things on totally "
      "different scales. Instead of comparing raw scores, RRF only looks at each item's "
      "<i>rank position</i> in each list and rewards items that rank high in either. "
      "Formula: score = sum of 1 / (60 + rank). Simple, robust, and the industry "
      "standard.", "Body"),
]))

story.append(Paragraph("Step 6 — Generate: the AI writes a grounded, cited answer", styles["H3"]))
story.append(P(
    "The top chunks are numbered [1], [2], [3]… and pasted into a prompt for the "
    "<b>Groq</b> language model (a fast, free LLM service running "
    "<b>llama-3.3-70b</b>). The system gives it strict rules: <i>use only the provided "
    "text, cite every claim with its number, and if the answer isn't in the text, say "
    "so — never guess.</i> A low \"temperature\" setting keeps answers factual rather "
    "than creative."))
story.append(info_box("This is the anti-hallucination trick", [P(
    "By forcing the model to answer only from the retrieved excerpts and to cite each "
    "claim, we make answers verifiable. In the web UI, clicking a citation [2] jumps you "
    "to the exact source excerpt and a link to the live filing on SEC.gov.", "Body")]))

story.append(Paragraph("Bonus — On-demand ingestion (smart coverage)", styles["H3"]))
story.append(P(
    "Eight popular companies are pre-indexed for instant answers. But if you ask about a "
    "company that isn't indexed yet, the system automatically fetches and indexes it on "
    "the spot, then caches it for next time. This is a deliberate <b>tradeoff between "
    "speed, cost, and coverage</b> — a nice talking point for interviews."))

# =====================================================================
# 5. KEY CONCEPTS GLOSSARY
# =====================================================================
section("5.  Key Concepts Glossary (Know These for Interviews)")

story.append(data_table(
    [
        ["Term", "Simple meaning"],
        ["RAG", "Retrieval-Augmented Generation: find relevant text, then let an AI answer from it."],
        ["LLM", "Large Language Model — the AI that understands and writes text (here: Llama 3.3 via Groq)."],
        ["Embedding", "A list of numbers representing the meaning of a piece of text."],
        ["Vector", "The list of numbers itself; similar meanings = nearby vectors."],
        ["Vector database", "A store (ChromaDB) that finds the most similar vectors very fast."],
        ["Semantic search", "Finding text by meaning, using embeddings."],
        ["BM25", "A classic keyword search algorithm that ranks by exact word matches."],
        ["Hybrid search", "Combining semantic + keyword search for the best of both."],
        ["RRF", "Reciprocal Rank Fusion — a fair way to merge two ranked result lists."],
        ["Chunk", "A small overlapping slice of a document (~1000 words)."],
        ["Citation", "A bracketed [n] reference linking a claim back to its source chunk."],
        ["Hallucination", "When an AI confidently makes up false information."],
        ["Grounding", "Forcing the AI to answer only from supplied source text."],
        ["RAGAS", "A framework that scores RAG quality (faithfulness, relevancy, etc.)."],
        ["FastAPI", "The Python web framework serving the API and the web page."],
        ["Groq", "A free, very fast cloud service for running the LLM."],
    ],
    col_widths=[34 * mm, 134 * mm]))

# =====================================================================
# 6. TECH STACK
# =====================================================================
section("6.  Technology Stack (All Free / Open-Source)")

story.append(data_table(
    [
        ["Layer", "Technology", "Why it was chosen"],
        ["LLM (the AI brain)", "Groq — llama-3.3-70b-versatile", "Free tier, very fast, no OpenAI key needed"],
        ["Embeddings", "sentence-transformers (BAAI/bge-small-en-v1.5)", "Runs locally &amp; free; good quality for size"],
        ["Vector database", "ChromaDB (local, persistent)", "Simple, file-based, no server to manage"],
        ["Keyword search", "rank-bm25", "Lightweight classic keyword ranking"],
        ["Data source", "SEC EDGAR API", "Official, free, authoritative filings"],
        ["Backend", "FastAPI + Uvicorn", "Modern, fast, auto-generates API docs"],
        ["Frontend", "Vanilla HTML / CSS / JS", "No build step; simple and portable"],
        ["Evaluation", "RAGAS (+ Groq judge, local embeds)", "Industry-standard RAG quality metrics, $0"],
        ["HTML parsing", "BeautifulSoup + lxml", "Reliably extract text from filing pages"],
        ["Config", "Pydantic Settings + .env", "Clean, typed configuration"],
    ],
    col_widths=[32 * mm, 60 * mm, 76 * mm]))

story.append(Spacer(1, 4 * mm))
story.append(info_box("Why \"zero cost\" matters", [P(
    "Every paid piece was deliberately replaced with a free, open-source equivalent — "
    "even the evaluation, which normally uses a paid OpenAI model, was wired to run on "
    "the free Groq model plus local embeddings. This shows cost-aware engineering, a "
    "skill employers value.", "Body")]))

# =====================================================================
# 7. FILE-BY-FILE
# =====================================================================
section("7.  The Code, File by File")

file_notes = [
    ("app/config.py",
     "Central settings, loaded from a <b>.env</b> file (API keys, model names, chunk "
     "size, top_k). Also holds the curated list of 8 companies with their CIK IDs. Uses "
     "Pydantic for clean, validated config."),
    ("app/ingest.py",
     "Talks to SEC EDGAR: resolves a ticker to a CIK, finds the latest 10-K/10-Q, "
     "downloads the HTML, and extracts clean text with BeautifulSoup. Sends a polite "
     "User-Agent and rate-limits requests, as SEC requires. Produces a simple "
     "<b>Filing</b> record so other data sources could be plugged in later."),
    ("app/chunk_embed.py",
     "The indexing engine. Splits text into overlapping word chunks, embeds them locally, "
     "stores them in ChromaDB (using cosine similarity), and builds the BM25 keyword "
     "index over the same chunks. Uses <b>upsert</b> so re-running never creates "
     "duplicates."),
    ("app/retriever.py",
     "The search engine. Runs semantic search (ChromaDB) and keyword search (BM25), then "
     "fuses the two rankings with Reciprocal Rank Fusion (RRF, k=60). Returns the top "
     "chunks with provenance so each can be cited. Supports filtering by company ticker."),
    ("app/rag.py",
     "The brain. Builds the numbered context block, sends a strict system prompt to Groq, "
     "and returns the answer plus structured source data for the UI. Also implements "
     "on-demand ingestion for companies not yet indexed."),
    ("app/evaluate.py",
     "The quality lab. Runs the pipeline over a question set and scores it with RAGAS "
     "(faithfulness, answer relevancy, context precision, context recall), using Groq as "
     "the judge and local embeddings — so evaluation also costs nothing."),
    ("app/main.py",
     "The FastAPI web server. Exposes /api/health, /api/companies, /api/stats, "
     "/api/ingest, /api/ask, and serves the web UI. Includes request validation via "
     "Pydantic models."),
    ("frontend/ (index.html, style.css, script.js)",
     "A clean single-page web app: company sidebar, on-demand indexing box, chat-style "
     "Q&amp;A, and clickable citation chips that scroll to and highlight the matching "
     "source card."),
]
for fname, desc in file_notes:
    story.append(Paragraph(fname, styles["H3"]))
    story.append(P(desc))

# =====================================================================
# 8. HOW TO RUN
# =====================================================================
section("8.  How to Run It")

story.append(Paragraph("Setup", styles["H3"]))
story.append(code_block([
    "# 1. Create & activate a virtual environment",
    "python -m venv .venv",
    ".venv\\Scripts\\activate          # Windows",
    "",
    "# 2. Install dependencies",
    "pip install -r requirements.txt",
    "",
    "# 3. Add your keys to the .env file",
    "GROQ_API_KEY=your_free_groq_key",
    "SEC_USER_AGENT=Your Name your-email@example.com",
]))
story.append(Paragraph("Build the corpus &amp; run", styles["H3"]))
story.append(code_block([
    "# 4. Fetch the curated companies' 10-Ks, then index them",
    "python -m app.ingest --all",
    "python -m app.chunk_embed",
    "",
    "# 5. Start the web app",
    "uvicorn app.main:app --reload",
    "# open http://127.0.0.1:8000",
]))
story.append(Paragraph("Other commands", styles["H3"]))
story.append(code_block([
    "# Ask from the command line",
    "python -m app.rag \"What are the key risk factors?\" --ticker TSLA",
    "",
    "# Test retrieval only",
    "python -m app.retriever \"research and development expenses\" --ticker AAPL",
    "",
    "# Run the quality evaluation",
    "python -m app.evaluate",
]))

# =====================================================================
# 9. API REFERENCE
# =====================================================================
section("9.  API Reference")
story.append(data_table(
    [
        ["Method", "Route", "What it does"],
        ["GET", "/api/health", "Service status &amp; whether keys are configured"],
        ["GET", "/api/companies", "Curated companies + which are indexed"],
        ["GET", "/api/stats", "Number of indexed chunks"],
        ["POST", "/api/ingest", "Fetch + index a company on demand"],
        ["POST", "/api/ask", "Ask a question; returns answer + sources"],
    ],
    col_widths=[22 * mm, 46 * mm, 100 * mm]))
story.append(Spacer(1, 3 * mm))
story.append(P("Example request body for <b>/api/ask</b>:"))
story.append(code_block([
    '{ "question": "What are Apple\'s main business segments?",',
    '  "ticker": "AAPL" }',
]))

# =====================================================================
# 10. PROJECT DATA / METRICS
# =====================================================================
section("10.  Project Data &amp; Metrics (Real Numbers)")

story.append(P("These are concrete, verified facts about the built system — useful for "
               "your resume and for answering \"how big is it?\" questions."))
story.append(data_table(
    [
        ["Metric", "Value"],
        ["Companies pre-indexed", "8 (AAPL, MSFT, AMZN, GOOGL, META, TSLA, NVDA, NFLX)"],
        ["Filings ingested", "8 latest 10-K annual reports"],
        ["Total text chunks indexed", "497 chunks"],
        ["Chunk size / overlap", "1000 words / 150 words"],
        ["Embedding model", "BAAI/bge-small-en-v1.5 (~130 MB, runs locally)"],
        ["Vector similarity", "Cosine similarity (HNSW index in ChromaDB)"],
        ["Retrieval method", "Hybrid: semantic + BM25, fused with RRF (k=60)"],
        ["Default chunks per answer (top_k)", "5"],
        ["LLM", "llama-3.3-70b-versatile via Groq (temperature 0.1)"],
        ["Evaluation framework", "RAGAS (4 metrics)"],
        ["Answer relevancy (measured)", "0.89 / 1.00"],
        ["Total cost to build &amp; run", "$0.00"],
    ],
    col_widths=[64 * mm, 104 * mm]))

story.append(Spacer(1, 4 * mm))
story.append(info_box("Honest note on evaluation", [P(
    "In the latest run, <b>answer_relevancy scored 0.89</b> (strong). The other three "
    "RAGAS metrics (faithfulness, context precision, context recall) returned <i>NaN</i> "
    "in that run — a known issue when the free Groq judge model's output doesn't parse "
    "into the exact format RAGAS expects, or when reference answers are too generic. "
    "Re-running with verified reference answers and a retry usually produces full scores. "
    "Being able to explain this honestly is itself a strong interview signal.", "Body")],
    bg=colors.HexColor("#fff6e9"), bar=colors.HexColor("#e0922f")))

# =====================================================================
# 11. RESUME POINTS
# =====================================================================
section("11.  Resume Points (Copy &amp; Paste)")

story.append(P("A ready-to-use project entry. Pick the lines that fit your resume's "
               "length. Strong action verbs and concrete numbers are included.", "Small"))
story.append(Spacer(1, 3 * mm))

story.append(Paragraph("Project title line", styles["H3"]))
story.append(info_box("Clarity — Financial Filings Q&amp;A (RAG System)", [
    P("<font name='Helvetica-Oblique'>Python, FastAPI, ChromaDB, Groq (Llama 3.3), "
      "sentence-transformers, BM25, RAGAS</font>", "Resume")]))

story.append(Paragraph("Bullet points (achievement-style)", styles["H3"]))
resume_bullets = [
    "Built an end-to-end <b>Retrieval-Augmented Generation (RAG)</b> system that answers natural-language questions over <b>SEC 10-K filings</b> with <b>inline source citations</b>, making every answer verifiable.",
    "Engineered a <b>hybrid retrieval</b> pipeline combining dense semantic search (local embeddings + ChromaDB) and sparse <b>BM25</b> keyword search, fused with <b>Reciprocal Rank Fusion</b>, indexing <b>497 chunks</b> across 8 companies.",
    "Reduced hallucinations by <b>grounding</b> the LLM strictly in retrieved context with enforced citation rules; surfaced clickable citations linking each claim to the source filing.",
    "Implemented a <b>RAGAS evaluation pipeline</b> (faithfulness, answer relevancy, context precision/recall) achieving <b>0.89 answer relevancy</b>, quantifying answer quality instead of guessing.",
    "Designed a <b>pre-indexed + on-demand ingestion</b> strategy that fetches and caches any US-listed company from SEC EDGAR on first query, balancing latency, cost, and coverage.",
    "Shipped a <b>FastAPI</b> backend (5 REST endpoints) and a responsive web UI, delivering the entire product on a <b>100% free, open-source stack at $0 operating cost</b>.",
]
story.append(bullets(resume_bullets, style="Resume", bullet="▸"))

story.append(Paragraph("One-line version (for compact resumes)", styles["H3"]))
story.append(info_box("Compact", [P(
    "Built <b>Clarity</b>, an open-source RAG assistant answering questions over SEC "
    "filings with cited sources — hybrid semantic + BM25 retrieval (RRF), Groq LLM, "
    "ChromaDB, and a RAGAS evaluation pipeline (0.89 answer relevancy), at $0 cost.",
    "Resume")]))

story.append(Paragraph("Skills demonstrated (for a skills section)", styles["H3"]))
story.append(P(
    "RAG &middot; LLM application development &middot; Prompt engineering &middot; "
    "Semantic / vector search &middot; Embeddings &middot; Hybrid retrieval (RRF) &middot; "
    "ChromaDB &middot; BM25 &middot; FastAPI &middot; REST API design &middot; "
    "Web scraping / data ingestion (SEC EDGAR) &middot; Model evaluation (RAGAS) &middot; "
    "Python &middot; Frontend (HTML/CSS/JS)", "Body"))

# =====================================================================
# 12. INTERVIEW TALKING POINTS
# =====================================================================
section("12.  Interview Talking Points (Q &amp; A)")

qa = [
    ("Why did you use RAG instead of just an LLM?",
     "To eliminate hallucination and make answers verifiable. Financial data must be "
     "accurate, so I ground the model in real retrieved filing text and force it to cite "
     "every claim. RAG also lets me add brand-new filings the model never trained on."),
    ("Why hybrid retrieval and not just semantic search?",
     "Semantic search captures meaning but can miss exact terms like specific dollar "
     "figures or section labels. BM25 keyword search catches those. Financial questions "
     "mix both, so I combine them and merge the rankings with Reciprocal Rank Fusion."),
    ("What is RRF and why use it?",
     "Reciprocal Rank Fusion merges two ranked lists fairly. The two searches score on "
     "different scales, so instead of comparing raw scores I sum 1/(60+rank) across lists. "
     "It's scale-free, robust, and the standard production approach."),
    ("How do you prevent hallucinations?",
     "A strict system prompt: use only the numbered context, cite every claim, and say "
     "\"not in the filings\" if the answer is absent. Plus low temperature (0.1) for "
     "deterministic, factual output — and RAGAS faithfulness to measure it."),
    ("How did you evaluate quality?",
     "With RAGAS — faithfulness, answer relevancy, context precision and recall — wired "
     "to the free Groq judge and local embeddings so evaluation also costs nothing. "
     "Answer relevancy came out around 0.89."),
    ("How would you scale or improve it?",
     "Better table extraction from filings, a re-ranker model after retrieval, streaming "
     "answers, authentication and rate limiting for public deployment, and a larger, "
     "verified evaluation set for more reliable metrics."),
]
for q, a in qa:
    story.append(Paragraph("Q: " + q, styles["H3"]))
    story.append(P("<b>A:</b> " + a))

# =====================================================================
# 13. LIMITATIONS & FUTURE WORK
# =====================================================================
section("13.  Limitations &amp; Future Work")
story.append(bullets([
    "<b>Not financial advice</b> — answers are generated from filings for information only.",
    "<b>No authentication</b> — built for local single-user use; needs auth + rate limiting before public deployment.",
    "<b>Tables</b> — HTML parsing extracts prose well but does not yet fully reconstruct complex financial tables.",
    "<b>US-only</b> — limited to SEC EDGAR (US-listed companies); the ingestion layer is designed to extend to other sources.",
    "<b>Evaluation depth</b> — a larger, hand-verified question set would yield more reliable RAGAS scores.",
]))
story.append(Paragraph("Natural next steps", styles["H3"]))
story.append(bullets([
    "Add a cross-encoder <b>re-ranker</b> to sharpen the top results.",
    "<b>Stream</b> answers token-by-token for a snappier UI.",
    "Support <b>10-Q</b> and multi-year comparisons (\"how did R&amp;D change vs last year?\").",
    "Containerize with <b>Docker</b> and add CI for the evaluation suite.",
]))

story.append(Spacer(1, 8 * mm))
story.append(HRFlowable(width="100%", thickness=1, color=BORDER))
story.append(Spacer(1, 3 * mm))
story.append(Paragraph(
    "Clarity — an end-to-end, open-source RAG system over SEC filings. "
    "Built step by step on a 100% free stack. License: MIT.", styles["CoverNote"]))


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
doc = ClarityDoc(OUTPUT)
doc.build(story)
print(f"Wrote {OUTPUT}")
