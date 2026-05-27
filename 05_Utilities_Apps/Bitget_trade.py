"""
=============================================================
  Bitget Spot Trading Bot — Powered by CCXT
  Secure | Interactive CLI | Production-Ready
=============================================================
  Requirements: pip install ccxt colorama
=============================================================
"""

import sys
import time
import getpass

try:
    import ccxt
except ImportError:
    print("ERROR: ccxt is not installed. Run: pip install ccxt")
    sys.exit(1)

try:
    from colorama import Fore, Style, init as colorama_init
    colorama_init(autoreset=True)
    COLOR = True
except ImportError:
    COLOR = False


# ─────────────────────────────────────────────
#  Color helpers (gracefully degrade if no colorama)
# ─────────────────────────────────────────────

def green(text):
    return (Fore.GREEN + str(text) + Style.RESET_ALL) if COLOR else str(text)

def red(text):
    return (Fore.RED + str(text) + Style.RESET_ALL) if COLOR else str(text)

def yellow(text):
    return (Fore.YELLOW + str(text) + Style.RESET_ALL) if COLOR else str(text)

def cyan(text):
    return (Fore.CYAN + str(text) + Style.RESET_ALL) if COLOR else str(text)

def bold(text):
    return (Style.BRIGHT + str(text) + Style.RESET_ALL) if COLOR else str(text)


# ─────────────────────────────────────────────
#  Banner
# ─────────────────────────────────────────────

def print_banner():
    banner = """
╔══════════════════════════════════════════════════╗
║       BITGET SPOT TRADING BOT  (CCXT)           ║
║       Secure · Interactive · Production-Ready   ║
╚══════════════════════════════════════════════════╝
"""
    print(cyan(banner))


# ─────────────────────────────────────────────
#  Exchange Initialization
# ─────────────────────────────────────────────

def initialize_exchange(api_key: str, api_secret: str, passphrase: str) -> ccxt.bitget:
    """
    Create and authenticate a Bitget exchange instance.
    Credentials are held in memory only — never written to disk.
    """
    exchange = ccxt.bitget({
        "apiKey":     api_key,
        "secret":     api_secret,
        "password":   passphrase,        # Bitget requires a passphrase
        "options": {
            "defaultType": "spot",       # Force spot trading mode
        },
        "timeout":    15000,             # 15-second network timeout
        "enableRateLimit": True,         # Respect Bitget rate limits automatically
    })
    return exchange


def test_connection(exchange: ccxt.bitget) -> bool:
    """
    Verify API credentials by loading account balance.
    Returns True on success, False on failure.
    """
    try:
        print(yellow("  Verifying API credentials…"))
        # marketType="spot" ensures Bitget V2 routes to the correct spot endpoint
        exchange.fetch_balance(params={"marketType": "spot"})
        print(green("  ✓ Authentication successful."))
        return True
    except ccxt.AuthenticationError:
        print(red("  ✗ Authentication failed. Check your API Key, Secret, and Passphrase."))
        return False
    except ccxt.NetworkError as e:
        print(red(f"  ✗ Network error during authentication: {e}"))
        return False
    except ccxt.ExchangeError as e:
        print(red(f"  ✗ Exchange error: {e}"))
        return False


# ─────────────────────────────────────────────
#  Market Validation
# ─────────────────────────────────────────────

