# Auto Report Generator

A Python tool that reads sales data from **CSV** or **Google Sheets** and generates professional **PDF reports** with charts, summary statistics, and data tables.

## Features

- Reads data from CSV files or Google Sheets
- Generates publication-ready PDF reports (A4 format)
- Automatic chart generation:
  - Daily sales trend line chart
  - Category breakdown bar chart + pie chart
- Summary statistics (total, average, max, min)
- Data table with top 20 rows
- Japanese Yen formatting support

## Quick Start

```bash
pip install -r requirements.txt

# Generate report from CSV
python report_generator.py --input sample_data.csv --output report.pdf

# Generate report from Google Sheets
python report_generator.py --google-sheet "My Sales Data" --output report.pdf
```

## Sample Output

The generated PDF includes:

1. **Title & Generation Timestamp**
2. **Summary Statistics Table** — Total sales, average, date range, etc.
3. **Sales Trend Chart** — Line chart showing daily sales over time
4. **Category Breakdown** — Bar chart and pie chart by product category
5. **Data Table** — First 20 rows of the source data

## Input Data Format

The tool expects CSV/Sheet data with these columns:

| Column | Required | Description |
|--------|----------|-------------|
| `date` | Recommended | Date of the record (YYYY-MM-DD) |
| `sales` | Required | Sales amount (numeric) |
| `category` | Optional | Product category for breakdown charts |
| `product` | Optional | Product name |
| `quantity` | Optional | Number of units |

## Google Sheets Setup

1. Create a service account in Google Cloud Console
2. Share your Google Sheet with the service account email
3. Set the `GOOGLE_APPLICATION_CREDENTIALS` environment variable to your credentials JSON path
4. Run with `--google-sheet "Sheet Name"`

## Command Line Options

```
--input, -i       Path to input CSV file
--google-sheet    Name of the Google Sheet to read
--output, -o      Output PDF path (default: report.pdf)
--title, -t       Report title (default: "Sales Report")
```

## Tech Stack

- **Python 3.11+**
- `pandas` — Data manipulation
- `matplotlib` — Chart generation
- `reportlab` — PDF generation
- `gspread` + `google-auth` — Google Sheets integration

## Project Structure

```
02-report-generator/
├── report_generator.py   # Main script
├── sample_data.csv       # Sample input data
├── requirements.txt      # Python dependencies
└── README.md
```

## License

MIT
