import yfinance as yf
from flask import redirect, render_template, session
from functools import wraps


def apology(message, code=400):
    """Render message as an apology to user."""

    def escape(s):
        for old, new in [
            ("-", "--"),
            (" ", "-"),
            ("_", "__"),
            ("?", "~q"),
            ("%", "~p"),
            ("#", "~h"),
            ("/", "~s"),
            ('"', "''"),
        ]:
            s = s.replace(old, new)
        return s

    return render_template("apology.html", top=code, bottom=escape(message)), code


def login_required(f):
    """Decorate routes to require login."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)

    return decorated_function


def lookup(symbol, period="1mo"):
    """Look up live quote + historical chart data (1wk, 1mo, 6mo, 1y) for Indian stocks."""
    symbol = symbol.strip().upper()
    if not (symbol.endswith(".NS") or symbol.endswith(".BO")):
        query_symbol = f"{symbol}.NS"
    else:
        query_symbol = symbol

    valid_periods = {"1wk", "1mo", "6mo", "1y"}
    if period not in valid_periods:
        period = "1mo"

    try:
        ticker = yf.Ticker(query_symbol)
        hist = ticker.history(period=period)

        if hist.empty:
            return None

        date_fmt = "%d %b '%y" if period in {"6mo", "1y"} else "%d %b"
        dates = [d.strftime(date_fmt) for d in hist.index]
        prices = [round(float(p), 2) for p in hist["Close"]]

        current_price = prices[-1]
        start_price = prices[0]
        change = round(current_price - start_price, 2)
        change_pct = round((change / start_price) * 100, 2) if start_price else 0.0

        company_name = ticker.info.get("shortName") or query_symbol

        return {
            "name": company_name,
            "price": current_price,
            "symbol": query_symbol,
            "dates": dates,
            "prices": prices,
            "change": change,
            "change_pct": change_pct
        }
    except Exception as e:
        print(f"Lookup error: {e}")
        return None

def usd(value):
    """Format value as Indian Rupees (INR)."""
    return f"₹{value:,.2f}"

TOP_100_STOCKS = [
    ("RELIANCE", "Reliance Industries Ltd."),
    ("HDFCBANK", "HDFC Bank Ltd."),
    ("BHARTIARTL", "Bharti Airtel Ltd."),
    ("ICICIBANK", "ICICI Bank Ltd."),
    ("SBIN", "State Bank of India"),
    ("TCS", "Tata Consultancy Services Ltd."),
    ("BAJFINANCE", "Bajaj Finance Ltd."),
    ("LT", "Larsen & Toubro Ltd."),
    ("KOTAKBANK", "Kotak Mahindra Bank Ltd."),
    ("HINDUNILVR", "Hindustan Unilever Ltd."),
    ("LICI", "Life Insurance Corporation of India"),
    ("INFY", "Infosys Ltd."),
    ("SUNPHARMA", "Sun Pharmaceutical Industries Ltd."),
    ("AXISBANK", "Axis Bank Ltd."),
    ("ADANIPORTS", "Adani Ports and Special Economic Zone Ltd."),
    ("MARUTI", "Maruti Suzuki India Ltd."),
    ("M&M", "Mahindra & Mahindra Ltd."),
    ("TITAN", "Titan Company Ltd."),
    ("HCLTECH", "HCL Technologies Ltd."),
    ("ADANIPOWER", "Adani Power Ltd."),
    ("ITC", "ITC Ltd."),
    ("HAL", "Hindustan Aeronautics Ltd."),
    ("ADANIENT", "Adani Enterprises Ltd."),
    ("ULTRACEMCO", "UltraTech Cement Ltd."),
    ("ETERNAL", "Eternal Ltd. (Zomato)"),
    ("DIVISLAB", "Divi's Laboratories Ltd."),
    ("JSWSTEEL", "JSW Steel Ltd."),
    ("NTPC", "NTPC Ltd."),
    ("BEL", "Bharat Electronics Ltd."),
    ("BAJAJFINSV", "Bajaj Finserv Ltd."),
    ("ONGC", "Oil and Natural Gas Corporation Ltd."),
    ("BAJAJ-AUTO", "Bajaj Auto Ltd."),
    ("NESTLEIND", "Nestle India Ltd."),
    ("ASIANPAINT", "Asian Paints Ltd."),
    ("POWERGRID", "Power Grid Corporation of India Ltd."),
    ("COALINDIA", "Coal India Ltd."),
    ("DMART", "Avenue Supermarts Ltd. (DMart)"),
    ("HINDZINC", "Hindustan Zinc Ltd."),
    ("EICHERMOT", "Eicher Motors Ltd."),
    ("INDIGO", "InterGlobe Aviation Ltd. (IndiGo)"),
    ("SHRIRAMFIN", "Shriram Finance Ltd."),
    ("TVSMOTOR", "TVS Motor Company Ltd."),
    ("GRASIM", "Grasim Industries Ltd."),
    ("TATASTEEL", "Tata Steel Ltd."),
    ("HINDALCO", "Hindalco Industries Ltd."),
    ("IOC", "Indian Oil Corporation Ltd."),
    ("DLF", "DLF Ltd."),
    ("ADANIGREEN", "Adani Green Energy Ltd."),
    ("WIPRO", "Wipro Ltd."),
    ("TORNTPHARM", "Torrent Pharmaceuticals Ltd."),
    ("SBILIFE", "SBI Life Insurance Company Ltd."),
    ("SOLARINDS", "Solar Industries India Ltd."),
    ("TRENT", "Trent Ltd."),
    ("MOTHERSON", "Samvardhana Motherson International Ltd."),
    ("PNB", "Punjab National Bank"),
    ("BSE", "BSE Ltd."),
    ("ADANIENSOL", "Adani Energy Solutions Ltd."),
    ("TECHM", "Tech Mahindra Ltd."),
    ("TATAMOTORS", "Tata Motors Ltd."),
    ("HDFCLIFE", "HDFC Life Insurance Company Ltd."),
    ("VEDL", "Vedanta Ltd."),
    ("PIDILITIND", "Pidilite Industries Ltd."),
    ("BANKBARODA", "Bank of Baroda"),
    ("SIEMENS", "Siemens Ltd."),
    ("GAIL", "GAIL (India) Ltd."),
    ("AMBUJACEM", "Ambuja Cements Ltd."),
    ("INDHOTEL", "Indian Hotels Company Ltd."),
    ("CIPLA", "Cipla Ltd."),
    ("CHOLAFIN", "Cholamandalam Investment & Finance Co. Ltd."),
    ("GODREJCP", "Godrej Consumer Products Ltd."),
    ("BRITANNIA", "Britannia Industries Ltd."),
    ("ABB", "ABB India Ltd."),
    ("HAVELLS", "Havells India Ltd."),
    ("TATAPOWER", "Tata Power Company Ltd."),
    ("CANBK", "Canara Bank"),
    ("DABUR", "Dabur India Ltd."),
    ("SHREECEM", "Shree Cement Ltd."),
    ("DRREDDY", "Dr. Reddy's Laboratories Ltd."),
    ("APOLLOHOSP", "Apollo Hospitals Enterprise Ltd."),
    ("UNITDSPR", "United Spirits Ltd."),
    ("BAJAJHLDNG", "Bajaj Holdings & Investment Ltd."),
    ("JINDALSTEL", "Jindal Steel & Power Ltd."),
    ("BOSCHLTD", "Bosch Ltd."),
    ("TVSMOTOR", "TVS Motor Company Ltd."),
    ("ZYDUSLIFE", "Zydus Lifesciences Ltd."),
    ("ICICIPRULI", "ICICI Prudential Life Insurance Co. Ltd."),
    ("UNIONBANK", "Union Bank of India"),
    ("NAUKRI", "Info Edge (India) Ltd."),
    ("ICICIGI", "ICICI Lombard General Insurance Co. Ltd."),
    ("LTIM", "LTIMindtree Ltd."),
    ("CGPOWER", "CG Power and Industrial Solutions Ltd."),
    ("MAXHEALTH", "Max Healthcare Institute Ltd."),
    ("HEROMOTOCO", "Hero MotoCorp Ltd."),
    ("MANKIND", "Mankind Pharma Ltd."),
    ("POLYCAB", "Polycab India Ltd."),
    ("TORNTPHARM", "Torrent Pharmaceuticals Ltd."),
    ("MARICO", "Marico Ltd."),
    ("IRCTC", "Indian Railway Catering & Tourism Corp. Ltd."),
    ("PERSISTENT", "Persistent Systems Ltd."),
    ("SUZLON", "Suzlon Energy Ltd.")
]