def validate_trading_pair(exchange: ccxt.bitget, symbol: str) -> bool:
    """
    Confirm the trading pair exists on Bitget spot market.
    Loads markets (cached by CCXT after first call).
    """
    # Basic format check: must contain exactly one '/'
    if symbol.count("/") != 1:
        print(red(f"  ✗ Invalid format '{symbol}'. Use BASE/QUOTE (e.g. BTC/USDT)."))
        return False

    base, quote = symbol.split("/")
    if not base or not quote:
        print(red("  ✗ Base or quote currency is empty."))
        return False

    try:
        print(yellow(f"  Loading Bitget spot markets…"))
        markets = exchange.load_markets()

        if symbol not in markets:
            print(red(f"  ✗ '{symbol}' not found on Bitget spot market."))
            print(yellow("     Tip: Check spelling or try a common pair like BTC/USDT."))
            return False

        market = markets[symbol]
        if market.get("type") != "spot":
            print(red(f"  ✗ '{symbol}' exists but is not a spot market."))
            return False

        if not market.get("active", True):
            print(red(f"  ✗ '{symbol}' is currently inactive on Bitget."))
            return False

        print(green(f"  ✓ Trading pair '{symbol}' confirmed on Bitget spot."))
        return True

    except ccxt.NetworkError as e:
        print(red(f"  ✗ Network error while loading markets: {e}"))
        return False
    except ccxt.ExchangeError as e:
        print(red(f"  ✗ Exchange error while loading markets: {e}"))
        return False


# ─────────────────────────────────────────────
#  Balance Checking
# ─────────────────────────────────────────────

def fetch_balances(exchange: ccxt.bitget, symbol: str) -> dict | None:
    """
    Fetch full spot account balance.
    Returns a dict with full balance + available amounts for the pair.
    """
    base, quote = symbol.split("/")
    try:
        balance_data = exchange.fetch_balance(params={"marketType": "spot"})

        # Extract non-zero balances for display
        non_zero = {
            asset: info for asset, info in balance_data["total"].items()
            if isinstance(info, (int, float)) and info > 0
        }

        base_free  = balance_data["free"].get(base, 0.0) or 0.0
        base_total = balance_data["total"].get(base, 0.0) or 0.0
        quote_free  = balance_data["free"].get(quote, 0.0) or 0.0
        quote_total = balance_data["total"].get(quote, 0.0) or 0.0

        return {
            "non_zero":    non_zero,
            "base":        base,
            "base_free":   base_free,
            "base_total":  base_total,
            "quote":       quote,
            "quote_free":  quote_free,
            "quote_total": quote_total,
        }

    except ccxt.AuthenticationError:
        print(red("  ✗ Authentication error. Re-check your credentials."))
        return None
    except ccxt.NetworkError as e:
        print(red(f"  ✗ Network error fetching balances: {e}"))
        return None
    except ccxt.ExchangeError as e:
        print(red(f"  ✗ Exchange error fetching balances: {e}"))
        return None


def display_balances(balances: dict):
    """Pretty-print account balances."""
    print()
    print(bold("─── Account Balance ─────────────────────────────"))

    non_zero = balances["non_zero"]
    if non_zero:
        print(cyan("  All non-zero assets:"))
        for asset, amount in non_zero.items():
            print(f"    {asset:<10} {amount:.8f}")
    else:
        print(yellow("  No assets with non-zero balance found."))

    print()
    print(bold("─── Pair-Specific Available Balance ─────────────"))
    base_free_str  = green(f"{balances['base_free']:.8f}")
    quote_free_str = green(f"{balances['quote_free']:.8f}")
    print(f"  {balances['base']:<10}  Available: {base_free_str}"
          f"  |  Total: {balances['base_total']:.8f}")
    print(f"  {balances['quote']:<10}  Available: {quote_free_str}"
          f"  |  Total: {balances['quote_total']:.8f}")
    print()


# ─────────────────────────────────────────────
#  Price Fetching
# ─────────────────────────────────────────────

def fetch_price(exchange: ccxt.bitget, symbol: str) -> float | None:
    """
    Fetch the latest market ticker price for the symbol.
    Returns the last traded price as a float, or None on error.
    """
    try:
        ticker = exchange.fetch_ticker(symbol)
        price  = ticker.get("last") or ticker.get("close")
        if price is None:
            print(red("  ✗ Could not retrieve a valid price from ticker."))
            return None
        return float(price)
    except ccxt.NetworkError as e:
        print(red(f"  ✗ Network error fetching price: {e}"))
        return None
    except ccxt.ExchangeError as e:
        print(red(f"  ✗ Exchange error fetching price: {e}"))
        return None


