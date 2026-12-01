"""Flask application entry point for the LUGX game store."""

from functools import wraps
import os
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from openai import OpenAI
from werkzeug.security import check_password_hash


from database.db import ( #import functions from database/db.py
    add_game,
    delete_game,
    get_all_games,
    get_dashboard_stats,
    get_game_by_id,
    get_user_by_email,
)

# Load environment variables from .env file
load_dotenv()

llm_client = OpenAI(
    base_url="http://localhost:31416/v1",
    api_key=os.getenv("FREELLM_API_KEY")
)


def admin_required(f): #admin_required decorator to protect admin routes
    """Protect admin routes so only logged-in admins can access them."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check if user is logged in AND has the 'admin' role
        if session.get("role") != "admin":
            return redirect(url_for("signin"))
        return f(*args, **kwargs)
    return decorated_function


def create_app() -> Flask: #function to create and configure the Flask application
    """Create and configure the Flask application."""
    app = Flask(__name__)
    # Required by Flask to encrypt session cookies securely
    app.secret_key = os.getenv("SECRET_KEY", "dev-fallback-secret-key")

    @app.get("/")
    def home():
        games = get_all_games()  # Fetch all games from the database
        return render_template("index.html", games=games)

    @app.get("/shop")
    def shop():
        games = get_all_games()  # Fetch all games from the database
        return render_template("our-shop.html", games=games)

    @app.get("/product")
    @app.get("/product/<int:game_id>")
    def product(game_id=None):
        game = get_game_by_id(game_id) if game_id else None
        return render_template("product-details.html", game=game)

    @app.get("/cart")
    def cart():
        return render_template("cart.html")

    @app.get("/contact")
    def contact():
        return render_template("contact-us.html")

    @app.route("/signin", methods=["GET", "POST"]) #route for user sign-in
    def signin():
        if request.method == "POST":
            email = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            # Fetch user from database/lugx.db
            user = get_user_by_email(email)

            # Verify password hash and start session
            if user and check_password_hash(user["password_hash"], password):
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]

                if user["role"] == "admin":
                    return redirect(url_for("admin"))
                return redirect(url_for("home"))

            return render_template("sign-in.html", error="Invalid email or password.")

        return render_template("sign-in.html")

    @app.get("/signup") #route for user sign-up
    def signup():
        return render_template("sign-up.html")

    @app.get("/admin") #route for admin dashboard
    @admin_required
    def admin():
        games = get_all_games()
        stats = get_dashboard_stats()
        return render_template("admin.html", games=games, stats=stats)

    @app.post("/admin/add-game") #add game route for admin to add new games to the database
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
        payload = request.get_json(silent=True) #json payload from the request body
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
            return jsonify({"message": message, "reply": reply})
        except Exception as e:
            print("CHAT ERROR:", e)
            return jsonify({"error": str(e), "reply": "Sorry, make sure FreeLLMAPI app is running."}), 500

    return app


app = create_app() #application instance created by calling create_app function


if __name__ == "__main__":
    app.run(debug=True)
