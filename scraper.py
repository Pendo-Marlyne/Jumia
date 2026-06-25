
import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
import csv
import os
import sys
from datetime import datetime
from tabulate import tabulate
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import time
import random

# ─── CONFIG ──────────────────────────────────────────────────────────────────

BASE_URL = "https://www.jumia.co.ke"
SEARCH_URL = "https://www.jumia.co.ke/catalog/?q=electronics&page={page}"
EXCHANGE_API = "https://open.er-api.com/v6/latest/{base}"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# ─── SCRAPER ─────────────────────────────────────────────────────────────────

def scrape_jumia(pages: int = 2, min_products: int = 10) -> list[dict]:
    """Scrape product name + price from Jumia Kenya electronics catalog."""
    products = []
    print(f"\n{'─'*55}")
    print("  Jumia Kenya Price Scraper")
    print(f"{'─'*55}")

    for page in range(1, pages + 1):
        url = SEARCH_URL.format(page=page)
        print(f"\n[+] Fetching page {page}: {url}")
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
        except requests.exceptions.ConnectionError:
            print("    [!] Network error — check your internet connection.")
            continue
        except requests.exceptions.Timeout:
            print("    [!] Request timed out. Retrying once...")
            time.sleep(3)
            try:
                resp = requests.get(url, headers=HEADERS, timeout=20)
                resp.raise_for_status()
            except Exception as e:
                print(f"    [!] Retry failed: {e}")
                continue
        except requests.exceptions.HTTPError as e:
            print(f"    [!] HTTP error {resp.status_code}: {e}")
            continue
        except Exception as e:
            print(f"    [!] Unexpected error: {e}")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.find_all("article", class_="prd")

        if not cards:
            print(f"    [!] No product cards found (Jumia may be blocking scraping).")
            print("    [i] Switching to demo mode with sample data...")
            return _demo_products()

        for card in cards:
            try:
                name_tag = card.find("h3", class_="name")
                price_tag = card.find("div", class_="prc")
                if not name_tag or not price_tag:
                    continue

                name = name_tag.get_text(strip=True)
                raw_price = price_tag.get_text(strip=True)

                # Clean price: "KSh 12,500" → 12500.0
                price_clean = raw_price.replace("KSh", "").replace(",", "").strip()
                price_val = float(price_clean)

                products.append({
                    "Product Name": name[:80],  # truncate very long names
                    "Original Price (KES)": price_val,
                    "Currency": "KES",
                })
            except (ValueError, AttributeError):
                continue

        print(f"    [✓] Collected {len(products)} products so far.")
        time.sleep(random.uniform(1.0, 2.5))  # polite delay

        if len(products) >= min_products:
            break

    if not products:
        print("\n[i] No live data — using demo mode.")
        return _demo_products()

    return products[:40]  # cap at 40 for clarity


def _demo_products() -> list[dict]:
    """Realistic sample Jumia Kenya data for demo / offline use."""
    data = [
        ("Samsung Galaxy A15 (6GB/128GB)", 18999),
        ("Tecno Spark 20 Pro (8GB/256GB)", 21500),
        ("Infinix Hot 40 Pro (8GB/256GB)", 17800),
        ("iPhone 14 128GB (Refurbished)", 75000),
        ("Redmi Note 13 (8GB/256GB)", 23000),
        ("Itel A70 (3GB/64GB)", 8999),
        ("Samsung 43\" Smart TV (4K UHD)", 42000),
        ("LG 32\" HD Ready LED TV", 24500),
        ("JBL Tune 510BT Wireless Headphones", 4200),
        ("Anker PowerCore 20000mAh PowerBank", 3800),
        ("Lenovo IdeaPad 3 Laptop (i3/8GB/256GB SSD)", 56000),
        ("HP 250 G9 Laptop (i5/8GB/512GB SSD)", 72000),
        ("Apple AirPods 3rd Gen", 18500),
        ("Sony WH-CH520 Wireless Headphones", 6500),
        ("Oraimo FreePods 4 TWS Earbuds", 1850),
    ]
    print("    [i] Using 15 demo products (Jumia returned no live data).")
    return [
        {"Product Name": n, "Original Price (KES)": p, "Currency": "KES"}
        for n, p in data
    ]


# ─── CURRENCY CONVERSION ─────────────────────────────────────────────────────