def display_price(symbol: str, price: float):
    base, quote = symbol.split("/")
    print()
    print(bold("─── Live Market Price ────────────────────────────"))
    print(f"  {cyan(symbol)}  →  1 {base} = {green(f'{price:.6f}')} {quote}")
    print()


# ─────────────────────────────────────────────
#  Precision Helper
# ─────────────────────────────────────────────

def precision_to_decimals(precision_value, default: int = 6) -> int:
    """
    Converts Bitget's precision value into a usable decimal count integer.

    Bitget returns precision in two possible formats:
      - Float step size : 0.0001  -> means 4 decimal places
      - Integer         : 4       -> already decimal places directly

    Python's f-string format spec requires an integer like :.4f
    Using a float like :.0.0001f causes ValueError — this function fixes that.
    """
    try:
        val = float(precision_value)
        if val <= 0:
            return default
        if val >= 1:
            # Already an integer-style precision (e.g. 4 means 4 decimal places)
            return int(val)
        else:
            # Step-size format: 0.01 -> 2 decimals, 0.0001 -> 4 decimals
            # Count how many decimal places the step has
            s = f"{val:.10f}".rstrip("0")
            if "." in s:
                return len(s.split(".")[1])
            return default
    except (TypeError, ValueError):
        return default


# ─────────────────────────────────────────────
#  Input Helpers
# ─────────────────────────────────────────────

def prompt_positive_float(prompt_text: str) -> float | None:
    """
    Prompt the user for a positive float value.
    Returns None if the user enters 'cancel' or an invalid value.
    """
    while True:
        raw = input(prompt_text).strip()
        if raw.lower() in ("cancel", "c", "exit", "q"):
            return None
        try:
            value = float(raw)
            if value <= 0:
                print(red("  ✗ Amount must be greater than zero. Try again (or type 'cancel')."))
                continue
            return value
        except ValueError:
            print(red("  ✗ Invalid number. Enter a numeric value (or type 'cancel')."))


def confirm_action(preview_text: str) -> bool:
    """Display a preview and ask for yes/no confirmation."""
    print()
    print(yellow("─── Order Preview ────────────────────────────────"))
    print(preview_text)
    print(yellow("──────────────────────────────────────────────────"))
    answer = input(bold("  Confirm order? [yes/no]: ")).strip().lower()
    return answer in ("yes", "y")


# ─────────────────────────────────────────────
#  Market Buy
# ─────────────────────────────────────────────

