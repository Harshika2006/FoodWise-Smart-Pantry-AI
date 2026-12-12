
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from pathlib import Path
from datetime import date
import os
import sqlite3
import pandas as pd
import re
import cv2
import pytesseract
import numpy as np
from PIL import Image

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "foodwise.db"
DATASET_PATH = BASE_DIR / "IndianFoodDatasetCSV.csv"

# Tesseract OCR executable (Windows). Update this path if installed elsewhere.
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

# OCR dependencies are imported above; the scanner route is defined after login_required.

# ---------------- DATABASE ----------------

def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL COLLATE NOCASE,
                password_hash TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS pantry_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                quantity TEXT NOT NULL,
                expiry_date TEXT DEFAULT NULL,
                FOREIGN KEY(user_id)
                    REFERENCES users(id) ON DELETE CASCADE
            )
        """)


# ---------------- LOGIN PROTECTION ----------------

def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


# ---------------- OCR RECEIPT SCANNER ----------------

KNOWN_FOODS = [
    "wheat flour", "cooking oil", "tomatoes", "potatoes",
    "carrots", "spinach", "onions", "eggs", "rice",
    "milk", "sugar", "salt", "bread", "butter",
    "cheese", "apples", "bananas", "dal", "pasta"
]


def extract_food_items(text):
    """Find known food names and likely quantities in OCR text."""
    found_items = []
    seen = set()

    for line in text.splitlines():
        cleaned = re.sub(r"\s+", " ", line.lower()).strip()

        for food in sorted(KNOWN_FOODS, key=len, reverse=True):
            food_match = re.search(r"\b" + re.escape(food) + r"\b", cleaned)
            if not food_match or food in seen:
                continue

            quantity = ""
            package = re.search(
                r"\(\s*(\d+(?:\.\d+)?)\s*(kg|g|l|ml|pcs?)\s*\)",
                cleaned
            )

            if package:
                size = float(package.group(1))
                unit = package.group(2)
                remainder = cleaned[package.end():]
                count_match = re.match(r"\s*(\d+(?:\.\d+)?)\b", remainder)
                count = float(count_match.group(1)) if count_match else 1
                total = size * count
                total_text = str(int(total)) if total.is_integer() else str(total)
                unit = {"l": "L", "pc": "pcs"}.get(unit, unit)
                quantity = f"{total_text} {unit}"
            else:
                remainder = cleaned[food_match.end():]
                qty_match = re.match(
                    r"\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(kg|g|l|ml|pcs?|dozen)?\b",
                    remainder
                )
                if qty_match:
                    unit = qty_match.group(2) or "pcs"
                    unit = {"l": "L", "pc": "pcs"}.get(unit, unit)
                    quantity = f"{qty_match.group(1)} {unit}"

            found_items.append({"name": food.title(), "quantity": quantity})
            seen.add(food)
            break

    return found_items


@app.route("/scan", methods=["GET", "POST"])
@login_required
def scan_receipt():
    items = []
    error = ""
    extracted_text = ""

    if request.method == "POST":
        action = request.form.get("action", "")

        if action == "save":
            names = request.form.getlist("item_name")
            quantities = request.form.getlist("item_quantity")
            selected = set(request.form.getlist("selected"))
            saved = 0

            with get_db() as db:
                for index, (name, quantity) in enumerate(zip(names, quantities)):
                    name = name.strip()
                    quantity = quantity.strip()
                    if str(index) not in selected or not name or not quantity:
                        continue

                    db.execute("""
                        INSERT INTO pantry_items
                        (user_id, name, quantity, expiry_date)
                        VALUES (?, ?, ?, NULL)
                    """, (session["user_id"], name, quantity))
                    saved += 1

            if saved:
                flash(f"{saved} item(s) added to your pantry.", "success")
                return redirect(url_for("pantry"))

            error = "Select at least one item and provide its name and quantity."

        else:
            uploaded = request.files.get("image")
            if not uploaded or not uploaded.filename:
                error = "Please choose a receipt image."
            else:
                try:
                    image = Image.open(uploaded.stream).convert("RGB")
                    image.thumbnail((1600, 1600))
                    img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
                    img = cv2.threshold(
                        img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
                    )[1]

                    extracted_text = pytesseract.image_to_string(
                        img, config="--oem 3 --psm 6", timeout=10
                    )
                    items = extract_food_items(extracted_text)

                    if not extracted_text.strip():
                        error = "No text found. Try a clearer receipt image."
                    elif not items:
                        error = (
                            "Text was read, but no supported food names were "
                            "recognized. Try a clearer receipt."
                        )
                except Exception as exc:
                    app.logger.warning("Receipt OCR failed: %s", exc)
                    error = "Could not read this image. Please use a clear JPG or PNG."

    return render_template(
        "scan.html", items=items, error=error, extracted_text=extracted_text
    )


# ---------------- PANTRY HELPERS ----------------

def get_pantry(user_id):
    with get_db() as db:
        rows = db.execute("""
            SELECT id, user_id, name, quantity, expiry_date
            FROM pantry_items
            WHERE user_id = ?
            ORDER BY
                CASE WHEN expiry_date IS NULL THEN 1 ELSE 0 END,
                expiry_date ASC, name ASC
        """, (user_id,)).fetchall()

    return [dict(row) for row in rows]


def days_left(item):
    expiry = item.get("expiry_date")

    if not expiry:
        return None

    try:
        return (date.fromisoformat(expiry) - date.today()).days
    except (ValueError, TypeError):
        return None


def expiry_status(item):
    days = days_left(item)

    if days is None:
        return "No expiry date"
    if days < 0:
        return f"Expired {abs(days)} day(s) ago"
    if days == 0:
        return "Expires today"
    if days == 1:
        return "Expires tomorrow"
    return f"{days} days left"


def add_status(items):
    for item in items:
        item["status"] = expiry_status(item)
    return items


# ---------------- RECIPE DATASET ----------------


def load_recipes():
    if not DATASET_PATH.exists():
        print("DATASET ERROR: File not found:", DATASET_PATH)
        return []

    try:
        df = pd.read_csv(DATASET_PATH, encoding="utf-8-sig")

        # Clean column names and make them lowercase.
        df.columns = [
            str(col).strip().lower()
            for col in df.columns
        ]

        print("CSV columns:", df.columns.tolist())

        # Use the column names in YOUR dataset.
        name_col = next(
            (col for col in ["recipe_name", "translatedrecipename",
                             "recipename", "name"]
             if col in df.columns),
            None
        )

        ingredients_col = next(
            (col for col in ["ingredients_normalized",
                             "ingredients", "translatedingredients"]
             if col in df.columns),
            None
        )

        if not name_col or not ingredients_col:
            print("DATASET ERROR: Recipe name or ingredients column missing.")
            return []

        recipes = []

        for _, row in df.iterrows():
            name = str(row.get(name_col, "")).strip()
            ingredients = str(row.get(ingredients_col, "")).strip()

            if name.lower() in ("", "nan", "none"):
                continue

            if ingredients.lower() in ("", "nan", "none"):
                continue

            recipes.append({
                "name": name,
                "ingredients": ingredients,
                "prep": row.get("prep_time", ""),
                "cook": row.get("cook_time", ""),
                "cuisine": row.get("cuisine", ""),
                "course": row.get("course", ""),
                "diet": row.get("diet", "")
            })

        print(f"Loaded {len(recipes)} recipes.")
        return recipes

    except Exception as error:
        print("DATASET LOADING ERROR:", repr(error))
        return []




def recommend_meals(items, limit=40):
    recipes = load_recipes()

    if not recipes:
        print("MEALS DEBUG: No recipes loaded.")
        return []

    if not items:
        print("MEALS DEBUG: Pantry is empty.")
        return []

    aliases = {
        "tomatoes": "tomato",
        "potatoes": "potato",
        "onions": "onion",
        "chillies": "chilli",
        "chilies": "chilli",
        "green chillies": "green chilli",
        "capsicums": "capsicum",
        "eggs": "egg",
        "carrots": "carrot",
        "peas": "pea",
        "beans": "bean",
        "apples": "apple",
        "bananas": "banana",
        "wheat flour": "flour",
        "atta": "flour",
        "maida": "flour",
        "maida": "all purpose flour",
        "gudh":"jaggery",
        "curd": "yogurt",
        "dahi": "yogurt",
        "ghee":"clarified butter"

    }

    # Prevent generic ingredients matching compound ingredients.
    compound_ingredients = {
        "milk": [
            "coconut milk", "almond milk", "soy milk",
            "oat milk", "evaporated milk", "condensed milk"
        ],
        "butter": [
            "peanut butter", "almond butter",
            "clarified butter", "cocoa butter"
        ],
        "cream": ["coconut cream", "sour cream"],
        "flour": [
            "chickpea flour", "rice flour",
            "almond flour", "corn flour"
        ]
    }

    def normalize(text):
        text = str(text).lower()
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        return re.sub(r"\s+", " ", text).strip()

    def ingredient_matches(pantry_name, ingredient_text):
        name = normalize(pantry_name)
        text = normalize(ingredient_text)

        if not name:
            return False

        # Expand common aliases.
        search_names = [name]
        if name in aliases:
            search_names.append(aliases[name])

        # Handle simple plurals.
        if name.endswith("ies") and len(name) > 4:
            search_names.append(name[:-3] + "y")
        elif name.endswith("s") and len(name) > 3:
            search_names.append(name[:-1])

        for candidate in search_names:
            pattern = r"\b" + re.escape(candidate) + r"\b"

            if not re.search(pattern, text):
                continue

            # If the ingredient is generic, remove compound terms
            # before deciding whether the generic ingredient exists.
            compounds = compound_ingredients.get(candidate, [])

            remaining_text = text
            for compound in compounds:
                remaining_text = re.sub(
                    r"\b" + re.escape(compound) + r"\b",
                    " ",
                    remaining_text
                )

            if re.search(pattern, remaining_text):
                return True

        return False

    pantry_items = [
        item for item in items
        if item.get("name", "").strip()
    ]

    pantry_names = [
        item["name"].strip()
        for item in pantry_items
    ]

    expiring_names = [
        item["name"].strip()
        for item in pantry_items
        if days_left(item) is not None
        and 0 <= days_left(item) <= 5
    ]

    results = []

    for recipe in recipes:
        ingredient_text = recipe.get("ingredients", "")

        matched = [
            name for name in pantry_names
            if ingredient_matches(name, ingredient_text)
        ]

        if not matched:
            continue

        soon_matches = [
            name for name in expiring_names
            if name in matched
        ]

        # Estimate how many listed recipe ingredients are available.
        # Works best when the dataset separates ingredients with commas.
        
        # Your dataset separates ingredients with "|".
        recipe_ingredients = [
            normalize(part)
            for part in str(ingredient_text).split("|")
            if normalize(part)
        ]

        # Count distinct recipe ingredients available in the pantry.
        available_ingredients = [
            ingredient for ingredient in recipe_ingredients
            if any(
                ingredient_matches(pantry_name, ingredient)
                for pantry_name in pantry_names
            )
        ]

        total_ingredients = len(recipe_ingredients)
        available_count = len(available_ingredients)

        if total_ingredients == 0 or available_count == 0:
            continue

        coverage = available_count / total_ingredients

        score = (
            coverage * 100
            + available_count * 2
            + len(soon_matches) * 10
        )

        recipe_copy = dict(recipe)
        recipe_copy["matched"] = matched
        recipe_copy["soon_matches"] = soon_matches
        recipe_copy["match_count"] = available_count
        recipe_copy["total_ingredients"] = total_ingredients
        recipe_copy["match_percent"] = round(coverage * 100)

        results.append((score, recipe_copy))


        # Rank by coverage first, then available ingredients and expiry.
        score = (
            coverage * 100
            + len(matched) * 2
            + len(soon_matches) * 10
        )

        recipe_copy = dict(recipe)
        recipe_copy["matched"] = matched
        recipe_copy["soon_matches"] = soon_matches
        recipe_copy["match_count"] = len(matched)
        recipe_copy["total_ingredients"] = total_ingredients
        recipe_copy["match_percent"] = round(coverage * 100)

        results.append((score, recipe_copy))

    
    # Sort highest-scoring recipes first.
    results.sort(key=lambda result: result[0], reverse=True)

    # Remove duplicate recipe names and identical ingredient lists.
    unique_results = []
    seen_recipes = set()

    for score, recipe in results:
        recipe_name = normalize(recipe.get("name", ""))
        recipe_ingredients = normalize(recipe.get("ingredients", ""))

        recipe_key = (recipe_name, recipe_ingredients)

        if recipe_key in seen_recipes:
            continue

        seen_recipes.add(recipe_key)
        unique_results.append(recipe)

    # Mark only the highest-ranked recipe as the best match.
    recommendations = unique_results[:limit]

    for index, recipe in enumerate(recommendations):
        recipe["best_match"] = index == 0

    print(
        f"MEALS DEBUG: {len(recipes)} recipes loaded, "
        f"{len(results)} matches, "
        f"{len(unique_results)} unique recipes."
    )

    return recommendations


    recommendations = [
        recipe for score, recipe in results[:limit]
    ]

    # The first recipe is the highest-ranked match.
    if recommendations:
        recommendations[0]["best_match"] = True

    print(
        f"MEALS DEBUG: {len(recipes)} recipes loaded, "
        f"{len(results)} matching recipes found."
    )

    return recommendations



# ---------------- SHARED TEMPLATE DATA ----------------

@app.context_processor
def inject_globals():
    return {
        "current_year": date.today().year,
        "today": date.today()
    }


# ---------------- WELCOME PAGE ----------------

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("home"))

    return render_template("index.html")


# ---------------- SIGN UP ----------------

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not all([first_name, last_name, email, password]):
            flash("Please fill in all fields.", "error")

        elif not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            flash("Please enter a valid email address.", "error")

        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")

        else:
            try:
                with get_db() as db:
                    db.execute("""
                        INSERT INTO users
                        (first_name, last_name, email, password_hash)
                        VALUES (?, ?, ?, ?)
                    """, (
                        first_name,
                        last_name,
                        email,
                        generate_password_hash(password)
                    ))

                flash("Account created! Please log in.", "success")
                return redirect(url_for("login"))

            except sqlite3.IntegrityError:
                flash("This email is already registered.", "error")

    return render_template("signup.html")


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        with get_db() as db:
            user = db.execute("""
                SELECT * FROM users WHERE email = ?
            """, (email,)).fetchone()

        if user and check_password_hash(
            user["password_hash"], password
        ):
            session.clear()
            session["user_id"] = user["id"]
            session["first_name"] = user["first_name"]

            return redirect(url_for("home"))

        flash("Incorrect email or password.", "error")

    return render_template("login.html")


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("index"))


# ---------------- HOME DASHBOARD ----------------

@app.route("/home")
@login_required
def home():
    items = add_status(get_pantry(session["user_id"]))

    expiring = [
        item for item in items
        if days_left(item) is not None
        and 0 <= days_left(item) <= 5
    ]

    expired = [
        item for item in items
        if days_left(item) is not None
        and days_left(item) < 0
    ]

    meals = recommend_meals(items, limit=3)

    return render_template(
        "home.html",
        items=items,
        expiring=expiring,
        expired=expired,
        meals=meals,
        today=date.today()
    )


# ---------------- MY PANTRY ----------------

@app.route("/pantry", methods=["GET", "POST"])
@login_required
def pantry():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        quantity = request.form.get("quantity", "").strip()
        expiry = request.form.get("expiry_date", "").strip() or None

        if not name or not quantity:
            flash("Product name and quantity are required.", "error")

        else:
            try:
                if expiry:
                    date.fromisoformat(expiry)

                with get_db() as db:
                    db.execute("""
                        INSERT INTO pantry_items
                        (user_id, name, quantity, expiry_date)
                        VALUES (?, ?, ?, ?)
                    """, (
                        session["user_id"],
                        name,
                        quantity,
                        expiry
                    ))

                flash(f"{name} added to your pantry.", "success")
                return redirect(url_for("pantry"))

            except ValueError:
                flash("Please enter a valid expiry date.", "error")

    items = add_status(get_pantry(session["user_id"]))

    return render_template("pantry.html", items=items)


# ---------------- EDIT PANTRY ITEM ----------------

@app.route("/pantry/<int:item_id>/edit", methods=["POST"])
@login_required
def edit_item(item_id):
    name = request.form.get("name", "").strip()
    quantity = request.form.get("quantity", "").strip()
    expiry = request.form.get("expiry_date", "").strip() or None

    if not name or not quantity:
        flash("Product name and quantity are required.", "error")
        return redirect(url_for("pantry"))

    try:
        if expiry:
            date.fromisoformat(expiry)

        with get_db() as db:
            result = db.execute("""
                UPDATE pantry_items
                SET name = ?, quantity = ?, expiry_date = ?
                WHERE id = ? AND user_id = ?
            """, (
                name,
                quantity,
                expiry,
                item_id,
                session["user_id"]
            ))

        if result.rowcount:
            flash("Pantry item updated.", "success")
        else:
            flash("Item not found.", "error")

    except ValueError:
        flash("Please enter a valid expiry date.", "error")

    return redirect(url_for("pantry"))


# ---------------- DELETE PANTRY ITEM ----------------

@app.route("/pantry/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_item(item_id):
    with get_db() as db:
        result = db.execute("""
            DELETE FROM pantry_items
            WHERE id = ? AND user_id = ?
        """, (item_id, session["user_id"]))

    if result.rowcount:
        flash("Item removed from your pantry.", "success")
    else:
        flash("Item not found.", "error")

    return redirect(url_for("pantry"))


# ---------------- MEAL RECOMMENDATIONS ----------------

@app.route("/meals")
@login_required
def meals():
    items = get_pantry(session["user_id"])
    recommendations = recommend_meals(items, limit=40)

    return render_template(
        "meals.html",
        items=items,
        recommendations=recommendations
    )


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":
    init_db()
    app.run(debug=False)
