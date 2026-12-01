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


def ensure_payment_column():
    """Safely add payment_method column to users table if it doesn't exist yet."""
    conn = get_connection()
    columns = [row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "payment_method" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN payment_method TEXT DEFAULT 'Not set'")
        conn.commit()
    conn.close()


ensure_payment_column()

def get_user_by_id(user_id):
    """Fetch a user by their ID."""
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return user


def update_user_info(user_id, username, email, new_password_hash=None):
    """Update user profile details and optionally their password."""
    conn = get_connection()
    if new_password_hash:
        conn.execute(
            "UPDATE users SET username = ?, email = ?, password_hash = ? WHERE id = ?",
            (username, email, new_password_hash, user_id),
        )
    else:
        conn.execute(
            "UPDATE users SET username = ?, email = ? WHERE id = ?",
            (username, email, user_id),
        )
    conn.commit()
    conn.close()


def update_user_payment(user_id, payment_method):
    """Save the user's preferred payment method."""
    conn = get_connection()
    conn.execute("UPDATE users SET payment_method = ? WHERE id = ?", (payment_method, user_id))
    conn.commit()
    conn.close()


def get_user_orders(user_id):
    """Fetch all purchased games for a specific user."""
    conn = get_connection()
    orders = conn.execute(
        """
        SELECT
            orders.*,
            games.title AS game_title,
            games.title AS game,
            games.title AS title
        FROM orders
        JOIN games ON orders.game_id = games.id
        WHERE orders.user_id = ?
        ORDER BY orders.purchased_at DESC
        """,
        (user_id,),
    ).fetchall()
    conn.close()
    return orders

def add_to_cart(user_id, game_id, edition="standard", quantity=1): #add_to_cart function is used to add a game to the user's cart or increase its quantity if it already exists. It connects to the database, checks if the item is already in the cart, and either updates the quantity or inserts a new item.
    """Add a game to the user's cart or increase quantity if it already exists."""
    conn = get_connection()
    existing = conn.execute(
        "SELECT id, quantity FROM cart_items WHERE user_id = ? AND game_id = ? AND edition = ?",
        (user_id, game_id, edition),
    ).fetchone()

    if existing:
        conn.execute(
            "UPDATE cart_items SET quantity = ? WHERE id = ?",
            (existing["quantity"] + quantity, existing["id"]),
        )
    else:
        conn.execute(
            "INSERT INTO cart_items (user_id, game_id, edition, quantity) VALUES (?, ?, ?, ?)",
            (user_id, game_id, edition, quantity),
        )
    conn.commit()
    conn.close()


def get_user_cart(user_id): #get_user_cart function is used to retrieve all items in a user's shopping cart, along with the corresponding game details. It connects to the database, executes a SQL query that joins the cart_items and games tables, and returns the results as a list of rows.
    """Fetch all items in the user's cart joined with game details."""
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT
            cart_items.id,
            cart_items.game_id,
            cart_items.edition,
            cart_items.quantity,
            games.title,
            games.image_url,
            CASE
                WHEN cart_items.edition = 'ultimate' THEN games.ultimate_price
                ELSE games.standard_price
            END AS unit_price
        FROM cart_items
        JOIN games ON cart_items.game_id = games.id
        WHERE cart_items.user_id = ?
        """,
        (user_id,),
    ).fetchall()
    conn.close()
    return rows


def remove_from_cart(cart_item_id, user_id): #remove_from_cart function is used to delete a specific item from the user's cart in the database. It connects to the database, executes an SQL DELETE statement to remove the item based on its ID and the user's ID, commits the changes, and then closes the connection.
    """Remove a specific item from the user's cart."""
    conn = get_connection()
    conn.execute("DELETE FROM cart_items WHERE id = ? AND user_id = ?", (cart_item_id, user_id))
    conn.commit()
    conn.close()


def create_order_and_clear_cart(user_id, cart_items): # create_order_and_clear_cart function is used to move all items from the user's cart to the orders table and then clear the cart. It connects to the database, iterates through each item in the cart, inserts it into the orders table, deletes the items from the cart, commits the changes, and then closes the connection.
    """Move all cart items into the orders table and empty the user's cart."""
    conn = get_connection()
    for item in cart_items:
        conn.execute(
            """
            INSERT INTO orders (user_id, game_id, edition, quantity, price_at_purchase)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, item["game_id"], item["edition"], item["quantity"], item["unit_price"]),
        )
    conn.execute("DELETE FROM cart_items WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def ensure_user_columns(): #ensure_user_columns function checks if the users table has the payment_method and balance columns. If either column is missing, it adds them with default values. This ensures that the database schema is up-to-date without losing existing data.
    """Safely add payment_method and balance columns to users table if missing."""
    conn = get_connection()
    columns = [row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "payment_method" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN payment_method TEXT DEFAULT 'LUGX Credit'")
    if "balance" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN balance REAL DEFAULT 100.0")
    conn.commit()
    conn.close()


def update_user_balance(user_id, new_balance): # update_user_balance function is used to update the user's LUGX Credit wallet balance in the database. It connects to the database, executes an SQL UPDATE statement to set the new balance for the specified user ID, commits the changes, and then closes the connection.
    """Update the user's LUGX Credit wallet balance."""
    conn = get_connection()
    conn.execute("UPDATE users SET balance = ? WHERE id = ?", (new_balance, user_id))
    conn.commit()
    conn.close()


ensure_user_columns()


def get_games_by_category(category_name): #def is used to fetch games based on a specific category name, allowing for case-insensitive partial matches. It connects to the database, executes a SQL query to retrieve matching games, and returns the results.
    """Fetch games matching a specific category name (case-insensitive partial match)."""
    conn = get_connection()
    games = conn.execute(
        "SELECT * FROM games WHERE LOWER(category) LIKE ? ORDER BY id DESC",
        (f"%{category_name.lower()}%",),
    ).fetchall()
    conn.close()
    return games
