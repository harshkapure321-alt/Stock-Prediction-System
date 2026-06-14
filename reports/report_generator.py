"""
reports/report_generator.py
Generates PDF and Excel reports for stock analysis.
"""

import os
import yfinance as yf
import pandas as pd
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, Reference


REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)


class ReportGenerator:
    def __init__(self, symbol: str):
        self.symbol = symbol.upper()
        self.ticker = yf.Ticker(self.symbol)
        self.info = {}
        try:
            self.info = self.ticker.info
        except:
            pass
        self.hist = self.ticker.history(period="1mo", interval="1d")

    def generate_pdf(self) -> str:
        path = os.path.join(REPORTS_DIR, f"{self.symbol}_report.pdf")
        doc = SimpleDocTemplate(path, pagesize=letter,
                                rightMargin=0.75 * inch, leftMargin=0.75 * inch,
                                topMargin=1 * inch, bottomMargin=0.75 * inch)
        styles = getSampleStyleSheet()
        story = []

        # Title
        title_style = ParagraphStyle("title", fontSize=20, fontName="Helvetica-Bold",
                                     textColor=colors.HexColor("#1a1a2e"), spaceAfter=8)
        story.append(Paragraph(f"Stock Analysis Report — {self.symbol}", title_style))

        sub_style = ParagraphStyle("sub", fontSize=10, textColor=colors.grey, spaceAfter=20)
        story.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y %H:%M')}", sub_style))
        story.append(Spacer(1, 0.2 * inch))

        # Company info table
        name = self.info.get("longName", self.symbol)
        sector = self.info.get("sector", "N/A")
        industry = self.info.get("industry", "N/A")

        try:
            fi = self.ticker.fast_info
            price = round(float(fi.last_price), 2)
            high = round(float(fi.day_high), 2)
            low = round(float(fi.day_low), 2)
        except:
            price = high = low = "N/A"

        info_data = [
            ["Company", name, "Symbol", self.symbol],
            ["Sector", sector, "Industry", industry],
            ["Current Price", str(price), "52W High", str(self.info.get("fiftyTwoWeekHigh", "N/A"))],
            ["Day High", str(high), "Day Low", str(low)],
        ]

        t = Table(info_data, colWidths=[1.5 * inch, 2.5 * inch, 1.5 * inch, 2 * inch])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8f9fa"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(Paragraph("Company Overview", styles["Heading2"]))
        story.append(Spacer(1, 0.1 * inch))
        story.append(t)
        story.append(Spacer(1, 0.3 * inch))

        # Historical price table
        if not self.hist.empty:
            story.append(Paragraph("30-Day Price History", styles["Heading2"]))
            story.append(Spacer(1, 0.1 * inch))

            headers = ["Date", "Open", "High", "Low", "Close", "Volume"]
            rows = [headers]
            for idx, row in self.hist.tail(20).iterrows():
                rows.append([
                    idx.strftime("%Y-%m-%d"),
                    f"{row['Open']:.2f}",
                    f"{row['High']:.2f}",
                    f"{row['Low']:.2f}",
                    f"{row['Close']:.2f}",
                    f"{int(row['Volume']):,}"
                ])

            ht = Table(rows, colWidths=[1.2 * inch, 1 * inch, 1 * inch, 1 * inch, 1 * inch, 1.5 * inch])
            ht.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f3460")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8f9fa"), colors.white]),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#dee2e6")),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(ht)

        doc.build(story)
        return path

    def generate_excel(self) -> str:
        path = os.path.join(REPORTS_DIR, f"{self.symbol}_report.xlsx")
        wb = openpyxl.Workbook()

        # ── Sheet 1: Overview ──
        ws = wb.active
        ws.title = "Overview"
        ws.column_dimensions["A"].width = 22
        ws.column_dimensions["B"].width = 30

        header_fill = PatternFill("solid", fgColor="1A1A2E")
        header_font = Font(color="FFFFFF", bold=True, size=12)

        ws["A1"] = f"Stock Report — {self.symbol}"
        ws["A1"].font = Font(bold=True, size=16, color="0F3460")
        ws["A2"] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        ws["A2"].font = Font(color="888888", size=10)
        ws.row_dimensions[1].height = 28

        try:
            fi = self.ticker.fast_info
            price = round(float(fi.last_price), 2)
        except:
            price = 0

        fields = [
            ("Company Name", self.info.get("longName", self.symbol)),
            ("Symbol", self.symbol),
            ("Current Price", price),
            ("Sector", self.info.get("sector", "N/A")),
            ("Industry", self.info.get("industry", "N/A")),
            ("Market Cap", self.info.get("marketCap", "N/A")),
            ("52W High", self.info.get("fiftyTwoWeekHigh", "N/A")),
            ("52W Low", self.info.get("fiftyTwoWeekLow", "N/A")),
        ]

        for i, (k, v) in enumerate(fields, start=4):
            ws[f"A{i}"] = k
            ws[f"A{i}"].font = Font(bold=True)
            ws[f"A{i}"].fill = PatternFill("solid", fgColor="E8F4FD")
            ws[f"B{i}"] = v

        # ── Sheet 2: Price History ──
        ws2 = wb.create_sheet("Price History")
        headers = ["Date", "Open", "High", "Low", "Close", "Volume"]
        for col, h in enumerate(headers, 1):
            cell = ws2.cell(row=1, column=col, value=h)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
            ws2.column_dimensions[cell.column_letter].width = 15

        for r, (idx, row) in enumerate(self.hist.iterrows(), 2):
            ws2.cell(r, 1, idx.strftime("%Y-%m-%d"))
            ws2.cell(r, 2, round(float(row["Open"]), 2))
            ws2.cell(r, 3, round(float(row["High"]), 2))
            ws2.cell(r, 4, round(float(row["Low"]), 2))
            ws2.cell(r, 5, round(float(row["Close"]), 2))
            ws2.cell(r, 6, int(row["Volume"]))
            if r % 2 == 0:
                for c in range(1, 7):
                    ws2.cell(r, c).fill = PatternFill("solid", fgColor="F0F4F8")

        # Add a line chart for close prices
        if len(self.hist) > 0:
            chart = LineChart()
            chart.title = f"{self.symbol} — Close Price"
            chart.style = 10
            chart.y_axis.title = "Price"
            chart.x_axis.title = "Date"
            data = Reference(ws2, min_col=5, min_row=1, max_row=len(self.hist) + 1)
            chart.add_data(data, titles_from_data=True)
            chart.width = 20
            chart.height = 10
            ws2.add_chart(chart, "H2")

        wb.save(path)
        return path
