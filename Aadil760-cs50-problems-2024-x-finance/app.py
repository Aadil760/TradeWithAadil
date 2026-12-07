from flask import Flask, flash, jsonify, redirect, render_template, request, session
import os

import requests

from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, login_required, lookup, usd
from helpers import apology, login_required, lookup, usd, TOP_100_STOCKS

# Configure application
app = Flask(__name__)

# Ensure templates are auto-reloaded
app.config["TEMPLATES_AUTO_RELOAD"] = True

# Custom filter
app.jinja_env.filters["usd"] = usd

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///finance.db")


@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
@login_required
def index():
    """Show portfolio of stocks with live Profit/Loss"""
    user_id = session["user_id"]
    user_cash = db.execute("SELECT cash FROM users WHERE id = ?", user_id)[0]["cash"]

    stocks = db.execute("""
        SELECT symbol,
               SUM(shares) AS shares,
               SUM(CASE WHEN shares > 0 THEN shares * price ELSE 0 END) * 1.0 /
               NULLIF(SUM(CASE WHEN shares > 0 THEN shares ELSE 0 END), 0) AS avg_buy_price
        FROM transactions
        WHERE user_id = ?
        GROUP BY symbol
        HAVING shares > 0
    """, user_id)

    portfolio = []
    total_stock_current = 0
    total_invested_cost = 0

    for stock in stocks:
        quote = lookup(stock["symbol"])
        if not quote:
            continue
        avg_price = round(float(stock["avg_buy_price"] or quote["price"]), 2)
        current_val = quote["price"] * stock["shares"]
        invested_val = avg_price * stock["shares"]
        pnl = round(current_val - invested_val, 2)
        pnl_pct = round((pnl / invested_val) * 100, 2) if invested_val > 0 else 0.0

        total_stock_current += current_val
        total_invested_cost += invested_val

        portfolio.append({
            "symbol": stock["symbol"],
            "name": quote["name"],
            "shares": stock["shares"],
            "avg_price": avg_price,
            "price": quote["price"],
            "total": current_val,
            "pnl": pnl,
            "pnl_pct": pnl_pct
        })

    total_value = user_cash + total_stock_current
    overall_pnl = round(total_stock_current - total_invested_cost, 2)
    overall_pnl_pct = round((overall_pnl / total_invested_cost) * 100, 2) if total_invested_cost > 0 else 0.0

    return render_template(
        "index.html",
        portfolio=portfolio,
        cash=user_cash,
        total_value=total_value,
        overall_pnl=overall_pnl,
        overall_pnl_pct=overall_pnl_pct
    )

@app.route("/api/portfolio")
@login_required
def api_portfolio():
    """Return live portfolio prices and P&L as JSON for silent auto-refresh"""
    user_id = session["user_id"]
    user_cash = db.execute("SELECT cash FROM users WHERE id = ?", user_id)[0]["cash"]

    stocks = db.execute("""
        SELECT symbol,
               SUM(shares) AS shares,
               SUM(CASE WHEN shares > 0 THEN shares * price ELSE 0 END) * 1.0 /
               NULLIF(SUM(CASE WHEN shares > 0 THEN shares ELSE 0 END), 0) AS avg_buy_price
        FROM transactions
        WHERE user_id = ?
        GROUP BY symbol
        HAVING shares > 0
    """, user_id)

    portfolio = []
    total_stock_current = 0
    total_invested_cost = 0

    for stock in stocks:
        quote = lookup(stock["symbol"])
        if not quote:
            continue
        avg_price = round(float(stock["avg_buy_price"] or quote["price"]), 2)
        current_val = quote["price"] * stock["shares"]
        invested_val = avg_price * stock["shares"]
        pnl = round(current_val - invested_val, 2)
        pnl_pct = round((pnl / invested_val) * 100, 2) if invested_val > 0 else 0.0

        total_stock_current += current_val
        total_invested_cost += invested_val

        portfolio.append({
            "symbol": stock["symbol"],
            "price": quote["price"],
            "total": current_val,
            "pnl": pnl,
            "pnl_pct": pnl_pct
        })

    total_value = user_cash + total_stock_current
    overall_pnl = round(total_stock_current - total_invested_cost, 2)
    overall_pnl_pct = round((overall_pnl / total_invested_cost) * 100, 2) if total_invested_cost > 0 else 0.0

    return jsonify({
        "cash": user_cash,
        "total_value": total_value,
        "overall_pnl": overall_pnl,
        "overall_pnl_pct": overall_pnl_pct,
        "portfolio": portfolio
    })

