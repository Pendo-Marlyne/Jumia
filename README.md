# Jumia
# Jumia Kenya Price Scraper + Currency Converter

A Python tool that scrapes product prices from **Jumia Kenya** and converts them to any target currency using a live exchange rate API.

## Features
- Scrapes 10+ products from Jumia Kenya (electronics catalog)
- Converts prices using live rates from [open.er-api.com](https://open.er-api.com) (free, no API key needed)
- Falls back gracefully if Jumia blocks scraping or API is unreachable
- Outputs: **CSV**, **JSON**, **Excel (.xlsx)** with formatting & formulas, **PNG bar chart**
- CLI support: choose any base/target currency pair

## Quick Start

```bash
# Clone and set up
git clone https://github.com/YOUR_USERNAME/jumia-price-scraper.git
cd jumia
pip install -r requirements.txt

# Run (default: KES → USD)
python scraper.py

# Custom currencies
python scraper.py KES EUR
python scraper.py KES GBP
```

## Output Files

| File | Description |
|------|-------------|
| `jumia_prices.csv` | Flat CSV with all products and converted prices |
| `jumia_prices.json` | JSON with full metadata including timestamp |
| `jumia_prices.xlsx` | Formatted Excel with SUM/AVERAGE formulas |
| `jumia_chart.png` | Bar chart comparing KES vs target currency prices |

## Project Structure

```
jumia-price-scraper/
├── scraper.py          # Main script
├── requirements.txt    # Python dependencies
├── README.md           # This file
└── .gitignore          # Ignores output files and venv
```

## Notes
- Jumia may return 403 errors from certain networks/IPs. The script automatically falls back to demo data so you can still test all features.
- Exchange rates are live when the API is reachable; otherwise built-in fallback rates are used.