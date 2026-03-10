#!/usr/bin/env python3
"""
Website Deployment Guide — PDF Generator
Generates a professionally designed, dark-themed PDF using reportlab + matplotlib.
"""

import os, io, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, KeepTogether, Flowable,
)
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ─── COLORS ────────────────────────────────────────────────────────────────────
BG         = "#0D1117"
CARD_BG    = "#161B22"
CARD_BG2   = "#1C2333"
TEXT_WHITE = "#E6EDF3"
TEXT_MUTED = "#8B949E"
BLUE       = "#2563EB"
CYAN       = "#06B6D4"
GREEN      = "#10B981"
ORANGE     = "#F59E0B"
RED        = "#EF4444"
PURPLE     = "#8B5CF6"

PAGE_W, PAGE_H = A4
LEFT_M   = 22 * mm
RIGHT_M  = 18 * mm
TOP_M    = 20 * mm
BOTTOM_M = 22 * mm
CONTENT_W = PAGE_W - LEFT_M - RIGHT_M

ACCENT_BAR_W = 4 * mm
TOP_BAR_H    = 3 * mm

SECTION_COLORS = [
    BLUE, CYAN, GREEN, ORANGE, RED, PURPLE,
    BLUE, CYAN, GREEN, ORANGE, RED, PURPLE,
]

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PDF = os.path.join(OUTPUT_DIR, "Website_Deployment_Guide.pdf")

# ─── STYLES ────────────────────────────────────────────────────────────────────

def make_styles():
    s = {}
    s["title"] = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=36,
        leading=44, textColor=HexColor(TEXT_WHITE), alignment=TA_CENTER)
    s["subtitle"] = ParagraphStyle("subtitle", fontName="Helvetica", fontSize=16,
        leading=22, textColor=HexColor(TEXT_MUTED), alignment=TA_CENTER)
    s["heading1"] = ParagraphStyle("heading1", fontName="Helvetica-Bold", fontSize=24,
        leading=30, textColor=HexColor(TEXT_WHITE), spaceBefore=16, spaceAfter=10)
    s["heading2"] = ParagraphStyle("heading2", fontName="Helvetica-Bold", fontSize=17,
        leading=23, textColor=HexColor(CYAN), spaceBefore=12, spaceAfter=7)
    s["heading3"] = ParagraphStyle("heading3", fontName="Helvetica-Bold", fontSize=14,
        leading=19, textColor=HexColor(GREEN), spaceBefore=10, spaceAfter=5)
    s["body"] = ParagraphStyle("body", fontName="Helvetica", fontSize=12,
        leading=17, textColor=HexColor(TEXT_WHITE), spaceBefore=3, spaceAfter=5)
    s["body_muted"] = ParagraphStyle("body_muted", fontName="Helvetica", fontSize=11,
        leading=15, textColor=HexColor(TEXT_MUTED), spaceBefore=3, spaceAfter=5)
    s["code"] = ParagraphStyle("code", fontName="Courier", fontSize=10,
        leading=14, textColor=HexColor(GREEN), spaceBefore=0, spaceAfter=0,
        leftIndent=10, rightIndent=10)
    s["code_comment"] = ParagraphStyle("code_comment", fontName="Courier", fontSize=10,
        leading=14, textColor=HexColor(TEXT_MUTED), spaceBefore=0, spaceAfter=0,
        leftIndent=10, rightIndent=10)
    s["table_header"] = ParagraphStyle("table_header", fontName="Helvetica-Bold",
        fontSize=11, leading=15, textColor=white, alignment=TA_CENTER)
    s["table_cell"] = ParagraphStyle("table_cell", fontName="Helvetica", fontSize=10,
        leading=14, textColor=HexColor(TEXT_WHITE), alignment=TA_CENTER)
    s["table_cell_left"] = ParagraphStyle("table_cell_left", fontName="Helvetica",
        fontSize=10, leading=14, textColor=HexColor(TEXT_WHITE), alignment=TA_LEFT)
    s["table_cell_code"] = ParagraphStyle("table_cell_code", fontName="Courier",
        fontSize=9, leading=12, textColor=HexColor(GREEN), alignment=TA_LEFT)
    s["tip_text"] = ParagraphStyle("tip_text", fontName="Helvetica", fontSize=11,
        leading=15, textColor=HexColor(GREEN), spaceBefore=3, spaceAfter=3,
        leftIndent=12, rightIndent=12)
    s["footer"] = ParagraphStyle("footer", fontName="Helvetica", fontSize=8,
        leading=11, textColor=HexColor(TEXT_MUTED), alignment=TA_CENTER)
    return s

STYLES = make_styles()

# ─── HELPER: escape for XML ────────────────────────────────────────────────────
def esc(text):
    """Escape < > & for reportlab Paragraph XML."""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# ─── FLOWABLES ─────────────────────────────────────────────────────────────────