def get_exchange_rate(base: str, target: str) -> float | None:
    """Fetch live exchange rate from open.er-api.com (free, no key required)."""
    url = EXCHANGE_API.format(base=base)
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data.get("result") == "success":
            rate = data["rates"].get(target)
            if rate:
                print(f"    [✓] Live rate: 1 {base} = {rate:.4f} {target}")
                return rate
        print(f"    [!] Rate for {target} not found in API response.")
        return None
    except requests.exceptions.ConnectionError:
        print("    [!] Cannot reach exchange rate API — using fallback rate.")
        return None
    except Exception as e:
        print(f"    [!] Exchange rate API error: {e} — using fallback.")
        return None


FALLBACK_RATES = {
    ("KES", "USD"): 0.0077,
    ("KES", "EUR"): 0.0071,
    ("KES", "GBP"): 0.0061,
    ("USD", "KES"): 129.5,
    ("EUR", "KES"): 140.8,
    ("GBP", "KES"): 163.4,
    ("USD", "EUR"): 0.92,
}


def convert_prices(products: list[dict], base: str, target: str) -> list[dict]:
    """Add converted price column to each product dict."""
    print(f"\n[+] Fetching exchange rate: {base} → {target}")
    rate = get_exchange_rate(base, target)

    if rate is None:
        key = (base, target)
        rate = FALLBACK_RATES.get(key)
        if rate:
            print(f"    [i] Using fallback rate: 1 {base} = {rate} {target}")
        else:
            # Derive from fallback if possible
            to_usd = FALLBACK_RATES.get((base, "USD"), 1)
            from_usd = FALLBACK_RATES.get(("USD", target), 1)
            rate = to_usd * from_usd
            print(f"    [i] Derived rate: 1 {base} ≈ {rate:.4f} {target}")

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for p in products:
        p[f"Converted Price ({target})"] = round(p["Original Price (KES)"] * rate, 2)
        p["Exchange Rate"] = rate
        p["Scraped At"] = timestamp

    return products, rate


# ─── OUTPUT ──────────────────────────────────────────────────────────────────

def save_csv(products: list[dict], path: str = "jumia_prices.csv"):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=products[0].keys())
        writer.writeheader()
        writer.writerows(products)
    print(f"    [✓] CSV saved: {path}")


def save_json(products: list[dict], path: str = "jumia_prices.json"):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(products, f, indent=2, ensure_ascii=False)
    print(f"    [✓] JSON saved: {path}")


def save_excel(products: list[dict], path: str = "jumia_prices.xlsx", target: str = "USD"):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Jumia Prices"

    # Header style
    header_fill = PatternFill("solid", start_color="1A6B3A")  # Jumia green
    header_font = Font(bold=True, color="FFFFFF", size=11, name="Arial")
    thin = Side(style="thin", color="CCCCCC")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    headers = [
        "No.", "Product Name",
        "Price (KES)", f"Price ({target})",
        "Exchange Rate", "Scraped At"
    ]
    col_widths = [5, 55, 16, 16, 14, 20]

    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border
        ws.column_dimensions[get_column_letter(col)].width = w

    ws.row_dimensions[1].height = 22

    # Data rows
    alt_fill = PatternFill("solid", start_color="F0FAF3")
    for i, p in enumerate(products, 1):
        row = i + 1
        row_fill = alt_fill if i % 2 == 0 else None
        vals = [
            i,
            p["Product Name"],
            p["Original Price (KES)"],
            p[f"Converted Price ({target})"],
            p["Exchange Rate"],
            p["Scraped At"],
        ]
        for col, val in enumerate(vals, 1):
            cell = ws.cell(row=row, column=col, value=val)
            cell.border = border
            cell.alignment = Alignment(
                horizontal="right" if col in (3, 4, 5) else "left",
                vertical="center"
            )
            if row_fill:
                cell.fill = row_fill
            # Format numbers
            if col == 3:
                cell.number_format = "#,##0.00"
            elif col == 4:
                cell.number_format = "#,##0.00"
            elif col == 5:
                cell.number_format = "0.00000"

    # Summary row
    n = len(products)
    summary_row = n + 2
    ws.cell(row=summary_row, column=2, value="TOTALS").font = Font(bold=True, name="Arial")
    ws.cell(row=summary_row, column=3, value=f"=SUM(C2:C{n+1})").number_format = "#,##0.00"
    ws.cell(row=summary_row, column=4, value=f"=SUM(D2:D{n+1})").number_format = "#,##0.00"

    avg_row = n + 3
    ws.cell(row=avg_row, column=2, value="AVERAGES").font = Font(bold=True, name="Arial")
    ws.cell(row=avg_row, column=3, value=f"=AVERAGE(C2:C{n+1})").number_format = "#,##0.00"
    ws.cell(row=avg_row, column=4, value=f"=AVERAGE(D2:D{n+1})").number_format = "#,##0.00"

    ws.freeze_panes = "A2"
    wb.save(path)
    print(f"    [✓] Excel saved: {path}")