@app.route("/api/search")
@login_required
def api_search():
    """Search all NSE/BSE Indian companies dynamically via Yahoo Finance"""
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify([])
    try:
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={q}&quotesCount=10&newsCount=0"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=4).json()
        results = []
        for item in res.get("quotes", []):
            sym = item.get("symbol", "")
            if sym.endswith(".NS") or sym.endswith(".BO"):
                results.append({
                    "symbol": sym.replace(".NS", ""),
                    "name": item.get("shortname") or item.get("longname") or sym
                })
        return jsonify(results)
    except Exception:
        return jsonify([])

@app.route("/buy", methods=["GET", "POST"])
@login_required
def buy():
    """Buy shares of stock"""
    if request.method == "POST":
        symbol = request.form.get("symbol")
        shares_nbr = request.form.get("shares")

        # Ensure symbol is provided
        if not symbol:
            return apology("MISSING SYMBOL", 400)

        # Validate shares
        if not shares_nbr or not shares_nbr.isdigit() or int(shares_nbr) <= 0:
            return apology("INVALID SHARES", 400)

        shares_nbr = int(shares_nbr)

        # Lookup stock symbol
        stock_quote = lookup(symbol)
        if not stock_quote:
            return apology("INVALID SYMBOL", 400)

        # Calculate total cost
        total_cost = shares_nbr * stock_quote["price"]

        # Query user's cash
        user_cash = db.execute("SELECT cash FROM users WHERE id = ?", session["user_id"])[0]["cash"]
        if user_cash < total_cost:
            return apology("CAN'T AFFORD", 400)

        # Record the transaction in transactions table
        db.execute(
            "INSERT INTO transactions (user_id, symbol, shares, price) VALUES (?, ?, ?, ?)",
            session["user_id"], stock_quote["symbol"], shares_nbr, stock_quote["price"]
        )

        # Update user's cash
        db.execute("UPDATE users SET cash = cash - ? WHERE id = ?", total_cost, session["user_id"])

        flash("Bought!")
        return redirect("/")

    return render_template("buy.html", stocks=TOP_100_STOCKS)
@app.route("/history")
@login_required
def history():
    """Show history of transactions"""
    user_transactions = db.execute(
        "SELECT symbol, shares, price, transacted FROM transactions WHERE user_id = ? ORDER BY transacted DESC",
        session["user_id"]
    )
    return render_template("history.html", user_transactions=user_transactions)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""
    session.clear()

    if request.method == "POST":
        if not request.form.get("username"):
            return apology("must provide username", 403)
        elif not request.form.get("password"):
            return apology("must provide password", 403)

        rows = db.execute("SELECT * FROM users WHERE username = ?", request.form.get("username"))

        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], request.form.get("password")):
            return apology("invalid username and/or password", 403)

        # Remember which user has logged in
        session["user_id"] = rows[0]["id"]
        session["username"] = rows[0]["username"]
        return redirect("/")

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Log user out"""
    session.clear()
    return redirect("/")


@app.route("/quote", methods=["GET", "POST"])
@login_required
def quote():
    """Get stock quote."""
    if request.method == "POST":
        symbol = request.form.get("symbol")
        if not symbol:
            return apology("input is blank", 400)

        stock_quote = lookup(symbol)
        if not stock_quote:
            return apology("INVALID SYMBOL", 400)

        return render_template("quoted.html", symbol=stock_quote)

    return render_template("quote.html", stocks=TOP_100_STOCKS)

@app.route("/api/chart")
@login_required
def chart_data():
    """Return JSON historical data for interactive chart timeframes"""
    symbol = request.args.get("symbol", "").strip()
    period = request.args.get("period", "1mo").strip()

    if not symbol:
        return jsonify({"error": "Missing symbol"}), 400

    data = lookup(symbol, period=period)
    if not data:
        return jsonify({"error": "Not found"}), 404
    return jsonify(data)


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register user"""
    session.clear()

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not username or not password or not confirmation:
            return apology("input is blank", 400)

        if password != confirmation:
            return apology("the passwords do not match", 400)

        rows = db.execute("SELECT * FROM users WHERE username = ?", username)
        if len(rows) == 1:
            return apology("username already exist", 400)

        hashcode = generate_password_hash(password, method="pbkdf2:sha256", salt_length=8)
        db.execute("INSERT INTO users (username, hash, cash) VALUES(?, ?, ?)", username, hashcode, 100000.00)

        return redirect("/login")

    return render_template("register.html")