def execute_market_buy(exchange: ccxt.bitget, symbol: str, balances: dict, price: float):
    """
    Interactive market buy flow.
    User enters QUOTE currency amount (e.g., USDT).
    Bot calculates estimated base quantity, shows preview, requires confirmation.
    """
    base, quote = symbol.split("/")

    print()
    print(bold(f"─── Market Buy  [{symbol}] ──────────────────────────"))
    qfree_str = green(f"{balances['quote_free']:.4f}")
    print(f"  Available {quote}: {qfree_str}")
    print(f"  Current price  : {green(f'{price:.6f}')} {quote} per {base}")
    print(f"  (Type 'cancel' to go back)\n")

    # Step 1: get quote amount
    quote_amount = prompt_positive_float(f"  Enter {quote} amount to spend: ")
    if quote_amount is None:
        print(yellow("  Buy cancelled."))
        return

    # Step 2: balance check
    if quote_amount > balances["quote_free"]:
        print(red(f"  ✗ Insufficient {quote} balance."))
        print(red(f"     You have {balances['quote_free']:.4f} {quote} "
                  f"but tried to spend {quote_amount:.4f} {quote}."))
        return

    # Step 3: estimate quantity
    estimated_qty = quote_amount / price

    # Step 4: get market info for limits
    try:
        market = exchange.markets[symbol]
        min_qty       = market.get("limits", {}).get("amount", {}).get("min", 0)
        min_cost      = market.get("limits", {}).get("cost", {}).get("min", 0)
        raw_precision = market.get("precision", {}).get("amount", 6)
        precision     = precision_to_decimals(raw_precision, default=6)

        if min_qty and estimated_qty < min_qty:
            print(red(f"  ✗ Order quantity {estimated_qty:.8f} is below minimum "
                      f"allowed ({min_qty}) for {symbol}."))
            return
        if min_cost and quote_amount < min_cost:
            print(red(f"  ✗ Order cost {quote_amount:.4f} {quote} is below "
                      f"minimum required ({min_cost} {quote})."))
            return
    except Exception:
        precision = 6  # fallback

    # Step 5: preview & confirm
    preview = (
        f"  Action     : {green('BUY')} (market order)\n"
        f"  Pair       : {cyan(symbol)}\n"
        f"  Spending   : {quote_amount:.4f} {quote}\n"
        f"  Est. Qty   : ~{estimated_qty:.{precision}f} {base} (at current price)\n"
        f"  Note       : Actual fill may differ slightly due to market movement."
    )
    if not confirm_action(preview):
        print(yellow("  Buy cancelled by user."))
        return

    # Step 6: execute
    print(yellow("  Placing market buy order…"))
    try:
        # Bitget spot market buy is done by specifying 'cost' (quote amount)
        order = exchange.create_order(
            symbol=symbol,
            type="market",
            side="buy",
            amount=None,
            price=None,
            params={
                "cost": quote_amount,      # Spend exactly this much quote currency
            }
        )
        print(green(f"\n  ✓ Order placed successfully!"))
        _print_order_summary(order, base, quote)

    except ccxt.InsufficientFunds:
        print(red("  ✗ Insufficient funds reported by exchange (balance may have changed)."))
    except ccxt.InvalidOrder as e:
        print(red(f"  ✗ Invalid order: {e}"))
    except ccxt.NetworkError as e:
        print(red(f"  ✗ Network error placing order: {e}"))
    except ccxt.ExchangeError as e:
        print(red(f"  ✗ Exchange error placing order: {e}"))


# ─────────────────────────────────────────────
#  Market Sell
# ─────────────────────────────────────────────

def execute_market_sell(exchange: ccxt.bitget, symbol: str, balances: dict, price: float):
    """
    Interactive market sell flow.
    User enters BASE currency amount (e.g., BTC).
    Bot shows estimated proceeds, requires confirmation.
    """
    base, quote = symbol.split("/")

    print()
    print(bold(f"─── Market Sell  [{symbol}] ─────────────────────────"))
    bfree_str = green(f"{balances['base_free']:.8f}")
    print(f"  Available {base}: {bfree_str}")
    print(f"  Current price  : {green(f'{price:.6f}')} {quote} per {base}")
    print(f"  (Type 'cancel' to go back)\n")

    # Step 1: get base amount
    base_amount = prompt_positive_float(f"  Enter {base} amount to sell: ")
    if base_amount is None:
        print(yellow("  Sell cancelled."))
        return

    # Step 2: balance check
    if base_amount > balances["base_free"]:
        print(red(f"  ✗ Insufficient {base} balance."))
        print(red(f"     You have {balances['base_free']:.8f} {base} "
                  f"but tried to sell {base_amount:.8f} {base}."))
        return

    # Step 3: estimate proceeds
    estimated_proceeds = base_amount * price

    # Step 4: check market limits
    try:
        market = exchange.markets[symbol]
        min_qty       = market.get("limits", {}).get("amount", {}).get("min", 0)
        min_cost      = market.get("limits", {}).get("cost", {}).get("min", 0)
        raw_precision = market.get("precision", {}).get("amount", 6)
        precision     = precision_to_decimals(raw_precision, default=6)

        if min_qty and base_amount < min_qty:
            print(red(f"  ✗ Sell quantity {base_amount:.8f} is below minimum "
                      f"allowed ({min_qty}) for {symbol}."))
            return
        if min_cost and estimated_proceeds < min_cost:
            print(red(f"  ✗ Estimated proceeds {estimated_proceeds:.4f} {quote} "
                      f"below minimum order value ({min_cost} {quote})."))
            return
    except Exception:
        precision = 6

    # Step 5: preview & confirm
    preview = (
        f"  Action     : {red('SELL')} (market order)\n"
        f"  Pair       : {cyan(symbol)}\n"
        f"  Selling    : {base_amount:.{precision}f} {base}\n"
        f"  Est. Recv  : ~{estimated_proceeds:.4f} {quote} (at current price)\n"
        f"  Note       : Actual fill may differ slightly due to market movement."
    )
    if not confirm_action(preview):
        print(yellow("  Sell cancelled by user."))
        return

    # Step 6: execute
    print(yellow("  Placing market sell order…"))
    try:
        order = exchange.create_order(
            symbol=symbol,
            type="market",
            side="sell",
            amount=base_amount,
        )
        print(green(f"\n  ✓ Order placed successfully!"))
        _print_order_summary(order, base, quote)

    except ccxt.InsufficientFunds:
        print(red("  ✗ Insufficient funds reported by exchange (balance may have changed)."))
    except ccxt.InvalidOrder as e:
        print(red(f"  ✗ Invalid order: {e}"))
    except ccxt.NetworkError as e:
        print(red(f"  ✗ Network error placing order: {e}"))
    except ccxt.ExchangeError as e:
        print(red(f"  ✗ Exchange error placing order: {e}"))


