```
 ░█████╗░███╗░░░███╗░█████╗░███████╗░█████╗░███╗░░██╗
 ██╔══██╗████╗░████║██╔══██╗╚════██║██╔══██╗████╗░██║
 ███████║██╔████╔██║███████║░░███╔═╝██║░░██║██╔██╗██║
 ██╔══██║██║╚██╔╝██║██╔══██║██╔══╝░░██║░░██║██║╚████║
 ██║░░██║██║░╚═╝░██║██║░░██║███████╗╚█████╔╝██║░╚███║
 ╚═╝░░╚═╝╚═╝░░░░╚═╝╚═╝░░╚═╝╚══════╝░╚════╝░╚═╝░░╚══╝

  ░█████╗░██████╗░██████╗░███████╗██████╗░
  ██╔══██╗██╔══██╗██╔══██╗██╔════╝██╔══██╗
  ██║░░██║██████╔╝██║░░██║█████╗░░██████╔╝
  ██║░░██║██╔══██╗██║░░██║██╔══╝░░██╔══██╗
  ╚█████╔╝██║░░██║██████╔╝███████╗██║░░██║
  ░╚════╝░╚═╝░░╚═╝╚═════╝░╚══════╝╚═╝░░╚═╝

    ░█████╗░░█████╗░░█████╗░████████╗░██████╗░
    ██╔══██╗██╔══██╗██╔══██╗╚══██╔══╝██╔════╝░
    ███████║██║░░╚═╝██║░░╚═╝░░░██║░░░╚█████╗░░
    ██╔══██║██║░░██╗██║░░██╗░░░██║░░░░╚═══██╗░
    ██║░░██║╚█████╔╝╚█████╔╝░░░██║░░░██████╔╝░
    ╚═╝░░╚═╝░╚════╝░░╚════╝░░░░╚═╝░░░╚═════╝░░
```

# Amazon Order Accounting

A Python command-line tool that summarizes Amazon order spend by year using data exported from your Amazon account.

## Prerequisites

- Python 3.8+
- macOS, Linux, or Windows

## Setup

1. **Clone the repository:**

   ```bash
   git clone <repo-url>
   cd amazon-order-accounting
   ```

2. **Create and activate a virtual environment:**

   ```bash
   python3 -m venv venv
   source venv/bin/activate        # macOS / Linux
   # venv\Scripts\activate          # Windows
   ```

3. **Install dependencies:**

   ```bash
   pip install pandas
   ```

## Obtaining Your Amazon Order Data

1. Go to [Amazon — Request Your Data](https://www.amazon.ca/gp/privacycentral/dsar/preview.html) (adjust the domain for your region).
2. Select **Your Orders** and submit the request.
3. Once the export is ready, download it and place the `Order_History.csv` file in the project root directory.

> **Note:** `Order_History.csv` is listed in `.gitignore` to keep your personal order data out of version control.

## Usage

```bash
python order_totals.py [OPTIONS]
```

### Options

| Flag | Description |
|---|---|
| `--year YEAR` | Show a detailed spend breakdown for a single year (e.g. `--year 2024`). |
| `--csv PATH` | Path to the CSV file. Defaults to `Order_History.csv` in the project directory. |
| `--analyze` | Investigate how the `Total Amount` column is computed from other fields. |
| `-h`, `--help` | Show the help message and exit. |

### Examples

**View spend across all years:**

```bash
$ python order_totals.py

==================================================
  Amazon Spend by Year
==================================================
      Orders  Items Total Spend
Year
2020     107    151  $10,008.15
2021      61     68   $4,537.81
2022     131    150  $10,405.79
...
──────────────────────────────────────────────────
  Grand total: $65,892.16
==================================================
```

**View a detailed breakdown for a single year:**

```bash
$ python order_totals.py --year 2024

==================================================
  Amazon Order Summary for 2024
==================================================
  Orders:          183
  Line items:      241
  Currency:        CAD
──────────────────────────────────────────────────
  Subtotal (pre-tax):  $  7,910.22
  Tax:                 $    830.37
  Shipping:            $     20.46
  Discounts:           $   -215.51
──────────────────────────────────────────────────
  Total spend:         $  9,412.61
==================================================
```

**Use a CSV file from a different location:**

```bash
python order_totals.py --csv ~/Downloads/Order_History.csv --year 2023
```

**Analyze the Total Amount formula:**

```bash
$ python order_totals.py --analyze

============================================================
  Total Amount Formula Analysis
============================================================

  Testing: Total Amount = (Unit Price + Unit Price Tax)
                        × Original Quantity
                        + Shipping Charge + Total Discounts

  Rows matching formula:   1049 / 1097
  Rows with $0 total:      35 (cancelled/returned)
  Rows with discrepancy:   13 (likely customs/duties)
...
```

## CSV Columns

The script expects an Amazon Order History CSV export with the following columns:

| Column | Used In Calculations | Description |
|---|---|---|
| `Order Date` | Yes | ISO 8601 timestamp — used to derive the year. |
| `Order ID` | Yes | Unique order identifier — used to count distinct orders. |
| `Total Amount` | Yes | The authoritative per-line-item charge from Amazon. This is the primary field summed for spend totals. |
| `Unit Price` | Yes | Pre-tax price per unit — used in the subtotal breakdown. |
| `Unit Price Tax` | Yes | Tax per unit — used in the tax breakdown. |
| `Shipping Charge` | Yes | Shipping fee — used in the shipping breakdown. |
| `Total Discounts` | Yes | Discount amount (negative value) — used in the discount breakdown. |
| `Original Quantity` | Yes | Item quantity — used in the `--analyze` formula check. |
| `Currency` | Yes | Currency code (e.g. CAD) — displayed in the year summary. |
| `ASIN` | No | Amazon product identifier. |
| `Product Name` | No | Item description. |
| `Shipment Item Subtotal` | No | Shipment-level subtotal (cleaned but not used in calculations). |
| `Shipment Item Subtotal Tax` | No | Shipment-level tax (cleaned but not used in calculations). |
| _All other columns_ | No | Preserved by pandas but not referenced by the script. |

## How Total Amount Is Computed

Through analysis (`--analyze`), the following formula was found to match ~96% of rows:

```
Total Amount = (Unit Price + Unit Price Tax) × Original Quantity
             + Shipping Charge + Total Discounts
```

The remaining discrepancies fall into two categories:

- **$0 totals** — cancelled or returned orders (35 rows).
- **Small positive differences** — likely customs/import duties on cross-border shipments, which are not captured in a dedicated CSV column (13 rows).

The script sums the `Total Amount` column directly since it is the authoritative charge per line item, regardless of the formula.

## Project Structure

```
amazon-order-accounting/
├── .gitignore            # Excludes Order_History.csv and __pycache__
├── Order_History.csv     # Your Amazon data export (not committed)
├── README.md             # This file
├── order_totals.py       # Main script
└── venv/                 # Python virtual environment (not committed)
```

## License

Private / personal use.