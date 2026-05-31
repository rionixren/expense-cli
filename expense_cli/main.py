import click
from datetime import datetime, timedelta
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from .db import (
    get_db, add_transaction, get_transactions, get_category_totals,
    get_rules, add_rule, apply_rules, set_budget, get_budgets
)
from .importer import parse_csv
from .categorizer import categorize

console = Console()


@click.group()
def cli():
    """expense-cli: A privacy-first terminal expense tracker."""
    pass


@cli.command()
@click.argument("filepath", type=click.Path(exists=True))
@click.option("--format", "fmt", default=None, help="CSV format (generic, chase, bofa)")
@click.option("--dry-run", is_flag=True, help="Preview without importing")
def import_csv(filepath, fmt, dry_run):
    """Import transactions from a bank CSV file."""
    conn = get_db()
    transactions = parse_csv(filepath, format_name=fmt)

    if not transactions:
        console.print("[red]No transactions found in file.[/red]")
        return

    # Get custom rules for categorization
    db_rules = get_rules(conn)
    custom_rules = [(r["pattern"], r["category"]) for r in db_rules]

    categorized = 0
    for t in transactions:
        # Try to categorize
        category = categorize(t["description"], custom_rules)
        t["category"] = category
        if category != "uncategorized":
            categorized += 1

    if dry_run:
        table = Table(title=f"Preview: {len(transactions)} transactions")
        table.add_column("Date", style="cyan")
        table.add_column("Description")
        table.add_column("Amount", justify="right")
        table.add_column("Category", style="green")

        for t in transactions[:20]:
            amount_style = "red" if t["amount"] > 0 else "green"
            table.add_row(
                t["date"],
                t["description"][:40],
                f"[{amount_style}]${abs(t['amount']):.2f}[/{amount_style}]",
                t["category"]
            )

        if len(transactions) > 20:
            table.add_row("...", f"and {len(transactions) - 20} more", "", "")

        console.print(table)
        console.print(f"\n[dim]Auto-categorized: {categorized}/{len(transactions)}[/dim]")
        return

    # Import for real
    source = Path(filepath).name
    for t in transactions:
        add_transaction(conn, t["date"], t["description"], t["amount"], t["category"], source)

    console.print(f"[green]✓[/green] Imported {len(transactions)} transactions from {source}")
    console.print(f"  Auto-categorized: {categorized}/{len(transactions)}")


@cli.command()
@click.option("--month", default=None, help="Month (YYYY-MM), defaults to current")
def summary(month):
    """Show spending summary for a month."""
    conn = get_db()

    if month:
        start = datetime.strptime(month, "%Y-%m")
    else:
        now = datetime.now()
        start = now.replace(day=1)

    # End of month
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1)
    else:
        end = start.replace(month=start.month + 1)

    start_str = start.strftime("%Y-%m-%d")
    end_str = end.strftime("%Y-%m-%d")

    transactions = get_transactions(conn, start_date=start_str, end_date=end_str)
    totals = get_category_totals(conn, start_date=start_str, end_date=end_str)

    if not transactions:
        console.print("[dim]No transactions found for this period.[/dim]")
        return

    total_spent = sum(t["amount"] for t in transactions if t["amount"] > 0)
    total_income = sum(abs(t["amount"]) for t in transactions if t["amount"] < 0)

    # Header
    console.print(Panel(
        f"[bold]{start.strftime('%B %Y')}[/bold]\n"
        f"Spent: [red]${total_spent:.2f}[/red]  |  "
        f"Income: [green]${total_income:.2f}[/green]  |  "
        f"Transactions: {len(transactions)}",
        title="Monthly Summary"
    ))

    # Category breakdown
    if totals:
        table = Table(title="By Category")
        table.add_column("Category", style="cyan")
        table.add_column("Amount", justify="right")
        table.add_column("Count", justify="right", style="dim")

        for row in totals:
            if row["total"] > 0:
                table.add_row(
                    row["category"],
                    f"[red]${row['total']:.2f}[/red]",
                    str(row["count"])
                )

        console.print(table)


@cli.command()
@click.option("--months", default=6, help="Number of months to show")
def trends(months):
    """Show spending trends over time."""
    conn = get_db()

    table = Table(title=f"Spending Trends (Last {months} months)")
    table.add_column("Month", style="cyan")
    table.add_column("Total Spent", justify="right")
    table.add_column("Top Category", style="green")
    table.add_column("Bar")

    now = datetime.now()
    month_totals = []

    for i in range(months - 1, -1, -1):
        # Calculate month start/end
        d = now.replace(day=1) - timedelta(days=i * 30)
        start = d.replace(day=1)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)

        start_str = start.strftime("%Y-%m-%d")
        end_str = end.strftime("%Y-%m-%d")

        totals = get_category_totals(conn, start_date=start_str, end_date=end_str)
        month_total = sum(r["total"] for r in totals if r["total"] > 0)
        top_cat = totals[0]["category"] if totals else "-"

        month_totals.append((start.strftime("%b %Y"), month_total, top_cat))

    max_total = max((t[1] for t in month_totals), default=1)

    for month_name, total, top_cat in month_totals:
        bar_len = int((total / max_total) * 30) if max_total > 0 else 0
        bar = "█" * bar_len
        table.add_row(month_name, f"${total:.2f}", top_cat, f"[red]{bar}[/red]")

    console.print(table)