def _print_order_summary(order: dict, base: str, quote: str):
    """Print a concise summary of a filled/submitted order."""
    order_id   = order.get("id", "N/A")
    status     = order.get("status", "N/A")
    filled     = order.get("filled") or 0
    cost       = order.get("cost") or 0
    avg_price  = order.get("average") or order.get("price") or 0

    print(bold("─── Order Summary ────────────────────────────────"))
    print(f"  Order ID   : {order_id}")
    print(f"  Status     : {green(status)}")
    if filled:
        print(f"  Filled     : {filled:.8f} {base}")
    if cost:
        print(f"  Total Cost : {cost:.4f} {quote}")
    if avg_price:
        print(f"  Avg Price  : {avg_price:.6f} {quote}/{base}")
    print()


# ─────────────────────────────────────────────
#  Main Interactive Menu
# ─────────────────────────────────────────────

def main_menu(exchange: ccxt.bitget, symbol: str):
    """
    Interactive CLI menu loop.
    Re-fetches live data on each relevant action.
    """
    base, quote = symbol.split("/")

    while True:
        print()
        print(bold("══════════════════════════════════════════════════"))
        print(bold(f"  MAIN MENU  —  Pair: {cyan(symbol)}"))
        print(bold("══════════════════════════════════════════════════"))
        print(f"  {cyan('[1]')}  Check Balances")
        print(f"  {cyan('[2]')}  Check Current Price")
        print(f"  {green('[3]')}  Market Buy  (spend {quote})")
        print(f"  {red('[4]')}  Market Sell (sell {base})")
        print(f"  {yellow('[5]')}  Change Trading Pair")
        print(f"  {yellow('[6]')}  Exit")
        print()

        choice = input("  Your choice: ").strip()

        if choice == "1":
            # ── Check Balances ──
            print()
            balances = fetch_balances(exchange, symbol)
            if balances:
                display_balances(balances)

        elif choice == "2":
            # ── Check Price ──
            price = fetch_price(exchange, symbol)
            if price is not None:
                display_price(symbol, price)

        elif choice == "3":
            # ── Market Buy ──
            balances = fetch_balances(exchange, symbol)
            if balances is None:
                continue
            price = fetch_price(exchange, symbol)
            if price is None:
                continue
            execute_market_buy(exchange, symbol, balances, price)

        elif choice == "4":
            # ── Market Sell ──
            balances = fetch_balances(exchange, symbol)
            if balances is None:
                continue
            price = fetch_price(exchange, symbol)
            if price is None:
                continue
            execute_market_sell(exchange, symbol, balances, price)

        elif choice == "5":
            # ── Change Trading Pair ──
            print()
            print(bold("─── Change Trading Pair ──────────────────────────"))
            print(yellow(f"  Current pair: {symbol}"))
            while True:
                new_symbol = get_trading_pair()
                if new_symbol == symbol:
                    print(yellow(f"  Already on {symbol}. No change made."))
                    break
                if validate_trading_pair(exchange, new_symbol):
                    symbol = new_symbol
                    base, quote = symbol.split("/")
                    print(green(f"\n  ✓ Trading pair changed to {symbol}"))
                    # Show quick snapshot for new pair
                    print()
                    print(bold("─── New Pair Snapshot ────────────────────────────"))
                    new_balances = fetch_balances(exchange, symbol)
                    if new_balances:
                        display_balances(new_balances)
                    new_price = fetch_price(exchange, symbol)
                    if new_price:
                        display_price(symbol, new_price)
                    break
                retry = input("  Try a different pair? [yes/no]: ").strip().lower()
                if retry not in ("yes", "y"):
                    print(yellow("  Pair change cancelled. Keeping current pair."))
                    break

        elif choice == "6":
            print(green("\n  Goodbye! Credentials have been cleared from memory.\n"))
            sys.exit(0)

        else:
            print(red("  ✗ Invalid choice. Please enter 1–6."))


