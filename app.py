from flask import Flask, render_template, request, redirect, url_for, session
import re

app = Flask(__name__)
app.secret_key = "replace-with-a-random-secret-before-deployment"

# Demonstration data only. These prices are illustrative, not live retailer prices.
PRODUCTS = [
    {"id": 1, "name": "iPhone 16", "category": "Mobiles", "description": "128GB Midnight smartphone", "emoji": "📱",
     "stores": {"Amazon": 64999, "Flipkart": 65999, "Croma": 66900}},
    {"id": 2, "name": "Samsung Galaxy S24", "category": "Mobiles", "description": "256GB Onyx Black smartphone", "emoji": "📱",
     "stores": {"Amazon": 57999, "Flipkart": 56999, "Croma": 58999}},
    {"id": 3, "name": "HP Pavilion 15", "category": "Laptops", "description": "Laptop Intel Core 16GB RAM", "emoji": "💻",
     "stores": {"Amazon": 62990, "Flipkart": 64990, "Reliance Digital": 63990}},
    {"id": 4, "name": "MacBook Air M2", "category": "Laptops", "description": "13-inch laptop 8GB RAM", "emoji": "💻",
     "stores": {"Amazon": 74990, "Flipkart": 76990, "Croma": 75990}},
    {"id": 5, "name": "Sony WH-CH720N", "category": "Audio", "description": "Wireless noise cancelling headphones", "emoji": "🎧",
     "stores": {"Amazon": 7990, "Flipkart": 8490, "Croma": 8299}},
    {"id": 6, "name": "JBL Tune 770NC", "category": "Audio", "description": "Wireless over-ear headphones", "emoji": "🎧",
     "stores": {"Amazon": 5999, "Flipkart": 5799, "Croma": 6199}},
    {"id": 7, "name": "Apple Watch SE", "category": "Wearables", "description": "GPS smartwatch 40mm", "emoji": "⌚",
     "stores": {"Amazon": 22900, "Flipkart": 23900, "Croma": 23490}},
    {"id": 8, "name": "Samsung Galaxy Watch 6", "category": "Wearables", "description": "Bluetooth smartwatch 44mm", "emoji": "⌚",
     "stores": {"Amazon": 16999, "Flipkart": 17499, "Reliance Digital": 17200}},
]

SEARCH_ALIASES = {
    "phone": "mobiles", "phones": "mobiles", "mobile": "mobiles",
    "laptop": "laptops", "notebook": "laptops",
    "headphone": "audio", "headphones": "audio", "earphone": "audio",
    "watch": "wearables", "smartwatch": "wearables",
}

def lowest_price(product):
    return min(product["stores"].values())

def money(amount):
    return "₹" + format(amount, ",")

@app.template_filter("inr")
def inr_filter(amount):
    return money(amount)

def product_matches_query(product, query):
    if not query:
        return True
    searchable = " ".join([
        product["name"], product["category"], product["description"],
        " ".join(product["stores"].keys())
    ]).lower()
    terms = re.findall(r"[a-z0-9]+", query.lower())
    # Every search term must match the product information or a known category alias.
    for term in terms:
        expanded = SEARCH_ALIASES.get(term, term)
        if term not in searchable and expanded not in searchable:
            return False
    return True

@app.route("/", methods=["GET", "POST"])
def home():
    query = request.values.get("q", "").strip()
    category = request.values.get("category", "All")
    store = request.values.get("store", "All")
    min_price = request.values.get("min_price", "").strip()
    max_price = request.values.get("max_price", "").strip()
    sort = request.values.get("sort", "recommended")

    products = []
    for product in PRODUCTS:
        if not product_matches_query(product, query):
            continue
        if category != "All" and product["category"] != category:
            continue
        if store != "All" and store not in product["stores"]:
            continue

        # When a store is selected, apply the price filter to that store's price.
        price_for_filter = product["stores"].get(store) if store != "All" else lowest_price(product)
        try:
            if min_price and price_for_filter < float(min_price):
                continue
            if max_price and price_for_filter > float(max_price):
                continue
        except ValueError:
            pass
        products.append(product)

    if sort == "low":
        products.sort(key=lambda p: p["stores"].get(store, lowest_price(p)) if store != "All" else lowest_price(p))
    elif sort == "high":
        products.sort(key=lambda p: p["stores"].get(store, lowest_price(p)) if store != "All" else lowest_price(p), reverse=True)
    elif sort == "name":
        products.sort(key=lambda p: p["name"].lower())

    wishlist = session.get("wishlist", [])
    return render_template(
        "index.html", products=products, query=query, category=category,
        store=store, min_price=min_price, max_price=max_price, sort=sort,
        wishlist=wishlist,
        categories=["Mobiles", "Laptops", "Audio", "Wearables"],
        stores=["Amazon", "Flipkart", "Croma", "Reliance Digital"],
        total=len(products)
    )

@app.post("/wishlist/<int:product_id>")
def toggle_wishlist(product_id):
    wishlist = session.get("wishlist", [])
    if product_id in wishlist:
        wishlist.remove(product_id)
    else:
        wishlist.append(product_id)
    session["wishlist"] = wishlist
    return redirect(request.referrer or url_for("home"))

@app.route("/assistant", methods=["GET", "POST"])
def assistant():
    answer = None
    question = ""
    if request.method == "POST":
        question = request.form.get("question", "").strip()
        answer = chatbot_reply(question)
    return render_template("assistant.html", question=question, answer=answer)

def chatbot_reply(question):
    q = question.lower()
    if not q:
        return "Please type a question about a product or your budget."
    if "cheapest" in q or "lowest" in q:
        product = min(PRODUCTS, key=lowest_price)
        return f"The lowest-priced product in this demo catalogue is {product['name']} at {money(lowest_price(product))}. Prices are illustrative."
    match = re.search(r"(?:under|below|less than|within)\s*₹?\s*([\d,]+)", q)
    if match:
        budget = int(match.group(1).replace(",", ""))
        matches = [p for p in PRODUCTS if lowest_price(p) <= budget]
        if not matches:
            return "No product in this demo catalogue is within that budget."
        names = ", ".join(f"{p['name']} ({money(lowest_price(p))})" for p in sorted(matches, key=lowest_price))
        return f"Products within {money(budget)}: {names}. Prices are illustrative."
    if any(word in q for word in ["phone", "mobile"]):
        return "Try iPhone 16 and Samsung Galaxy S24. Search for 'phone' or select Mobiles."
    if "laptop" in q:
        return "This catalogue includes HP Pavilion 15 and MacBook Air M2. Search for 'laptop'."
    if any(word in q for word in ["headphone", "audio"]):
        return "This catalogue includes Sony WH-CH720N and JBL Tune 770NC. Search for 'headphones'."
    if "hello" in q or q == "hi":
        return "Hello! Ask me about products, categories or a budget."
    return "Try asking 'cheapest product', 'phone under 30000', 'suggest a laptop' or 'headphones'."

if __name__ == "__main__":
    app.run(debug=True)
