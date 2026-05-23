"""
🤖 Crypto Price Alert Bot
Uses the CoinGecko API — completely free, no API key required.

Install dependencies:
    pip install requests

Run:
    python crypto_alert_bot.py

The bot checks prices on a loop and fires alerts when your
price targets are hit.
"""

import requests
import time
import json
import os
from datetime import datetime

ALERTS_FILE = "crypto_alerts.json"
COINGECKO_API = "https://api.coingecko.com/api/v3"

# Common coin name → CoinGecko ID mapping (you can add more)
COIN_IDS = {
    "bitcoin":   "bitcoin",
    "btc":       "bitcoin",
    "ethereum":  "ethereum",
    "eth":       "ethereum",
    "solana":    "solana",
    "sol":       "solana",
    "cardano":   "cardano",
    "ada":       "cardano",
    "dogecoin":  "dogecoin",
    "doge":      "dogecoin",
    "xrp":       "ripple",
    "ripple":    "ripple",
    "litecoin":  "litecoin",
    "ltc":       "litecoin",
    "chainlink": "chainlink",
    "link":      "chainlink",
    "polygon":   "matic-network",
    "matic":     "matic-network",
    "avalanche": "avalanche-2",
    "avax":      "avalanche-2",
}


# ── Data helpers ──────────────────────────────────────────────────────────────

def load_alerts() -> list:
    if os.path.exists(ALERTS_FILE):
        with open(ALERTS_FILE, "r") as f:
            return json.load(f)
    return []


def save_alerts(alerts: list) -> None:
    with open(ALERTS_FILE, "w") as f:
        json.dump(alerts, f, indent=2)


# ── API helpers ───────────────────────────────────────────────────────────────

def resolve_coin_id(name: str) -> str | None:
    """Convert a common name/ticker to a CoinGecko coin ID."""
    return COIN_IDS.get(name.lower().strip())


def get_prices(coin_ids: list[str]) -> dict:
    """
    Fetch current USD prices for a list of CoinGecko coin IDs.
    Returns a dict like: {"bitcoin": 67432.12, "ethereum": 3521.88}
    """
    ids_param = ",".join(coin_ids)
    url = f"{COINGECKO_API}/simple/price"
    params = {
        "ids":           ids_param,
        "vs_currencies": "usd",
        "include_24hr_change": "true",
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"⚠️  API error: {e}")
        return {}


def get_coin_info(coin_id: str) -> dict:
    """Fetch detailed info (name, symbol, price, market cap, etc.)."""
    url = f"{COINGECKO_API}/coins/{coin_id}"
    params = {"localization": "false", "tickers": "false",
              "community_data": "false", "developer_data": "false"}
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"⚠️  API error: {e}")
        return {}


# ── Features ──────────────────────────────────────────────────────────────────

def check_price(coin_input: str) -> None:
    """Look up the current price of a coin."""
    coin_id = resolve_coin_id(coin_input)
    if not coin_id:
        print(f"❌ Unknown coin: '{coin_input}'. Try btc, eth, sol, doge, etc.")
        return

    print(f"\n🔍 Fetching price for {coin_input.upper()}...")
    data = get_prices([coin_id])

    if not data or coin_id not in data:
        print("❌ Could not fetch price. Check your internet connection.")
        return

    price     = data[coin_id]["usd"]
    change_24 = data[coin_id].get("usd_24h_change", 0)
    arrow     = "▲" if change_24 >= 0 else "▼"

    print(f"\n  🪙  {coin_input.upper()} ({coin_id})")
    print(f"  💵 Price      : ${price:,.4f}")
    print(f"  📊 24h Change : {arrow} {change_24:+.2f}%")
    print(f"  🕐 Updated    : {datetime.now().strftime('%I:%M:%S %p')}")


def check_multiple(coins_input: str) -> None:
    """Look up prices for several coins at once."""
    names = [c.strip() for c in coins_input.split(",") if c.strip()]
    coin_map = {}  # coin_id → original input name
    for name in names:
        cid = resolve_coin_id(name)
        if cid:
            coin_map[cid] = name
        else:
            print(f"  ⚠️  Skipping unknown coin: {name}")

    if not coin_map:
        return

    data = get_prices(list(coin_map.keys()))

    print(f"\n{'Coin':<12} {'Price (USD)':>14} {'24h Change':>12}  {'Updated'}")
    print("-" * 55)
    for cid, original in coin_map.items():
        if cid in data:
            price     = data[cid]["usd"]
            change_24 = data[cid].get("usd_24h_change", 0)
            arrow     = "▲" if change_24 >= 0 else "▼"
            ts        = datetime.now().strftime("%I:%M %p")
            print(f"  {original.upper():<10} ${price:>13,.4f} {arrow}{change_24:>+9.2f}%  {ts}")
    print("-" * 55)


