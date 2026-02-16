"""
Auto Report Generator
=====================
Reads sales data from CSV (or Google Sheets) and generates
a professional PDF report with charts and summary statistics.

Usage:
    python report_generator.py --input sample_data.csv --output report.pdf
    python report_generator.py --google-sheet "Sheet Name" --output report.pdf
"""

import argparse
import io
import logging
import os
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass
class ReportData:
    title: str
    df: pd.DataFrame
    generated_at: str


def load_from_csv(filepath: str) -> pd.DataFrame:
    path = Path(filepath)
    if not path.exists():
        logger.error("File not found: %s", filepath)
        sys.exit(1)

    df = pd.read_csv(path, encoding="utf-8-sig")
    logger.info("Loaded %d rows from %s", len(df), filepath)
    return df


def load_from_google_sheets(sheet_name: str) -> pd.DataFrame:
    try:
        import gspread
        from google.auth import default
    except ImportError:
        logger.error("Install gspread and google-auth for Google Sheets support")
        sys.exit(1)

    creds, _ = default(scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
    gc = gspread.authorize(creds)
    sheet = gc.open(sheet_name).sheet1
    data = sheet.get_all_records()
    df = pd.DataFrame(data)
    logger.info("Loaded %d rows from Google Sheet '%s'", len(df), sheet_name)
    return df


def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    elif "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.rename(columns={"Date": "date"})

    col_map = {}
    for col in df.columns:
        lower = col.lower()
        if lower != col:
            col_map[col] = lower
    if col_map:
        df = df.rename(columns=col_map)

    return df


def generate_sales_chart(df: pd.DataFrame) -> str:
    tmpfile = tempfile.NamedTemporaryFile(suffix=".png", delete=False)

    fig, ax = plt.subplots(figsize=(8, 4))

    if "date" in df.columns and "sales" in df.columns:
        daily = df.groupby("date")["sales"].sum().reset_index()
        ax.plot(daily["date"], daily["sales"], marker="o", linewidth=2, color="#2196F3")
        ax.fill_between(daily["date"], daily["sales"], alpha=0.1, color="#2196F3")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d"))
        ax.set_xlabel("Date")
        ax.set_ylabel("Sales (JPY)")
        ax.set_title("Daily Sales Trend")
    elif "sales" in df.columns:
        ax.bar(range(len(df)), df["sales"], color="#2196F3")
        ax.set_xlabel("Record #")
        ax.set_ylabel("Sales (JPY)")
        ax.set_title("Sales Overview")

    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(tmpfile.name, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return tmpfile.name


def generate_category_chart(df: pd.DataFrame) -> str | None:
    if "category" not in df.columns or "sales" not in df.columns:
        return None

    tmpfile = tempfile.NamedTemporaryFile(suffix=".png", delete=False)

    category_sales = df.groupby("category")["sales"].sum().sort_values(ascending=False)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))

    palette = ["#2196F3", "#4CAF50", "#FF9800", "#F44336", "#9C27B0", "#00BCD4"]
    bar_colors = palette[:len(category_sales)]

    axes[0].barh(
        category_sales.index,
        category_sales.values,
        color=bar_colors,
    )
    axes[0].set_xlabel("Sales (JPY)")
    axes[0].set_title("Sales by Category")
    axes[0].invert_yaxis()

    axes[1].pie(
        category_sales.values,
        labels=category_sales.index,
        autopct="%1.1f%%",
        colors=bar_colors,
    )
    axes[1].set_title("Category Distribution")

    plt.tight_layout()
    plt.savefig(tmpfile.name, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return tmpfile.name


def compute_summary(df: pd.DataFrame) -> dict:
    summary = {
        "total_records": len(df),
    }

    if "sales" in df.columns:
        summary["total_sales"] = f"¥{df['sales'].sum():,.0f}"
        summary["average_sales"] = f"¥{df['sales'].mean():,.0f}"
        summary["max_sales"] = f"¥{df['sales'].max():,.0f}"
        summary["min_sales"] = f"¥{df['sales'].min():,.0f}"

    if "date" in df.columns:
        summary["date_range"] = (
            f"{df['date'].min().strftime('%Y-%m-%d')} ~ "
            f"{df['date'].max().strftime('%Y-%m-%d')}"
        )

    if "category" in df.columns:
        summary["categories"] = str(df["category"].nunique())

    return summary


def build_pdf(report_data: ReportData, charts: list[str], output_path: str) -> None:
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        spaceAfter=10,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.grey,
        spaceAfter=20,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=14,
        spaceBefore=15,
        spaceAfter=10,
    )

    elements: list = []

    elements.append(Paragraph(report_data.title, title_style))
    elements.append(
        Paragraph(f"Generated: {report_data.generated_at}", subtitle_style),
    )

    summary = compute_summary(report_data.df)
    elements.append(Paragraph("Summary", heading_style))

    summary_data = [[k.replace("_", " ").title(), v] for k, v in summary.items()]
    summary_table = Table(summary_data, colWidths=[150, 300])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.Color(0.93, 0.93, 0.93)),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 15))

    for chart_path in charts:
        if chart_path and os.path.exists(chart_path):
            elements.append(Image(chart_path, width=170 * mm, height=85 * mm))
            elements.append(Spacer(1, 10))

    elements.append(Paragraph("Data Table (Top 20 rows)", heading_style))

    display_df = report_data.df.head(20)
    table_data = [list(display_df.columns)]

    for _, row in display_df.iterrows():
        formatted_row = []
        for val in row:
            if isinstance(val, float):
                formatted_row.append(f"{val:,.0f}")
            elif hasattr(val, "strftime"):
                formatted_row.append(val.strftime("%Y-%m-%d"))
            else:
                formatted_row.append(str(val))
        table_data.append(formatted_row)

    col_count = len(display_df.columns)
    col_width = (170 * mm) / col_count

    data_table = Table(table_data, colWidths=[col_width] * col_count)
    data_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.2, 0.4, 0.8)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.95, 0.95)]),
    ]))
    elements.append(data_table)

    doc.build(elements)
    logger.info("PDF report saved to %s", output_path)


def generate_report(df: pd.DataFrame, title: str, output_path: str) -> None:
    df = prepare_data(df)

    report_data = ReportData(
        title=title,
        df=df,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )

    charts = []
    if "sales" in df.columns:
        charts.append(generate_sales_chart(df))
    charts.append(generate_category_chart(df))
    charts = [c for c in charts if c is not None]

    build_pdf(report_data, charts, output_path)

    for chart in charts:
        try:
            os.unlink(chart)
        except OSError:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate PDF reports from CSV or Google Sheets data",
    )
    parser.add_argument(
        "--input", "-i",
        help="Path to input CSV file",
    )
    parser.add_argument(
        "--google-sheet",
        help="Name of Google Sheet to read from",
    )
    parser.add_argument(
        "--output", "-o",
        default="report.pdf",
        help="Output PDF file path (default: report.pdf)",
    )
    parser.add_argument(
        "--title", "-t",
        default="Sales Report",
        help="Report title",
    )
    args = parser.parse_args()

    if args.input:
        df = load_from_csv(args.input)
    elif args.google_sheet:
        df = load_from_google_sheets(args.google_sheet)
    else:
        logger.error("Specify --input or --google-sheet")
        sys.exit(1)

    generate_report(df, args.title, args.output)


if __name__ == "__main__":
    main()