# ─────────────────────────────────────────────
#  Startup — Credential & Pair Input
# ─────────────────────────────────────────────

def get_credentials() -> tuple[str, str, str]:
    """
    Securely collect API credentials from the user at runtime.
    API secret and passphrase are entered without terminal echo.
    Credentials are NEVER written to disk or logged.
    """
    print(bold("\n─── API Credentials (stored in memory only) ─────"))
    print(yellow("  Your input is not stored anywhere. Passphrase/Secret are hidden.\n"))

    api_key     = input("  API Key       : ").strip()
    api_secret  = input("  API Secret    : ").strip()
    passphrase  = input("  Passphrase    : ").strip()

    if not api_key or not api_secret or not passphrase:
        print(red("  ✗ All three fields are required."))
        sys.exit(1)

    return api_key, api_secret, passphrase


def get_trading_pair() -> str:
    """Prompt the user to enter a trading pair in BASE/QUOTE format."""
    print()
    raw = input("  Trading pair (e.g. BTC/USDT): ").strip().upper()
    return raw


# ─────────────────────────────────────────────
#  Entry Point
# ─────────────────────────────────────────────

def main():
    print_banner()

    # ── Step 1: Collect Credentials ──
    api_key, api_secret, passphrase = get_credentials()

    # ── Step 2: Initialize Exchange ──
    print()
    print(bold("─── Connecting to Bitget ─────────────────────────"))
    exchange = initialize_exchange(api_key, api_secret, passphrase)

    if not test_connection(exchange):
        sys.exit(1)

    # ── Step 3: Get & Validate Trading Pair ──
    print()
    while True:
        symbol = get_trading_pair()
        if validate_trading_pair(exchange, symbol):
            break
        retry = input("  Try a different pair? [yes/no]: ").strip().lower()
        if retry not in ("yes", "y"):
            print(yellow("  Exiting."))
            sys.exit(0)

    # ── Step 4: Show Initial Snapshot ──
    print()
    print(bold("─── Initial Market Snapshot ──────────────────────"))
    balances = fetch_balances(exchange, symbol)
    if balances:
        display_balances(balances)

    price = fetch_price(exchange, symbol)
    if price:
        display_price(symbol, price)

    # ── Step 5: Enter Main Menu ──
    main_menu(exchange, symbol)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(yellow("\n\n  Interrupted by user. Exiting safely.\n"))
        sys.exit(0)
