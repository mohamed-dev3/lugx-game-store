"""Flask application entry point for the LUGX game store."""

from functools import wraps
import os
import random
import string
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from openai import OpenAI
from werkzeug.security import check_password_hash, generate_password_hash
from database.mongo_db import save_chat_log, save_contact_message #mongo_db.py is used to save chat logs and contact messages to MongoDB for logging and analysis.


from database.db import (
    add_game,
    add_to_cart,
    create_order_and_clear_cart,
    create_user,
    delete_game,
    get_all_games,
    get_dashboard_stats,
    get_game_by_id,
    get_user_by_email,
    get_user_by_id,
    get_user_cart,
    get_user_orders,
    remove_from_cart,
    update_user_balance,
    update_user_info,
    update_user_payment,
)

# Load environment variables from .env file
load_dotenv()

llm_client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL", "http://localhost:31416/v1"),
    api_key=os.getenv("FREELLM_API_KEY")
)


def admin_required(f):
    """Protect admin routes so only logged-in admins can access them."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("role") != "admin":
            return redirect(url_for("signin"))
        return f(*args, **kwargs)
    return decorated_function


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "dev-fallback-secret-key")

    @app.get("/")
    def home():
        games = get_all_games()
        return render_template("index.html", games=games)

    @app.get("/shop")
    def shop():
        games = get_all_games()
        return render_template("our-shop.html", games=games)

    @app.get("/product")
    @app.get("/product/<int:game_id>")
    def product(game_id=None):
        game = get_game_by_id(game_id) if game_id else None
        return render_template("product-details.html", game=game)

    @app.get("/cart")
    def cart():
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("signin"))
        user = get_user_by_id(user_id)
        cart_items = get_user_cart(user_id)
        total = sum(item["unit_price"] * item["quantity"] for item in cart_items)
        return render_template("cart.html", cart_items=cart_items, total=total, user_balance=user["balance"])

    @app.post("/cart/add/<int:game_id>")
    def cart_add(game_id):
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("signin"))
        edition = request.form.get("edition", "standard").strip().lower()
        quantity = max(1, int(request.form.get("quantity", 1)))
        add_to_cart(user_id, game_id, edition, quantity)
        return redirect(url_for("cart"))

    @app.post("/cart/remove/<int:item_id>")
    def cart_remove(item_id):
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("signin"))
        remove_from_cart(item_id, user_id)
        return redirect(url_for("cart"))

    @app.route("/checkout", methods=["GET", "POST"])
    def checkout():
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("signin"))
        user = get_user_by_id(user_id)
        cart_items = get_user_cart(user_id)
        if not cart_items:
            return redirect(url_for("shop"))

        total = round(sum(item["unit_price"] * item["quantity"] for item in cart_items), 2)
        payment_method = request.values.get("payment_method", user["payment_method"] or "LUGX Credit")
        return render_template(
            "checkout.html",
            total=total,
            payment_method=payment_method,
            user_balance=user["balance"],
        )

    @app.post("/checkout/confirm")
    def checkout_confirm():
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("signin"))
        user = get_user_by_id(user_id)
        cart_items = get_user_cart(user_id)
        if not cart_items:
            return redirect(url_for("shop"))

        total = round(sum(item["unit_price"] * item["quantity"] for item in cart_items), 2)
        payment_method = request.form.get("payment_method", "LUGX Credit")

        # Verify balance if paying with LUGX Credit Wallet
        if payment_method == "LUGX Credit":
            if user["balance"] < total:
                return render_template(
                    "checkout.html",
                    total=total,
                    payment_method=payment_method,
                    user_balance=user["balance"],
                    error="Insufficient LUGX Credit balance! Please choose another method.",
                )
            update_user_balance(user_id, round(user["balance"] - total, 2))

        # Generate unique Transaction ID and activation keys for each purchased game
        transaction_id = "TXN-" + "".join(random.choices(string.digits, k=6))
        purchased_items = []
        for item in cart_items:
            key = "-".join("".join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(3))
            purchased_items.append({
                "title": item["title"],
                "edition": item["edition"],
                "quantity": item["quantity"],
                "game_key": key,
            })

        create_order_and_clear_cart(user_id, cart_items)

        return render_template(
            "receipt.html",
            transaction_id=transaction_id,
            payment_method=payment_method,
            total=total,
            purchased_items=purchased_items,
        )

    @app.route("/contact", methods=["GET", "POST"])
    def contact():
        if request.method == "POST":
            name = request.form.get("name", "").strip() #name, email, subject, and message are extracted from the contact form submission and saved to MongoDB using the save_contact_message function.
            email = request.form.get("email", "").strip() #request.form.get retrieves the form data, and .strip() removes any leading or trailing whitespace.
            subject = request.form.get("subject", "").strip() #subject = request.form.get("subject", "").strip() #subject is the subject of the contact message.
            message = request.form.get("message", "").strip() #message is the actual content of the contact message.
            save_contact_message(name, email, subject, message) # Save the contact message to MongoDB

            return render_template(
                "contact-us.html",
                success_message=f"Thank you, {name or 'Gamer'}! Your message has been received by the LUGX Support Team.",
            )
        return render_template("contact-us.html")


    @app.route("/signin", methods=["GET", "POST"])
    def signin():
        if request.method == "POST":
            email = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = get_user_by_email(email)

            if user and check_password_hash(user["password_hash"], password):
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]

                if user["role"] == "admin":
                    return redirect(url_for("admin"))
                return redirect(url_for("home"))

            return render_template("sign-in.html", error="Invalid email or password.")

        return render_template("sign-in.html")

    @app.route("/signup", methods=["GET", "POST"])
    def signup():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip()
            password = request.form.get("password", "")

            if get_user_by_email(email):
                return render_template("sign-up.html", error="Email is already registered.")

            hashed_pw = generate_password_hash(password)
            create_user(username, email, hashed_pw, role="customer")

            user = get_user_by_email(email)
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("home"))

        return render_template("sign-up.html")

    @app.get("/logout")
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.get("/profile")
    def profile():
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("signin"))
        user = get_user_by_id(user_id)
        orders = get_user_orders(user_id)
        return render_template("profile.html", user=user, orders=orders)

    @app.post("/profile/update")
    def profile_update():
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("signin"))
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        new_password = request.form.get("new_password", "").strip()

        new_hash = generate_password_hash(new_password) if new_password else None
        update_user_info(user_id, username, email, new_hash)
        session["username"] = username
        return redirect(url_for("profile"))

    @app.post("/profile/payment")
    def profile_payment():
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("signin"))
        payment_method = request.form.get("payment_method", "").strip()
        if payment_method:
            update_user_payment(user_id, payment_method)
        return redirect(url_for("profile"))

    @app.get("/admin")
    @admin_required
    def admin():
        games = get_all_games()
        stats = get_dashboard_stats()
        return render_template("admin.html", games=games, stats=stats)

    @app.post("/admin/add-game")
    @admin_required
    def admin_add_game():
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        image_url = request.form.get("image_url", "").strip() or "/static/images/banner-image.jpg"
        standard_price = float(request.form.get("standard_price", 0))
        ultimate_price = float(request.form.get("ultimate_price", 0))
        description = request.form.get("description", "").strip()

        if title and category and description:
            add_game(title, category, image_url, standard_price, ultimate_price, description)

        return redirect(url_for("admin"))

    @app.post("/admin/delete-game/<int:game_id>")
    @admin_required
    def admin_delete_game(game_id):
        delete_game(game_id)
        return redirect(url_for("admin"))

    @app.post("/api/chat")
    def chat_api():
        """Generate a real AI response using the local FreeLLMAPI router."""
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Send a JSON object containing a message."}), 400

        message = payload.get("message", "").strip()
        if not message:
            return jsonify({"error": "Message cannot be empty."}), 400

        try:
            completion = llm_client.chat.completions.create(
                model="auto",
                messages=[
                    {
                        "role": "system",
                        "content": "You are the friendly gaming assistant for LUGX Store. Help users find video games and answer store questions concisely."
                    },
                    {"role": "user", "content": message}
                ]
            )
            reply = completion.choices[0].message.content
            save_chat_log(message, reply)
            return jsonify({"message": message, "reply": reply})
        except Exception as e:
            print("CHAT ERROR:", e)
            return jsonify({"error": str(e), "reply": "Sorry, make sure FreeLLMAPI app is running."}), 500

    return app


    @app.get("/category/<string:category_name>")
    def category_page(category_name):
        games = get_games_by_category(category_name)
        return render_template("category.html", category_name=category_name, games=games)

    @app.route("/contact", methods=["GET", "POST"])
    def contact():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            return render_template(
                "contact-us.html",
                success_message=f"Thank you, {name or 'Gamer'}! Your message has been received by the LUGX Support Team.",
            )
        return render_template("contact-us.html")


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