class ColoredRect(Flowable):
    """A colored rectangle flowable (for code-block backgrounds, tip boxes, etc.)."""
    def __init__(self, width, height, color, radius=4):
        super().__init__()
        self.width = width
        self.height = height
        self.color = HexColor(color) if isinstance(color, str) else color
        self.radius = radius

    def draw(self):
        self.canv.setFillColor(self.color)
        self.canv.roundRect(0, 0, self.width, self.height, self.radius, fill=1, stroke=0)

class CodeBlock(Flowable):
    """Render a code block with dark background, green text, and gray comments."""
    def __init__(self, lines, width=None):
        super().__init__()
        self.lines = lines
        self.block_width = width or CONTENT_W
        self.line_height = 14
        self.padding = 12
        self.height = self.padding * 2 + self.line_height * len(lines)
        self.width = self.block_width

    def wrap(self, availWidth, availHeight):
        self.block_width = min(self.block_width, availWidth)
        self.width = self.block_width
        return (self.width, self.height)

    def draw(self):
        c = self.canv
        # Background
        c.setFillColor(HexColor(CARD_BG))
        c.roundRect(0, 0, self.block_width, self.height, 5, fill=1, stroke=0)
        # Left accent
        c.setFillColor(HexColor(GREEN))
        c.roundRect(0, 0, 3, self.height, 1, fill=1, stroke=0)

        y = self.height - self.padding - self.line_height + 3
        for line in self.lines:
            stripped = line.strip()
            if stripped.startswith("#"):
                c.setFillColor(HexColor(TEXT_MUTED))
            else:
                c.setFillColor(HexColor(GREEN))
            c.setFont("Courier", 10)
            # Truncate very long lines
            display_line = esc(line)
            # Use drawString (no XML parsing)
            safe_line = line.replace("&", "&").replace("<", "<").replace(">", ">")
            c.drawString(self.padding + 6, y, safe_line[:95])
            y -= self.line_height


class TipBox(Flowable):
    """A green-tinted tip box."""
    def __init__(self, text, width=None):
        super().__init__()
        self.text = text
        self.box_width = width or CONTENT_W
        self.line_height = 15
        self.padding = 12
        self.lines = textwrap.wrap(text, width=90)
        self.height = self.padding * 2 + self.line_height * max(len(self.lines), 1)
        self.width = self.box_width

    def wrap(self, availWidth, availHeight):
        self.box_width = min(self.box_width, availWidth)
        self.width = self.box_width
        self.lines = textwrap.wrap(self.text, width=int(self.box_width / 5.5))
        self.height = self.padding * 2 + self.line_height * max(len(self.lines), 1)
        return (self.width, self.height)

    def draw(self):
        c = self.canv
        # Background
        c.setFillColor(HexColor("#0D2818"))
        c.roundRect(0, 0, self.box_width, self.height, 5, fill=1, stroke=0)
        # Left accent
        c.setFillColor(HexColor(GREEN))
        c.roundRect(0, 0, 3, self.height, 1, fill=1, stroke=0)
        # Checkmark
        c.setFont("Helvetica-Bold", 12)
        c.setFillColor(HexColor(GREEN))
        c.drawString(self.padding + 4, self.height - self.padding - 12, "TIP")
        # Text
        c.setFont("Helvetica", 11)
        y = self.height - self.padding - 10
        for i, line in enumerate(self.lines):
            if i == 0:
                c.drawString(self.padding + 30, y, line)
            else:
                c.drawString(self.padding + 6, y, line)
            y -= self.line_height


# ─── CHARTS (matplotlib) ──────────────────────────────────────────────────────

def create_flowchart():
    """Create horizontal deployment flow chart using matplotlib."""
    fig, ax = plt.subplots(figsize=(7.5, 1.6), facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2)
    ax.axis("off")

    steps = [
        ("Server\nSetup", BLUE),
        ("Install\nServer", CYAN),
        ("Deploy\nCode", GREEN),
        ("Configure\nDB", ORANGE),
        ("SSL +\nDomain", PURPLE),
    ]

    box_w, box_h = 1.5, 1.0
    gap = 0.5
    start_x = (10 - (len(steps) * box_w + (len(steps) - 1) * gap)) / 2
    y_center = 1.0

    for i, (label, color) in enumerate(steps):
        x = start_x + i * (box_w + gap)
        rect = FancyBboxPatch((x, y_center - box_h / 2), box_w, box_h,
            boxstyle="round,pad=0.1", facecolor=color, edgecolor="none", alpha=0.85)
        ax.add_patch(rect)
        ax.text(x + box_w / 2, y_center, label,
            ha="center", va="center", fontsize=11, fontweight="bold", color="white")

        # Arrow
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + box_w + gap * 0.15, y_center),
                xytext=(x + box_w + 0.02, y_center),
                arrowprops=dict(arrowstyle="->", color="#8B949E", lw=2))

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight",
        facecolor=BG, edgecolor="none", pad_inches=0.1)
    plt.close(fig)
    buf.seek(0)
    return buf