@cli.command()
@click.argument("query")
def search(query):
    """Search transactions by description."""
    conn = get_db()
    transactions = get_transactions(conn, search=query)

    if not transactions:
        console.print(f"[dim]No transactions matching '{query}'[/dim]")
        return

    table = Table(title=f"Search: '{query}' ({len(transactions)} results)")
    table.add_column("Date", style="cyan")
    table.add_column("Description")
    table.add_column("Amount", justify="right")
    table.add_column("Category", style="green")

    for t in transactions[:50]:
        amount_style = "red" if t["amount"] > 0 else "green"
        table.add_row(
            t["date"],
            t["description"][:50],
            f"[{amount_style}]${abs(t['amount']):.2f}[/{amount_style}]",
            t["category"]
        )

    console.print(table)


@cli.group()
def budget():
    """Manage monthly budgets."""
    pass


@budget.command("set")
@click.argument("category")
@click.argument("amount", type=float)
def budget_set(category, amount):
    """Set a monthly budget for a category."""
    conn = get_db()
    set_budget(conn, category, amount)
    console.print(f"[green]✓[/green] Budget for [cyan]{category}[/cyan]: ${amount:.2f}/month")


@budget.command("status")
def budget_status():
    """Show current budget status."""
    conn = get_db()
    budgets = get_budgets(conn)

    if not budgets:
        console.print("[dim]No budgets set. Use 'expense budget set <category> <amount>'[/dim]")
        return

    now = datetime.now()
    start_str = now.replace(day=1).strftime("%Y-%m-%d")
    end_str = now.strftime("%Y-%m-%d")

    table = Table(title=f"Budget Status - {now.strftime('%B %Y')}")
    table.add_column("Category", style="cyan")
    table.add_column("Spent", justify="right")
    table.add_column("Budget", justify="right")
    table.add_column("Remaining", justify="right")
    table.add_column("Status")

    for b in budgets:
        totals = get_category_totals(conn, start_date=start_str, end_date=end_str)
        spent = 0
        for t in totals:
            if t["category"] == b["name"]:
                spent = t["total"]
                break

        remaining = b["budget_monthly"] - spent
        pct = (spent / b["budget_monthly"] * 100) if b["budget_monthly"] > 0 else 0

        if pct >= 100:
            status = "[red]⚠ OVER BUDGET[/red]"
        elif pct >= 80:
            status = "[yellow]⚡ Almost there[/yellow]"
        else:
            status = "[green]✓ On track[/green]"

        table.add_row(
            b["name"],
            f"${spent:.2f}",
            f"${b['budget_monthly']:.2f}",
            f"${remaining:.2f}",
            status
        )

    console.print(table)


@cli.group("rule")
def rule_group():
    """Manage categorization rules."""
    pass


@rule_group.command("add")
@click.argument("pattern")
@click.argument("category")
def rule_add(pattern, category):
    """Add a categorization rule."""
    conn = get_db()
    add_rule(conn, pattern, category)
    console.print(f"[green]✓[/green] Rule added: '{pattern}' → {category}")


@rule_group.command("list")
def rule_list():
    """List all custom rules."""
    conn = get_db()
    rules = get_rules(conn)

    if not rules:
        console.print("[dim]No custom rules. Use 'expense rule add <pattern> <category>'[/dim]")
        return

    table = Table(title="Categorization Rules")
    table.add_column("Pattern", style="cyan")
    table.add_column("Category", style="green")

    for r in rules:
        table.add_row(r["pattern"], r["category"])

    console.print(table)


@cli.command("export")
@click.option("--format", "fmt", type=click.Choice(["csv", "json"]), default="csv")
@click.option("--month", default=None, help="Filter by month (YYYY-MM)")
def export_data(fmt, month):
    """Export transactions to CSV or JSON."""
    import json as json_mod
    import csv as csv_mod
    import sys

    conn = get_db()

    start_date = None
    end_date = None
    if month:
        start = datetime.strptime(month, "%Y-%m")
        start_date = start.strftime("%Y-%m-%d")
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)
        end_date = end.strftime("%Y-%m-%d")

    transactions = get_transactions(conn, start_date=start_date, end_date=end_date)

    if fmt == "json":
        data = [{"date": t["date"], "description": t["description"],
                 "amount": t["amount"], "category": t["category"]} for t in transactions]
        click.echo(json_mod.dumps(data, indent=2))
    else:
        writer = csv_mod.writer(sys.stdout)
        writer.writerow(["date", "description", "amount", "category"])
        for t in transactions:
            writer.writerow([t["date"], t["description"], t["amount"], t["category"]])


if __name__ == "__main__":
    cli()
