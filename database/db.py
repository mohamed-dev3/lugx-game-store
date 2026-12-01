import sqlite3

DB_PATH = "database/lugx.db"


def get_connection():
    """Open a connection to the SQLite database and return rows as dictionaries."""
    conn = sqlite3.connect(DB_PATH)
    # This makes each row behave like a Python dict (e.g., row["title"] instead of row[1])
    conn.row_factory = sqlite3.Row
    return conn


def get_all_games():
    """Fetch all games from the database."""
    conn = get_connection()
    games = conn.execute("SELECT * FROM games ORDER BY id DESC").fetchall()
    conn.close()
    return games


def add_game(title, category, image_url, standard_price, ultimate_price, description):
    """Insert a new game into the database."""
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO games (title, category, image_url, standard_price, ultimate_price, description)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (title, category, image_url, standard_price, ultimate_price, description),
    )
    conn.commit()  # Save changes to lugx.db
    conn.close()

# get game id from lugx.db use connection with get_connection()
def get_game_by_id(game_id):
    """Fetch a single game by its ID."""
    conn = get_connection()
    game = conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
    conn.close()
    return game

#   
def delete_game(game_id):
    """Delete a game by its ID."""
    conn = get_connection()
    conn.execute("DELETE FROM games WHERE id = ?", (game_id,))
    conn.commit()
    conn.close()


def create_user(username, email, password_hash, role="customer"):
    """Register a new user in the database."""
    conn = get_connection()
    conn.execute(
        "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (username, email, password_hash, role),
    )
    conn.commit()
    conn.close()


def get_user_by_email(email):
    """Find a user by email address."""
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return user


def get_dashboard_stats():
    """Calculate summary statistics for the admin dashboard."""
    conn = get_connection()
    # Count unique customers who placed at least one order
    customers_count = conn.execute("SELECT COUNT(DISTINCT user_id) FROM orders").fetchone()[0]
    orders_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    games_count = conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]
    conn.close()
    return {
        "customers_count": customers_count,
        "orders_count": orders_count,
        "games_count": games_count,
    }