def add_alert(alerts: list) -> None:
    """Set a price alert for a coin."""
    coin_input = input("Enter coin (e.g. btc, eth, sol): ").strip()
    coin_id    = resolve_coin_id(coin_input)
    if not coin_id:
        print(f"❌ Unknown coin: '{coin_input}'")
        return

    print("Alert type:")
    print("  1 - Alert when price goes ABOVE a target")
    print("  2 - Alert when price goes BELOW a target")
    a_type = input("Choice: ").strip()
    direction = "above" if a_type == "1" else "below"

    price_str = input(f"Target price (USD): $").strip().replace("$", "").replace(",", "")
    try:
        target = float(price_str)
        if target <= 0:
            raise ValueError
    except ValueError:
        print("❌ Invalid price.")
        return

    alert = {
        "coin":      coin_input.upper(),
        "coin_id":   coin_id,
        "direction": direction,
        "target":    target,
        "created":   datetime.now().strftime("%Y-%m-%d %H:%M"),
        "triggered": False,
    }
    alerts.append(alert)
    save_alerts(alerts)
    print(f"✅ Alert set: Notify me when {coin_input.upper()} goes {direction} ${target:,.4f}")


def view_alerts(alerts: list) -> None:
    """Display all active alerts."""
    active = [a for a in alerts if not a["triggered"]]
    if not active:
        print("\n📭 No active alerts.")
        return

    print(f"\n🔔 Active Alerts ({len(active)}):")
    print("-" * 55)
    for i, a in enumerate(active, 1):
        arrow = "▲" if a["direction"] == "above" else "▼"
        print(f"  {i}. {a['coin']:<10} {arrow} ${a['target']:>12,.4f}   (set {a['created']})")
    print("-" * 55)


def delete_alert(alerts: list) -> None:
    """Remove an alert by number."""
    active = [a for a in alerts if not a["triggered"]]
    if not active:
        print("\n📭 No active alerts to delete.")
        return

    view_alerts(alerts)
    idx_str = input("Enter alert number to delete: ").strip()
    try:
        idx = int(idx_str) - 1
        to_delete = active[idx]
        alerts.remove(to_delete)
        save_alerts(alerts)
        print(f"🗑️  Deleted alert for {to_delete['coin']}.")
    except (ValueError, IndexError):
        print("❌ Invalid selection.")


def run_bot(alerts: list, interval_seconds: int = 30) -> None:
    """
    Continuously poll prices and fire alerts when targets are hit.
    Press Ctrl+C to stop.
    """
    active = [a for a in alerts if not a["triggered"]]
    if not active:
        print("\n📭 No active alerts. Add some first!")
        return

    print(f"\n🤖 Bot started. Checking every {interval_seconds}s. Press Ctrl+C to stop.\n")

    try:
        while True:
            # Get unique coin IDs
            coin_ids = list({a["coin_id"] for a in active})
            data     = get_prices(coin_ids)
            now      = datetime.now().strftime("%I:%M:%S %p")

            if data:
                # Show current prices
                price_line = "  ".join(
                    f"{a['coin']} ${data[a['coin_id']]['usd']:,.2f}"
                    for a in active if a["coin_id"] in data
                )
                print(f"[{now}] {price_line}")

                # Check each alert
                for a in active[:]:  # iterate a copy so we can modify
                    cid   = a["coin_id"]
                    price = data.get(cid, {}).get("usd")
                    if price is None:
                        continue

                    triggered = (
                        (a["direction"] == "above" and price >= a["target"]) or
                        (a["direction"] == "below" and price <= a["target"])
                    )

                    if triggered:
                        arrow = "▲" if a["direction"] == "above" else "▼"
                        print(f"\n  🚨🚨 ALERT TRIGGERED! 🚨🚨")
                        print(f"  {a['coin']} is now ${price:,.4f} "
                              f"({arrow} your target of ${a['target']:,.4f})")
                        print(f"  Time: {now}\n")
                        a["triggered"] = True
                        save_alerts(alerts)
                        active.remove(a)

                if not active:
                    print("\n✅ All alerts triggered. Bot stopping.")
                    break

            time.sleep(interval_seconds)

    except KeyboardInterrupt:
        print("\n\n🛑 Bot stopped by user.")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    alerts = load_alerts()

    print("=" * 45)
    print("       🤖 Crypto Price Alert Bot")
    print(f"       {datetime.now().strftime('%B %d, %Y')}")
    print("=" * 45)
    print("Supported: BTC, ETH, SOL, DOGE, ADA, XRP,")
    print("           LTC, LINK, MATIC, AVAX and more")

    while True:
        print("\nOptions:")
        print("  1 - Check a coin's price")
        print("  2 - Check multiple coins at once")
        print("  3 - Add a price alert")
        print("  4 - View active alerts")
        print("  5 - Delete an alert")
        print("  6 - Run the alert bot")
        print("  q - Quit")

        choice = input("\nEnter choice: ").strip().lower()

        if choice == "q":
            print("\n👋 Goodbye! Happy trading!\n")
            break
        elif choice == "1":
            coin = input("Enter coin (btc, eth, sol, ...): ").strip()
            check_price(coin)
        elif choice == "2":
            coins = input("Enter coins separated by commas (e.g. btc, eth, sol): ").strip()
            check_multiple(coins)
        elif choice == "3":
            add_alert(alerts)
        elif choice == "4":
            view_alerts(alerts)
        elif choice == "5":
            delete_alert(alerts)
        elif choice == "6":
            secs = input("Check interval in seconds (default 30): ").strip() or "30"
            try:
                interval = int(secs)
            except ValueError:
                interval = 30
            run_bot(alerts, interval)
        else:
            print("⚠️  Invalid option.")


if __name__ == "__main__":
    main()
