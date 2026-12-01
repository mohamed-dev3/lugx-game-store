"""Flask application entry point for the LUGX game store."""

from functools import wraps
import os
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from openai import OpenAI
from werkzeug.security import check_password_hash
from database.db import get_user_by_email

load_dotenv()

llm_client = OpenAI(
    base_url="http://localhost:31416/v1",
    api_key=os.getenv("FREELLM_API_KEY")
)


def admin_required(f):
    """Protect admin routes so only logged-in admins can access them."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check if user is logged in AND has the 'admin' role
        if session.get("role") != "admin":
            return redirect(url_for("signin"))
        return f(*args, **kwargs)
    return decorated_function


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    # Required by Flask to encrypt session cookies securely
    app.secret_key = os.getenv("SECRET_KEY", "dev-fallback-secret-key")

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/shop")
    def shop():
        return render_template("our-shop.html")

    @app.get("/product")
    def product():
        return render_template("product-details.html")

    @app.get("/cart")
    def cart():
        return render_template("cart.html")

    @app.get("/contact")
    def contact():
        return render_template("contact-us.html")

    @app.route("/signin", methods=["GET", "POST"])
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

    @app.get("/signup")
    def signup():
        return render_template("sign-up.html")

    @app.get("/admin")
    @admin_required
    def admin():
        return render_template("admin.html")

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
            return jsonify({"message": message, "reply": reply})
        except Exception as e:
            print("CHAT ERROR:", e)
            return jsonify({"error": str(e), "reply": "Sorry, make sure FreeLLMAPI app is running."}), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
