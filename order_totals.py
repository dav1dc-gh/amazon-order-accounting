#!/usr/bin/env python3
"""Summarize Amazon order spend by year from an Order_History.csv export."""

import argparse
import sys
from pathlib import Path

import pandas as pd

CSV_FILE = Path(__file__).parent / "Order_History.csv"

BANNER = """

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
"""

MONEY_COLUMNS = [
    "Shipment Item Subtotal",
    "Shipment Item Subtotal Tax",
    "Shipping Charge",
    "Total Amount",
    "Total Discounts",
    "Unit Price",
    "Unit Price Tax",
]


def load_orders(path: Path) -> pd.DataFrame:
    """Load the CSV, clean monetary columns, and add a Year column."""
    df = pd.read_csv(path)

    # Monetary values sometimes have surrounding quotes/ticks (e.g. "'-10'")
    for col in MONEY_COLUMNS:
        df[col] = (
            df[col]
            .astype(str)
            .str.replace("'", "", regex=False)
            .str.strip()
        )
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["Order Date"] = pd.to_datetime(df["Order Date"], format="ISO8601", utc=True)
    df["Year"] = df["Order Date"].dt.year

    return df


def show_year_summary(df: pd.DataFrame, year: int) -> None:
    """Print spend totals for a single year."""
    year_df = df[df["Year"] == year]

    if year_df.empty:
        available = sorted(df["Year"].unique())
        print(f"No orders found for {year}. Available years: {available}")
        sys.exit(1)

    order_count = year_df["Order ID"].nunique()
    line_items = len(year_df)
    total_spend = year_df["Total Amount"].sum()

    # Exclude cancelled/returned rows ($0 total) from the breakdown
    charged = year_df[year_df["Total Amount"] != 0]
    subtotal = (charged["Unit Price"] * charged["Original Quantity"]).sum()
    total_tax = (charged["Unit Price Tax"] * charged["Original Quantity"]).sum()
    total_shipping = charged["Shipping Charge"].sum()
    total_discounts = charged["Total Discounts"].sum()
    other = total_spend - (subtotal + total_tax + total_shipping + total_discounts)

    print(f"\n{'=' * 50}")
    print(f"  Amazon Order Summary for {year}")
    print(f"{'=' * 50}")
    print(f"  Orders:          {order_count}")
    print(f"  Line items:      {line_items}")
    print(f"  Currency:        {year_df['Currency'].mode().iloc[0]}")
    print(f"{'─' * 50}")
    print(f"  Subtotal (pre-tax):  ${subtotal:>10,.2f}")
    print(f"  Tax:                 ${total_tax:>10,.2f}")
    print(f"  Shipping:            ${total_shipping:>10,.2f}")
    print(f"  Discounts:           ${total_discounts:>10,.2f}")
    if abs(other) >= 0.01:
        print(f"  Other (duties/fees): ${other:>10,.2f}")
    print(f"{'─' * 50}")
    print(f"  Total spend:         ${total_spend:>10,.2f}")
    print(f"{'=' * 50}\n")


def show_all_years(df: pd.DataFrame) -> None:
    """Print a summary table across all years."""
    summary = (
        df.groupby("Year")
        .agg(
            Orders=("Order ID", "nunique"),
            Items=("Order ID", "size"),
            Total_Spend=("Total Amount", "sum"),
        )
        .sort_index()
    )
    summary["Total_Spend"] = summary["Total_Spend"].map("${:,.2f}".format)
    summary = summary.rename(columns={"Total_Spend": "Total Spend"})

    print(f"\n{'=' * 50}")
    print("  Amazon Spend by Year")
    print(f"{'=' * 50}")
    print(summary.to_string())
    print(f"{'─' * 50}")
    print(f"  Grand total: ${df['Total Amount'].sum():,.2f}")
    print(f"{'=' * 50}\n")


def analyze_totals(df: pd.DataFrame) -> None:
    """Investigate how Total Amount relates to other monetary columns."""
    df = df.copy()
    df["Computed Total"] = (
        (df["Unit Price"] + df["Unit Price Tax"]) * df["Original Quantity"]
        + df["Shipping Charge"] + df["Total Discounts"]
    )
    df["Difference"] = (df["Total Amount"] - df["Computed Total"]).round(2)

    matches = (df["Difference"].abs() < 0.02).sum()
    zero_total = df[df["Total Amount"] == 0]
    mismatches = df[(df["Difference"].abs() >= 0.02) & (df["Total Amount"] != 0)]

    print(f"\n{'=' * 60}")
    print("  Total Amount Formula Analysis")
    print(f"{'=' * 60}")
    print()
    print("  Testing: Total Amount = (Unit Price + Unit Price Tax)")
    print("                        × Original Quantity")
    print("                        + Shipping Charge + Total Discounts")
    print()
    print(f"  Rows matching formula:   {matches} / {len(df)}")
    print(f"  Rows with $0 total:      {len(zero_total)} (cancelled/returned)")
    print(f"  Rows with discrepancy:   {len(mismatches)} (likely customs/duties)")

    if not mismatches.empty:
        print(f"\n{'─' * 60}")
        print("  Rows where formula does NOT match Total Amount:")
        print(f"{'─' * 60}")
        for _, row in mismatches.iterrows():
            print(f"\n  Order:      {row['Order ID']}")
            print(f"  Date:       {row['Order Date'].strftime('%Y-%m-%d')}")
            print(f"  Product:    {row['Product Name'][:60]}")
            print(f"  Qty: {row['Original Quantity']:.0f}  "
                  f"Unit Price: ${row['Unit Price']:.2f}  "
                  f"Tax: ${row['Unit Price Tax']:.2f}  "
                  f"Shipping: ${row['Shipping Charge']:.2f}  "
                  f"Discounts: ${row['Total Discounts']:.2f}")
            print(f"  Computed:   ${row['Computed Total']:.2f}  "
                  f"vs  Total Amount: ${row['Total Amount']:.2f}  "
                  f"(diff: ${row['Difference']:.2f})")

    print(f"\n{'=' * 60}\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Summarize Amazon order spend by year."
    )
    parser.add_argument(
        "--year", type=int, default=None,
        help="Year to summarize (e.g. 2024). Omit to see all years.",
    )
    parser.add_argument(
        "--csv", type=str, default=str(CSV_FILE),
        help="Path to the Order_History.csv file.",
    )
    parser.add_argument(
        "--analyze", action="store_true",
        help="Investigate how Total Amount is computed from other columns.",
    )
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"Error: CSV file not found: {csv_path}", file=sys.stderr)
        sys.exit(1)

    df = load_orders(csv_path)

    print(BANNER)

    if args.analyze:
        analyze_totals(df)
    elif args.year:
        show_year_summary(df, args.year)
    else:
        show_all_years(df)


if __name__ == "__main__":
    main()