def save_chart(products: list[dict], target: str = "USD", path: str = "jumia_chart.png"):
    names = [p["Product Name"][:30] + "…" if len(p["Product Name"]) > 30
             else p["Product Name"] for p in products]
    kes_prices = [p["Original Price (KES)"] for p in products]
    conv_prices = [p[f"Converted Price ({target})"] for p in products]

    x = range(len(names))
    fig, axes = plt.subplots(2, 1, figsize=(14, 12))
    fig.patch.set_facecolor("#F8F9FA")

    # — Bar chart: KES prices —
    ax1 = axes[0]
    bars = ax1.barh(list(x), kes_prices, color="#1A6B3A", alpha=0.85, height=0.6)
    ax1.set_yticks(list(x))
    ax1.set_yticklabels(names, fontsize=8.5)
    ax1.set_xlabel("Price (KES)", fontsize=10)
    ax1.set_title("Jumia Kenya — Product Prices (KES)", fontsize=13, fontweight="bold", pad=12)
    ax1.set_facecolor("#FAFAFA")
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, kes_prices):
        ax1.text(bar.get_width() + max(kes_prices)*0.005, bar.get_y() + bar.get_height()/2,
                 f"KES {val:,.0f}", va="center", fontsize=7.5, color="#333")

    # — Bar chart: converted prices —
    ax2 = axes[1]
    bars2 = ax2.barh(list(x), conv_prices, color="#E87722", alpha=0.85, height=0.6)
    ax2.set_yticks(list(x))
    ax2.set_yticklabels(names, fontsize=8.5)
    ax2.set_xlabel(f"Price ({target})", fontsize=10)
    ax2.set_title(f"Jumia Kenya — Product Prices ({target})", fontsize=13, fontweight="bold", pad=12)
    ax2.set_facecolor("#FAFAFA")
    ax2.grid(axis="x", linestyle="--", alpha=0.4)
    for bar, val in zip(bars2, conv_prices):
        ax2.text(bar.get_width() + max(conv_prices)*0.005, bar.get_y() + bar.get_height()/2,
                 f"{target} {val:,.2f}", va="center", fontsize=7.5, color="#333")

    plt.suptitle(
        f"Jumia Kenya Price Scraper  |  Scraped: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        fontsize=10, color="#666", y=1.01
    )
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close()
    print(f"    [✓] Chart saved: {path}")


def print_table(products: list[dict], target: str = "USD"):
    print(f"\n{'─'*55}")
    print("  RESULTS")
    print(f"{'─'*55}")
    table_data = [
        [
            i,
            p["Product Name"][:45] + ("…" if len(p["Product Name"]) > 45 else ""),
            f"KES {p['Original Price (KES)']:,.0f}",
            f"{target} {p[f'Converted Price ({target})']:,.2f}",
        ]
        for i, p in enumerate(products, 1)
    ]
    print(tabulate(
        table_data,
        headers=["#", "Product Name", "KES Price", f"{target} Price"],
        tablefmt="rounded_outline",
        colalign=("right", "left", "right", "right"),
    ))


# ─── MAIN ────────────────────────────────────────────────────────────────────

def main():
    # Allow CLI override: python scraper.py KES USD
    base_currency = sys.argv[1].upper() if len(sys.argv) > 1 else "KES"
    target_currency = sys.argv[2].upper() if len(sys.argv) > 2 else "USD"

    print(f"\n{'═'*55}")
    print("  JUMIA KENYA — PRICE SCRAPER & CURRENCY CONVERTER")
    print(f"{'═'*55}")
    print(f"  Base: {base_currency}  →  Target: {target_currency}")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 1. Scrape
    products = scrape_jumia(pages=2, min_products=10)
    print(f"\n[✓] Total products scraped: {len(products)}")

    # 2. Convert
    products, rate = convert_prices(products, base_currency, target_currency)

    # 3. Display
    print_table(products, target_currency)

    # 4. Save outputs
    print(f"\n[+] Saving outputs...")
    save_csv(products, "jumia_prices.csv")
    save_json(products, "jumia_prices.json")
    save_excel(products, "jumia_prices.xlsx", target_currency)
    save_chart(products, target_currency, "jumia_chart.png")

    print(f"\n{'═'*55}")
    print("  Done! Files created:")
    print("    jumia_prices.csv")
    print("    jumia_prices.json")
    print("    jumia_prices.xlsx")
    print("    jumia_chart.png")
    print(f"{'═'*55}\n")


if __name__ == "__main__":
    main()