@app.route("/sell", methods=["GET", "POST"])
@login_required
def sell():
    """Sell shares of stock"""
    if request.method == "POST":
        symbol = request.form.get("symbol")
        shares = request.form.get("shares")

        if not symbol:
            return apology("MISSING SYMBOL", 400)

        if not shares or not shares.isdigit() or int(shares) <= 0:
            return apology("INVALID SHARES", 400)
        shares = int(shares)

        # Check owned shares from transactions table
        user_shares = db.execute(
            "SELECT SUM(shares) AS total_shares FROM transactions WHERE user_id = ? AND symbol = ?",
            session["user_id"], symbol
        )
        if not user_shares or not user_shares[0]["total_shares"] or user_shares[0]["total_shares"] < shares:
            return apology("TOO MANY SHARES", 400)

        stock_quote = lookup(symbol)
        if not stock_quote:
            return apology("INVALID SYMBOL", 400)

        sale_value = shares * stock_quote["price"]

        # Record sale as negative shares in transactions table
        db.execute(
            "INSERT INTO transactions (user_id, symbol, shares, price) VALUES (?, ?, ?, ?)",
            session["user_id"], stock_quote["symbol"], -shares, stock_quote["price"]
        )

        # Update user's cash
        db.execute("UPDATE users SET cash = cash + ? WHERE id = ?", sale_value, session["user_id"])

        flash("Sold!")
        return redirect("/")
    else:
        user_portfolio = db.execute(
            "SELECT symbol, SUM(shares) AS shares FROM transactions WHERE user_id = ? GROUP BY symbol HAVING SUM(shares) > 0",
            session["user_id"]
        )
        return render_template("sell.html", user_portfolio=user_portfolio)


@app.route("/add_cash", methods=["GET", "POST"])
@login_required
def add_cash():
    """Allow users to add cash to their account."""
    if request.method == "POST":
        amount = request.form.get("amount")

        if not amount or not amount.isdigit() or int(amount) <= 0:
            return apology("invalid amount", 400)

        db.execute("UPDATE users SET cash = cash + ? WHERE id = ?", int(amount), session["user_id"])
        flash("Cash added successfully!")
        return redirect("/")

    return render_template("add_cash.html")

@app.route("/admin")
def admin_dashboard():
    """Admin Dashboard to view all users and transactions"""
    if not session.get("is_admin"):
        return redirect("/admin_login")

    users = db.execute("SELECT id, username, cash FROM users ORDER BY id ASC")
    try:
        transactions = db.execute(
            "SELECT transactions.*, users.username FROM transactions JOIN users ON transactions.user_id = users.id ORDER BY transactions.timestamp DESC"
        )
    except Exception:
        try:
            transactions = db.execute(
                "SELECT transactions.*, users.username FROM transactions JOIN users ON transactions.id = users.id ORDER BY transactions.timestamp DESC"
            )
        except Exception:
            try:
                transactions = db.execute("SELECT * FROM transactions")
            except Exception:
                transactions = []

    return render_template(
        "admin.html",
        users=users,
        transactions=transactions,
        total_users=len(users),
        total_trades=len(transactions),
    )
    
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    """Admin Login Route"""
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == "admin" and password == "admin123":
            session["is_admin"] = True
            return redirect("/admin")
        else:
            return apology("Invalid Admin Username or Password", 403)

    return render_template("admin_login.html")


@app.route("/admin_logout")
def admin_logout():
    """Admin Logout"""
    session.pop("is_admin", None)
    return redirect("/login")
