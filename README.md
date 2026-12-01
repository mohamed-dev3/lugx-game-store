# LUGX Game Store — CS50x Final Project

#### Video Demo: https://youtu.be/kHNgmoynQyQ

#### Description:
Hello CS50x! My name is Mohamed Ahmed, and I live in Giza, Egypt. For my final project, I built **LUGX Game Store**, a full-stack web application for browsing and buying digital video games.

### My Journey & How I Built It
I got the initial front-end inspiration from an introductory HTML/CSS tutorial by Yehia Tech ([GitHub Reference](https://github.com/yaya1426/html/tree/main)). However, I redesigned the interface to fit my own vision and expanded it into a complete, multi-page store.

At first, I faced a big question: *How do real companies build stores with dozens of games without writing 50 separate HTML files?* That led me to learn **Jinja2 Template Inheritance**. When I converted my static HTML pages into Jinja2 templates, VS Code's Live Server stopped working with them—which pushed me to connect what I learned in CS50x and build a real **Python/Flask** backend to serve dynamic pages from a database.

Once the core architecture was ready, I used AI tools (Codex and Gemini) as coding assistants under my supervision to speed up responsive CSS styling and extra UI templates (such as the Admin Dashboard, User Profile, and Chatbot UI), while I personally designed the database schemas, wrote the Python backend routes, built the security logic, and integrated the databases. I also learned **Git** branching (`main` and `backend-dev`) to manage versions safely while building new features.

---

### Key Features
* **Dynamic Browsing & Instant Search:** Real-time search filtering on the Home and Shop pages, plus a category filter sidebar powered by a single reusable Jinja2 template (`/category/<name>`).
* **User Accounts & Profile (`/profile`):** Secure registration (`Sign Up`) and login (`Sign In`) using password hashing, where customers can update their profile info, choose a payment method, and view their purchased games and activation keys.
* **Shopping Cart & Automated Checkout (`LUGX Pay`):** Supports an internal store wallet (`LUGX Credit`), bank cards, and mobile wallets. Completing a payment deducts from the user's balance, generates a unique `Transaction ID`, and issues game activation keys.
* **Hidden Admin Dashboard (`/admin`):** Protected by a custom `@admin_required` decorator and hidden from public navigation. It displays real-time sales and customer statistics and lets the admin add or delete games dynamically.
* **AI Gaming Assistant (`/api/chat`):** A floating chat widget across the site connected to an LLM API to help visitors discover games and answer store questions.

---

### Tech Stack
* **Front-End:** HTML5, CSS3 (Responsive Design), Vanilla JavaScript, Jinja2
* **Back-End:** Python, Flask, Werkzeug Security
* **Databases:**
  * **SQLite (`database/lugx.db`):** Stores structured relational data (`users`, `games`, `cart_items`, and `orders`).
  * **MongoDB:** Stores chatbot conversation logs and contact form messages.
* **DevOps & Testing:** Docker, Docker Compose, Git, and Postman

---

### Project Structure
* `app.py`: Main Flask application containing all routes, authentication, checkout logic, and API endpoints.
* `database/databass.sql` & `database/db.py`: SQLite schema and Python helper functions for CRUD operations.
* `database/mongo_db.py`: MongoDB helper functions for logging chat and contact messages.
* `templates/`: Jinja2 HTML templates extending `layout.html`.
* `static/`: Custom CSS stylesheets, JavaScript files, and game images.
* `Dockerfile` & `docker-compose.yml`: Container setup for running the Flask app alongside MongoDB.

---

### How to Run Locally
1. 
    Install dependencies: pip install -r requirements.txt


2. 
    Create a .env file with a SECRET_KEY (and an optional FREELLM_API_KEY for the AI chatbot).

3. 
    Run the Flask server: python app.py

4. 
    (Optional) Run both the web app and MongoDB together using Docker: docker compose up --build