def create_bar_chart():
    """Create server comparison bar chart."""
    fig, ax = plt.subplots(figsize=(5.5, 2.8), facecolor=BG)
    ax.set_facecolor(CARD_BG)

    servers = ["Apache", "Nginx", "LiteSpeed"]
    values = [15000, 25000, 35000]
    colors = [RED, CYAN, GREEN]

    bars = ax.bar(servers, values, color=colors, width=0.5, edgecolor="none", alpha=0.9)

    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 800,
            f"{val:,}", ha="center", va="bottom", fontsize=11,
            fontweight="bold", color="#E6EDF3")

    ax.set_ylabel("Requests / Second", fontsize=11, color="#8B949E", labelpad=8)
    ax.set_title("Web Server Performance Comparison", fontsize=14,
        fontweight="bold", color="#E6EDF3", pad=12)
    ax.tick_params(colors="#8B949E", labelsize=11)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("#30363D")
    ax.spines["left"].set_color("#30363D")
    ax.set_ylim(0, 42000)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x):,}"))

    fig.tight_layout(pad=1)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight",
        facecolor=BG, edgecolor="none", pad_inches=0.2)
    plt.close(fig)
    buf.seek(0)
    return buf


# ─── PAGE BACKGROUNDS ─────────────────────────────────────────────────────────

current_section_idx = [0]   # mutable to allow closure modification

def draw_background(canvas, doc, is_first=False):
    """Draw dark background, accent bars, and footer on every page."""
    canvas.saveState()
    # Full page dark background
    canvas.setFillColor(HexColor(BG))
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    idx = current_section_idx[0] % len(SECTION_COLORS)
    accent_color = SECTION_COLORS[idx]

    # Left accent bar
    canvas.setFillColor(HexColor(accent_color))
    canvas.rect(0, 0, ACCENT_BAR_W, PAGE_H, fill=1, stroke=0)

    # Top color bar
    canvas.setFillColor(HexColor(accent_color))
    canvas.rect(0, PAGE_H - TOP_BAR_H, PAGE_W, TOP_BAR_H, fill=1, stroke=0)

    # Footer
    page_num = canvas.getPageNumber()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(HexColor(TEXT_MUTED))
    canvas.drawCentredString(PAGE_W / 2, 10 * mm,
        f"Website Deployment Guide  |  Page {page_num}")

    # Subtle line above footer
    canvas.setStrokeColor(HexColor("#30363D"))
    canvas.setLineWidth(0.5)
    canvas.line(LEFT_M, 16 * mm, PAGE_W - RIGHT_M, 16 * mm)

    canvas.restoreState()


def on_first_page(canvas, doc):
    draw_background(canvas, doc, is_first=True)


def on_later_pages(canvas, doc):
    draw_background(canvas, doc, is_first=False)


# ─── TABLE HELPERS ─────────────────────────────────────────────────────────────

def make_dark_table(headers, rows, col_widths=None, header_color=BLUE):
    """Build a Table with dark styling."""
    hdr = [Paragraph(esc(h), STYLES["table_header"]) for h in headers]
    data = [hdr]
    for row in rows:
        data.append([Paragraph(esc(c), STYLES["table_cell"]) for c in row])

    if col_widths is None:
        n = len(headers)
        col_widths = [CONTENT_W / n] * n

    t = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(header_color)),
        ("BACKGROUND", (0, 1), (-1, -1), HexColor(CARD_BG)),
        ("TEXTCOLOR", (0, 0), (-1, -1), HexColor(TEXT_WHITE)),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 11),
        ("FONTSIZE", (0, 1), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#30363D")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
    ]
    # Alternate row colors
    for i in range(1, len(data)):
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), HexColor(CARD_BG2)))

    t.setStyle(TableStyle(style_cmds))
    return t


def make_left_aligned_table(headers, rows, col_widths=None, header_color=BLUE):
    """Build a Table with left-aligned cells (for code / troubleshooting)."""
    hdr = [Paragraph(esc(h), STYLES["table_header"]) for h in headers]
    data = [hdr]
    for row in rows:
        cells = []
        for j, c in enumerate(row):
            if j == 0:
                cells.append(Paragraph(esc(c), STYLES["table_cell_left"]))
            else:
                cells.append(Paragraph(esc(c), STYLES["table_cell_code"]))
        data.append(cells)

    if col_widths is None:
        n = len(headers)
        col_widths = [CONTENT_W / n] * n

    t = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(header_color)),
        ("BACKGROUND", (0, 1), (-1, -1), HexColor(CARD_BG)),
        ("TEXTCOLOR", (0, 0), (-1, -1), HexColor(TEXT_WHITE)),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 11),
        ("FONTSIZE", (0, 1), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("ALIGN", (0, 1), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#30363D")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), HexColor(CARD_BG2)))
    t.setStyle(TableStyle(style_cmds))
    return t


# ─── CODE BLOCK HELPER ────────────────────────────────────────────────────────

def code(lines):
    """Shortcut to create a CodeBlock from a list of strings."""
    return CodeBlock(lines)


def section_heading(text, color=None):
    """Section heading with color."""
    style = ParagraphStyle("sh", parent=STYLES["heading1"],
        textColor=HexColor(color) if color else HexColor(TEXT_WHITE))
    return Paragraph(esc(text), style)


def sub_heading(text):
    return Paragraph(esc(text), STYLES["heading2"])


def sub_heading3(text):
    return Paragraph(esc(text), STYLES["heading3"])


def body(text):
    return Paragraph(text, STYLES["body"])  # text already escaped by caller


def body_esc(text):
    return Paragraph(esc(text), STYLES["body"])


def muted(text):
    return Paragraph(esc(text), STYLES["body_muted"])


def sp(h=6):
    return Spacer(1, h)


# ══════════════════════════════════════════════════════════════════════════════
# BUILD DOCUMENT
# ══════════════════════════════════════════════════════════════════════════════

def build_pdf():
    doc = SimpleDocTemplate(
        OUTPUT_PDF,
        pagesize=A4,
        leftMargin=LEFT_M,
        rightMargin=RIGHT_M,
        topMargin=TOP_M,
        bottomMargin=BOTTOM_M,
        title="Website Deployment Guide",
        author="DevOps Engineer",
    )

    story = []

    # ──────────────────────────────────────────────────────────
    # COVER PAGE
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 0

    story.append(sp(30))
    story.append(Paragraph(esc("Website Deployment Guide"), STYLES["title"]))
    story.append(sp(8))
    story.append(Paragraph(
        esc("Apache  |  Nginx  |  LiteSpeed  |  Frontend  |  Backend  |  MongoDB"),
        STYLES["subtitle"]))
    story.append(sp(6))
    story.append(Paragraph(
        esc("A complete, production-ready guide for deploying modern web applications"),
        STYLES["body_muted"]))
    story.append(sp(18))

    # Flow chart
    fc_buf = create_flowchart()
    fc_img = Image(fc_buf, width=CONTENT_W, height=75)
    story.append(fc_img)
    story.append(sp(16))

    # Server comparison table
    story.append(sub_heading("Server Comparison Overview"))
    story.append(sp(4))
    comp_headers = ["Feature", "Apache", "Nginx", "OpenLiteSpeed"]
    comp_rows = [
        ["Performance",  "Good",   "Very Good", "Excellent"],
        ["Config Style",  "Per-dir (.htaccess)", "Centralized", "Web GUI + Files"],
        ["PHP Support",   "mod_php / PHP-FPM",   "PHP-FPM only",  "LSAPI (fastest)"],
        ["Static Files",  "Good",   "Excellent", "Excellent"],
        ["SSL Setup",     "Certbot",  "Certbot",   "Certbot + Manual"],
        ["Free?",         "Yes",    "Yes",       "Yes (OLS)"],
        ["Best For",      "Shared hosting / .htaccess", "High traffic / reverse proxy", "Speed / cPanel alt"],
    ]
    story.append(make_dark_table(comp_headers, comp_rows,
        col_widths=[CONTENT_W * 0.2, CONTENT_W * 0.27, CONTENT_W * 0.27, CONTENT_W * 0.26],
        header_color=BLUE))
    story.append(sp(16))

    # Bar chart
    bc_buf = create_bar_chart()
    bc_img = Image(bc_buf, width=CONTENT_W * 0.75, height=130)
    bc_img.hAlign = "CENTER"
    story.append(bc_img)
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 1 — Initial Server Setup
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 0
    story.append(section_heading("1. Initial Server Setup (Common for All)", BLUE))
    story.append(sp(4))
    story.append(body_esc("These initial steps apply regardless of which web server you choose."))
    story.append(sp(6))

    story.append(sub_heading("Update System Packages"))
    story.append(code([
        "# Update and upgrade all packages",
        "sudo apt update && sudo apt upgrade -y",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Install Essential Tools"))
    story.append(code([
        "# Install commonly needed utilities",
        "sudo apt install -y curl wget git unzip \\",
        "    build-essential software-properties-common",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Configure UFW Firewall"))
    story.append(code([
        "# Allow SSH, HTTP, and HTTPS",
        "sudo ufw allow OpenSSH",
        "sudo ufw allow 80",
        "sudo ufw allow 443",
        "sudo ufw enable",
        "sudo ufw status verbose",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Install Node.js 20 via NVM"))
    story.append(code([
        "# Install NVM (Node Version Manager)",
        "curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash",
        "",
        "# Reload shell and install Node.js 20",
        "source ~/.bashrc",
        "nvm install 20",
        "nvm use 20",
        "nvm alias default 20",
        "",
        "# Verify installation",
        "node --version",
        "npm --version",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Install PM2 Process Manager"))
    story.append(code([
        "# Install PM2 globally",
        "npm install -g pm2",
        "",
        "# Configure PM2 to start on boot",
        "pm2 startup",
        "# Run the command PM2 outputs",
    ]))
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 2 — Apache
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 1
    story.append(section_heading("2. Apache Web Server", CYAN))
    story.append(sp(4))

    story.append(sub_heading("Installation"))
    story.append(code([
        "# Install Apache",
        "sudo apt install -y apache2",
        "",
        "# Start and enable Apache",
        "sudo systemctl start apache2",
        "sudo systemctl enable apache2",
        "sudo systemctl status apache2",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Enable Required Modules"))
    story.append(code([
        "# Enable proxy, rewrite, SSL and header modules",
        "sudo a2enmod rewrite proxy proxy_http headers ssl",
        "sudo systemctl restart apache2",
    ]))
    story.append(sp(8))

    story.append(sub_heading("VirtualHost Configuration"))
    story.append(muted("File: /etc/apache2/sites-available/yourdomain.conf"))
    story.append(sp(2))
    story.append(code([
        "<VirtualHost *:80>",
        "    ServerName yourdomain.com",
        "    ServerAlias www.yourdomain.com",
        "    DocumentRoot /var/www/yourdomain/frontend/out",
        "",
        "    # Reverse proxy for API",
        "    ProxyPreserveHost On",
        "    ProxyPass /api http://localhost:5000/api",
        "    ProxyPassReverse /api http://localhost:5000/api",
        "",
        "    <Directory /var/www/yourdomain/frontend/out>",
        "        AllowOverride All",
        "        Require all granted",
        "    </Directory>",
        "",
        "    ErrorLog ${APACHE_LOG_DIR}/yourdomain_error.log",
        "    CustomLog ${APACHE_LOG_DIR}/yourdomain_access.log combined",
        "</VirtualHost>",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Enable Site & Reload"))
    story.append(code([
        "# Enable your site and disable default",
        "sudo a2ensite yourdomain.conf",
        "sudo a2dissite 000-default.conf",
        "",
        "# Test configuration and reload",
        "sudo apache2ctl configtest",
        "sudo systemctl reload apache2",
    ]))
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 3 — Nginx
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 2
    story.append(section_heading("3. Nginx Web Server", GREEN))
    story.append(sp(4))

    story.append(sub_heading("Installation"))
    story.append(code([
        "# Install Nginx",
        "sudo apt install -y nginx",
        "",
        "# Start and enable Nginx",
        "sudo systemctl start nginx",
        "sudo systemctl enable nginx",
        "sudo systemctl status nginx",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Server Block Configuration"))
    story.append(muted("File: /etc/nginx/sites-available/yourdomain"))
    story.append(sp(2))
    story.append(code([
        "server {",
        "    listen 80;",
        "    server_name yourdomain.com www.yourdomain.com;",
        "    root /var/www/yourdomain/frontend/out;",
        "    index index.html;",
        "",
        "    # Frontend static files",
        "    location / {",
        "        try_files $uri $uri/ /index.html;",
        "    }",
        "",
        "    # Backend API proxy",
        "    location /api {",
        "        proxy_pass http://localhost:5000;",
        "        proxy_http_version 1.1;",
        "        proxy_set_header Upgrade $http_upgrade;",
        "        proxy_set_header Connection 'upgrade';",
        "        proxy_set_header Host $host;",
        "        proxy_cache_bypass $http_upgrade;",
        "        proxy_set_header X-Real-IP $remote_addr;",
        "        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;",
        "        proxy_set_header X-Forwarded-Proto $scheme;",
        "    }",
        "",
        "    # Enable gzip compression",
        "    gzip on;",
        "    gzip_types text/plain text/css application/json",
        "        application/javascript text/xml application/xml",
        "        application/xml+rss text/javascript;",
        "}",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Enable Site & Reload"))
    story.append(code([
        "# Create symlink to enable site",
        "sudo ln -s /etc/nginx/sites-available/yourdomain \\",
        "           /etc/nginx/sites-enabled/",
        "",
        "# Test configuration and reload",
        "sudo nginx -t",
        "sudo systemctl reload nginx",
    ]))
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 4 — OpenLiteSpeed
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 3
    story.append(section_heading("4. OpenLiteSpeed Web Server", ORANGE))
    story.append(sp(4))

    story.append(sub_heading("Installation"))
    story.append(code([
        "# Add LiteSpeed repository",
        "wget -O - https://repo.litespeed.sh | sudo bash",
        "",
        "# Install OpenLiteSpeed",
        "sudo apt install -y openlitespeed",
        "",
        "# Set admin password",
        "sudo /usr/local/lsws/admin/misc/admpass.sh",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Start & Enable Service"))
    story.append(code([
        "# Start and enable OpenLiteSpeed",
        "sudo systemctl start lsws",
        "sudo systemctl enable lsws",
        "sudo systemctl status lsws",
    ]))
    story.append(sp(4))
    story.append(TipBox("Admin panel is available at http://YOUR_IP:7080 — Open port 7080 in your firewall to access it."))
    story.append(sp(8))

    story.append(sub_heading("Virtual Host Configuration"))
    story.append(muted("File: /usr/local/lsws/conf/vhosts/yourdomain/vhconf.conf"))
    story.append(sp(2))
    story.append(code([
        "docRoot /var/www/yourdomain/frontend/out",
        "vhDomain yourdomain.com",
        "",
        "context /api {",
        "    type proxy",
        "    handler node_backend",
        "    addDefaultCharset off",
        "}",
        "",
        "extprocessor node_backend {",
        "    type proxy",
        "    addr localhost:5000",
        "    maxConns 100",
        "    initTimeout 60",
        "    retryTimeout 0",
        "}",
    ]))
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 5 — Frontend Deploy
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 4
    story.append(section_heading("5. Frontend Deployment (Next.js / React)", PURPLE))
    story.append(sp(4))

    story.append(sub_heading("Prepare Directory"))
    story.append(code([
        "# Create web directory",
        "sudo mkdir -p /var/www/yourdomain",
        "sudo chown -R $USER:$USER /var/www/yourdomain",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Upload Code"))
    story.append(sub_heading3("Option A: Git Clone"))
    story.append(code([
        "cd /var/www/yourdomain",
        "git clone https://github.com/youruser/yourrepo.git .",
    ]))
    story.append(sp(4))
    story.append(sub_heading3("Option B: SCP Upload"))
    story.append(code([
        "# From your local machine",
        "scp -r ./frontend user@your-server:/var/www/yourdomain/",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Build Frontend"))
    story.append(code([
        "cd /var/www/yourdomain/frontend",
        "npm install",
        "npm run build",
        "",
        "# Set correct permissions",
        "sudo chown -R www-data:www-data /var/www/yourdomain/frontend/out",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Next.js Configuration"))
    story.append(muted("File: next.config.js"))
    story.append(sp(2))
    story.append(code([
        "/** @type {import('next').NextConfig} */",
        "const nextConfig = {",
        "    output: 'export',",
        "    trailingSlash: true,",
        "    images: {",
        "        unoptimized: true,",
        "    },",
        "};",
        "",
        "module.exports = nextConfig;",
    ]))
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 6 — Backend Deploy
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 5
    story.append(section_heading("6. Backend Deployment (Node.js / Express)", BLUE))
    story.append(sp(4))

    story.append(sub_heading("Install Dependencies"))
    story.append(code([
        "cd /var/www/yourdomain/backend",
        "npm install --production",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Environment Variables"))
    story.append(muted("File: /var/www/yourdomain/backend/.env"))
    story.append(sp(2))
    story.append(code([
        "PORT=5000",
        "MONGODB_URI=mongodb://appuser:securepass@localhost:27017/yourdb",
        "JWT_SECRET=your-super-secret-jwt-key-change-this",
        "NODE_ENV=production",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Start with PM2"))
    story.append(code([
        "# Start the backend with PM2",
        "pm2 start server.js --name 'backend-api'",
        "",
        "# Useful PM2 commands",
        "pm2 status",
        "pm2 logs backend-api",
        "pm2 restart backend-api",
        "pm2 stop backend-api",
        "",
        "# Save PM2 process list and configure startup",
        "pm2 save",
        "pm2 startup",
    ]))
    story.append(sp(8))

    story.append(sub_heading("PM2 Ecosystem File (Cluster Mode)"))
    story.append(muted("File: ecosystem.config.js"))
    story.append(sp(2))
    story.append(code([
        "module.exports = {",
        "    apps: [{",
        "        name: 'backend-api',",
        "        script: 'server.js',",
        "        instances: 'max',",
        "        exec_mode: 'cluster',",
        "        env_production: {",
        "            NODE_ENV: 'production',",
        "            PORT: 5000,",
        "        },",
        "    }],",
        "};",
        "",
        "# Start with ecosystem file",
        "# pm2 start ecosystem.config.js --env production",
    ]))
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 7 — MongoDB
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 6
    story.append(section_heading("7. MongoDB Database Setup", CYAN))
    story.append(sp(4))

    story.append(sub_heading("Install MongoDB 7.0"))
    story.append(code([
        "# Import MongoDB GPG key",
        "curl -fsSL https://www.mongodb.org/static/pgp/server-7.0.asc | \\",
        "    sudo gpg -o /usr/share/keyrings/mongodb-server-7.0.gpg --dearmor",
        "",
        "# Add MongoDB repository (Ubuntu 22.04 Jammy)",
        'echo "deb [ signed-by=/usr/share/keyrings/mongodb-server-7.0.gpg ]'
        ' https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/7.0'
        ' multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-7.0.list',
        "",
        "# Install MongoDB",
        "sudo apt update",
        "sudo apt install -y mongodb-org",
        "",
        "# Start and enable MongoDB",
        "sudo systemctl start mongod",
        "sudo systemctl enable mongod",
        "sudo systemctl status mongod",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Create Admin User"))
    story.append(code([
        "# Connect to MongoDB shell",
        "mongosh",
        "",
        "# Switch to admin database",
        "use admin",
        "",
        "# Create admin user",
        "db.createUser({",
        "    user: 'admin',",
        "    pwd: 'YourStrongAdminPassword',",
        "    roles: [",
        "        { role: 'userAdminAnyDatabase', db: 'admin' },",
        "        { role: 'readWriteAnyDatabase', db: 'admin' }",
        "    ]",
        "})",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Create Application User"))
    story.append(code([
        "# Create app-specific user",
        "use yourdb",
        "",
        "db.createUser({",
        "    user: 'appuser',",
        "    pwd: 'YourSecureAppPassword',",
        "    roles: [",
        "        { role: 'readWrite', db: 'yourdb' }",
        "    ]",
        "})",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Enable Authentication"))
    story.append(muted("File: /etc/mongod.conf"))
    story.append(sp(2))
    story.append(code([
        "security:",
        "    authorization: enabled",
    ]))
    story.append(sp(2))
    story.append(code([
        "# Restart MongoDB to apply",
        "sudo systemctl restart mongod",
    ]))
    story.append(sp(6))

    story.append(sub_heading("Connection String"))
    story.append(code([
        "# MongoDB URI for your application",
        "MONGODB_URI=mongodb://appuser:securepass@localhost:27017/yourdb"
        "?authSource=yourdb",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Backup & Restore"))
    story.append(code([
        "# Create a backup",
        "mongodump --uri='mongodb://appuser:securepass@localhost:27017/yourdb'"
        " --out=/backups/$(date +%F)",
        "",
        "# Restore from backup",
        "mongorestore --uri='mongodb://appuser:securepass@localhost:27017/yourdb'"
        " /backups/2024-01-15/yourdb/",
        "",
        "# Automated daily backup (add to crontab -e)",
        "0 2 * * * mongodump --uri='mongodb://appuser:securepass@localhost:27017/yourdb'"
        " --out=/backups/$(date +\\%F) --gzip",
    ]))
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 8 — SSL
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 7
    story.append(section_heading("8. SSL Certificate (Let's Encrypt)", GREEN))
    story.append(sp(4))

    story.append(sub_heading("Install Certbot"))
    story.append(code([
        "sudo apt install -y certbot",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Apache SSL"))
    story.append(code([
        "# Install Apache certbot plugin and obtain certificate",
        "sudo apt install -y python3-certbot-apache",
        "sudo certbot --apache -d yourdomain.com -d www.yourdomain.com",
        "",
        "# Test auto-renewal",
        "sudo certbot renew --dry-run",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Nginx SSL"))
    story.append(code([
        "# Install Nginx certbot plugin and obtain certificate",
        "sudo apt install -y python3-certbot-nginx",
        "sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com",
        "",
        "# Test auto-renewal",
        "sudo certbot renew --dry-run",
    ]))
    story.append(sp(8))

    story.append(sub_heading("OpenLiteSpeed SSL"))
    story.append(code([
        "# Stop OLS, obtain certificate, then restart",
        "sudo systemctl stop lsws",
        "sudo certbot certonly --standalone \\",
        "    -d yourdomain.com -d www.yourdomain.com",
        "sudo systemctl start lsws",
        "",
        "# Test auto-renewal",
        "sudo certbot renew --dry-run",
    ]))
    story.append(sp(6))
    story.append(TipBox("SSL certificates auto-renew via a systemd timer. Verify with: sudo systemctl status certbot.timer"))
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 9 — Future Updates
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 8
    story.append(section_heading("9. Future Updates (Zero Downtime)", ORANGE))
    story.append(sp(4))

    story.append(sub_heading("Frontend Update"))
    story.append(code([
        "cd /var/www/yourdomain/frontend",
        "git pull origin main",
        "npm install",
        "npm run build",
        "sudo chown -R www-data:www-data out/",
        "",
        "# Reload your web server",
        "sudo systemctl reload nginx      # for Nginx",
        "sudo systemctl reload apache2    # for Apache",
        "sudo systemctl restart lsws      # for OLS",
    ]))
    story.append(sp(8))

    story.append(sub_heading("Backend Update (Zero Downtime)"))
    story.append(code([
        "cd /var/www/yourdomain/backend",
        "git pull origin main",
        "npm install --production",
        "",
        "# Use reload (NOT restart) for zero downtime",
        "pm2 reload backend-api",
        "",
        "# Verify deployment",
        "pm2 status",
        "curl -s http://localhost:5000/api/health",
    ]))
    story.append(sp(8))

    story.append(sub_heading("MongoDB Migration"))
    story.append(code([
        "# Always backup before migration!",
        "mongodump --uri='mongodb://appuser:pass@localhost:27017/yourdb' \\",
        "    --out=/backups/pre-migration-$(date +%F)",
        "",
        "# Run your migration script",
        "node scripts/migrate.js",
        "",
        "# Optional: MongoDB version update",
        "sudo apt update && sudo apt install -y mongodb-org",
        "sudo systemctl restart mongod",
    ]))
    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # SECTION 10 — Troubleshooting
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 9
    story.append(section_heading("10. Troubleshooting", RED))
    story.append(sp(4))

    story.append(sub_heading("Common Issues & Solutions"))
    trouble_headers = ["Problem", "Command / Solution"]
    trouble_rows = [
        ["Apache errors",       "sudo tail -f /var/log/apache2/error.log"],
        ["Nginx errors",        "sudo tail -f /var/log/nginx/error.log"],
        ["OLS errors",          "sudo tail -f /usr/local/lsws/logs/error.log"],
        ["PM2 crash logs",      "pm2 logs backend-api --err --lines 50"],
        ["MongoDB logs",        "sudo tail -f /var/log/mongodb/mongod.log"],
        ["Port 80 in use",      "sudo ss -tlnp | grep :80"],
        ["Port 5000 in use",    "sudo ss -tlnp | grep :5000"],
        ["Disk space check",    "df -h"],
        ["Memory usage",        "free -m"],
        ["Process monitor",     "htop"],
        ["Firewall status",     "sudo ufw status verbose"],
        ["DNS check",           "dig yourdomain.com +short"],
    ]
    story.append(make_left_aligned_table(trouble_headers, trouble_rows,
        col_widths=[CONTENT_W * 0.3, CONTENT_W * 0.7], header_color=RED))
    story.append(sp(16))

    story.append(sub_heading("Pro Tips"))
    story.append(sp(4))
    tips = [
        "Always create a backup before any update or migration.",
        "Use 'pm2 reload' instead of 'pm2 restart' for zero-downtime deployments.",
        "Never commit .env files to Git — add them to .gitignore immediately.",
        "Use a dedicated MongoDB user per application, never use the root/admin account.",
        "Set up SSL auto-renewal crontab: 0 0 1 * * certbot renew --quiet",
        "Never expose MongoDB port 27017 publicly — bind to localhost only.",
        "Always set NODE_ENV=production in your production environment.",
    ]
    for tip in tips:
        story.append(TipBox(tip))
        story.append(sp(4))

    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────
    # LAST PAGE — Quick Reference Card
    # ──────────────────────────────────────────────────────────
    current_section_idx[0] = 10
    story.append(section_heading("Quick Reference Card", PURPLE))
    story.append(sp(8))

    qr_headers = ["Action", "Apache", "Nginx", "OpenLiteSpeed"]
    qr_rows = [
        ["Start",      "sudo systemctl start apache2",   "sudo systemctl start nginx",   "sudo systemctl start lsws"],
        ["Stop",       "sudo systemctl stop apache2",    "sudo systemctl stop nginx",    "sudo systemctl stop lsws"],
        ["Restart",    "sudo systemctl restart apache2", "sudo systemctl restart nginx", "sudo systemctl restart lsws"],
        ["Reload",     "sudo systemctl reload apache2",  "sudo systemctl reload nginx",  "sudo systemctl reload lsws"],
        ["Config Test","sudo apache2ctl configtest",     "sudo nginx -t",                "N/A (use Web GUI)"],
        ["Config Path","/etc/apache2/",                  "/etc/nginx/",                  "/usr/local/lsws/conf/"],
        ["Logs Path",  "/var/log/apache2/",              "/var/log/nginx/",              "/usr/local/lsws/logs/"],
    ]

    # Build this table with code-styled cells
    hdr = [Paragraph(esc(h), STYLES["table_header"]) for h in qr_headers]
    data = [hdr]
    for row in qr_rows:
        cells = []
        cells.append(Paragraph(esc(row[0]), STYLES["table_cell_left"]))
        for c in row[1:]:
            cells.append(Paragraph(esc(c), STYLES["table_cell_code"]))
        data.append(cells)

    cw = [CONTENT_W * 0.13, CONTENT_W * 0.29, CONTENT_W * 0.29, CONTENT_W * 0.29]
    t = Table(data, colWidths=cw, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(PURPLE)),
        ("BACKGROUND", (0, 1), (-1, -1), HexColor(CARD_BG)),
        ("TEXTCOLOR", (0, 0), (-1, -1), HexColor(TEXT_WHITE)),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 11),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("ALIGN", (0, 1), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#30363D")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), HexColor(CARD_BG2)))
    t.setStyle(TableStyle(style_cmds))
    story.append(t)

    story.append(sp(20))
    story.append(Paragraph(
        esc("--- End of Website Deployment Guide ---"),
        ParagraphStyle("end", parent=STYLES["subtitle"], alignment=TA_CENTER)))
    story.append(sp(8))
    story.append(Paragraph(
        esc("Generated with Python + ReportLab + Matplotlib"),
        STYLES["body_muted"]))

    # ──────────────────────────────────────────────────────────
    # BUILD
    # ──────────────────────────────────────────────────────────
    doc.build(story, onFirstPage=on_first_page, onLaterPages=on_later_pages)
    print(f"\n{'='*60}")
    print(f"  PDF generated successfully!")
    print(f"  Output: {OUTPUT_PDF}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    build_pdf()
