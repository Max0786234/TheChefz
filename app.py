from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from mysql.connector import Error
import re
import spacy
import nltk
from nltk.corpus import wordnet as wn
from functools import wraps
import os
from werkzeug.security import generate_password_hash, check_password_hash
import json

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# -----------------------------------
# ✅ NLP SETUP
# -----------------------------------
nltk.download('wordnet', quiet=True)
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading spaCy model...")
    import subprocess
    subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"], check=True)
    nlp = spacy.load("en_core_web_sm")

# -----------------------------------
# ✅ LOAD UNIQUE INGREDIENT MASTER
# -----------------------------------
VALID_INGREDIENTS = set()
try:
    with open("unique_ingredients_master.txt", "r", encoding="utf-8") as f:
        for line in f:
            VALID_INGREDIENTS.add(line.strip().lower())
except FileNotFoundError:
    print("Warning: unique_ingredients_master.txt not found")

# -----------------------------------
# ✅ FOOD SYNONYMS
# -----------------------------------
FOOD_SYNONYMS = {
    "prawn": "shrimp",
    "curd": "yogurt",
    "mince": "meat",
    "aubergine": "eggplant",
    "beefsteak": "beef"
}

# -----------------------------------
# ✅ STOPWORDS
# -----------------------------------
STOP_FOOD_WORDS = {
    "dish", "food", "meal", "make", "cook", "eat",
    "energy", "difficulty", "time", "recipe",
    "want", "need", "plate", "dinner", "lunch"
}

ENERGY_MAP = {"low": "Low Energy", "medium": "Medium Energy", "high": "High Energy"}
DIFFICULTY_MAP = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}
DIET_MAP = {
    "vegan": "Vegan",
    "vegetarian": "Vegetarian",
    "egg": "Eggitarian",
    "pescatarian": "Pescatarian",
    "non veg": "Non-Vegetarian",
    "non-veg": "Non-Vegetarian"
}

# -----------------------------------
# ✅ MYSQL CONFIG
# -----------------------------------
def get_db_config():
    return {
        "host": os.environ.get('DB_HOST', 'localhost'),
        "user": os.environ.get('DB_USER', 'root'),
        "password": os.environ.get('DB_PASSWORD', 'Xam@786687'),
        "database": os.environ.get('DB_NAME', 'recipe_system')
    }

# -----------------------------------
# ✅ DATABASE CONNECTION
# -----------------------------------
def get_db_connection():
    try:
        config = get_db_config()
        conn = mysql.connector.connect(**config)
        return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

# -----------------------------------
# ✅ INITIALIZE DATABASE TABLES
# -----------------------------------
def init_db():
    """Initialize database tables if they don't exist"""
    conn = get_db_connection()
    if not conn:
        print("Warning: Could not connect to database. Tables will be created on first connection.")
        return
    
    try:
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(80) UNIQUE NOT NULL,
                email VARCHAR(120) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(100),
                date_of_birth DATE,
                phone_number VARCHAR(20),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Add new columns if they don't exist (for existing databases)
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN full_name VARCHAR(100)")
        except:
            pass
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN date_of_birth DATE")
        except:
            pass
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN phone_number VARCHAR(20)")
        except:
            pass
        
        # Create user_profiles table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                age INT,
                gender VARCHAR(20),
                height_cm DECIMAL(5,2),
                weight_kg DECIMAL(5,2),
                activity_level VARCHAR(20),
                dietary_preference VARCHAR(50),
                allergies TEXT,
                health_conditions TEXT,
                daily_calorie_goal INT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        conn.commit()
        print("Database tables initialized successfully.")
    except Error as e:
        print(f"Error initializing database: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# -----------------------------------
# ✅ HELPER FUNCTIONS (from RecipeResults_prompt.py)
# -----------------------------------
def normalize_word(word):
    return FOOD_SYNONYMS.get(word, word)

def is_food_word(word):
    synsets = wn.synsets(word, pos=wn.NOUN)
    for syn in synsets:
        if "food" in syn.lexname():
            return True
    return False

def exists_in_unique_ingredients(word):
    word = word.lower()
    for ing in VALID_INGREDIENTS:
        if re.search(r"\b" + re.escape(word) + r"\b", ing):
            return True
    return False

def parse_prompt_nlp(prompt: str):
    doc = nlp(prompt.lower())
    
    include = []
    exclude = []
    words = [normalize_word(token.text.lower()) for token in doc]
    
    NEGATION_TRIGGERS = {"no", "not", "without", "exclude", "avoid"}
    
    i = 0
    while i < len(words):
        word = words[i]
        
        if word in NEGATION_TRIGGERS and i + 1 < len(words):
            next_word = words[i + 1]
            if (
                next_word not in STOP_FOOD_WORDS
                and is_food_word(next_word)
                and exists_in_unique_ingredients(next_word)
            ):
                exclude.append(next_word)
            i += 2
            continue
        
        if (
            word not in STOP_FOOD_WORDS
            and is_food_word(word)
            and exists_in_unique_ingredients(word)
        ):
            include.append(word)
        
        i += 1
    
    include = list(set(include))
    exclude = list(set(exclude))
    
    energy = "Any"
    for k in ENERGY_MAP:
        if k in prompt.lower():
            energy = ENERGY_MAP[k]
    
    difficulty = "Any"
    for k in DIFFICULTY_MAP:
        if k in prompt.lower():
            difficulty = DIFFICULTY_MAP[k]
    
    diet = "Any"
    for k in DIET_MAP:
        if k in prompt.lower():
            diet = DIET_MAP[k]
    
    return {
        "ingredients": include,
        "exclude": exclude,
        "diet": diet,
        "energy": energy,
        "satiety": "Any",
        "difficulty": difficulty,
        "min_cal": "",
        "max_cal": ""
    }

def build_query(filters):
    base_query = """
        SELECT
            id, Recipe_name, Recipe_URL, Image_URL, Author, Publish_Date,
            Ingredients, Instructions, Cuisine, Servings, Prep_time, Total_time,
            Cook_Note, Calories, Protein, Carbs, Fat, Fiber, Sugar, Sodium,
            Cholesterol, SatFat, Ingredient_Names,
            diet_type, energy_level, satiety_level, difficulty
        FROM recipes
        WHERE 1=1
    """
    
    values = []
    
    if filters["diet"] != "Any":
        base_query += " AND diet_type=%s"
        values.append(filters["diet"])
    
    if filters["energy"] != "Any":
        base_query += " AND energy_level=%s"
        values.append(filters["energy"])
    
    if filters["difficulty"] != "Any":
        base_query += " AND difficulty=%s"
        values.append(filters["difficulty"])
    
    return base_query, values

def ingredient_score(user_ingredients, excluded, ingredient_names, ingredients_raw):
    full_text = ((ingredient_names or "") + " " + (ingredients_raw or "")).lower()
    
    for ex in excluded:
        if re.search(r"\b" + re.escape(ex) + r"\b", full_text):
            return -1
    
    score = 0
    for ing in user_ingredients:
        if re.search(r"\b" + re.escape(ing) + r"\b", full_text):
            score += 1
    
    percent = round((score / max(len(user_ingredients), 1)) * 100, 2)
    return percent

# -----------------------------------
# ✅ AUTHENTICATION DECORATOR
# -----------------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# -----------------------------------
# ✅ ROUTES
# -----------------------------------

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('search'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('register.html')
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'danger')
            return render_template('register.html')
        
        cursor = conn.cursor()
        
        try:
            password_hash = generate_password_hash(password)
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
                (username, email, password_hash)
            )
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except mysql.connector.IntegrityError:
            flash('Username or email already exists.', 'danger')
        except Error as e:
            flash(f'An error occurred: {str(e)}', 'danger')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Please enter both username and password.', 'danger')
            return render_template('login.html')
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'danger')
            return render_template('login.html')
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('search'))
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/search', methods=['GET', 'POST'])
@login_required
def search():
    if request.method == 'POST':
        user_prompt = request.form.get('prompt', '').strip()
        
        if not user_prompt:
            flash('Please enter a search prompt.', 'warning')
            return render_template('search.html')
        
        try:
            # Parse user prompt using NLP (from RecipeResults_prompt.py)
            user_filters = parse_prompt_nlp(user_prompt)
            
            conn = get_db_connection()
            if not conn:
                flash('Database connection error. Please try again later.', 'danger')
                return render_template('search.html')
            
            try:
                cursor = conn.cursor(dictionary=True)
                query, values = build_query(user_filters)
                cursor.execute(query, values)
                results = cursor.fetchall()
                
                # Rank results using ingredient matching (from RecipeResults_prompt.py)
                ranked_results = []
                for r in results:
                    score = ingredient_score(
                        user_filters["ingredients"],
                        user_filters["exclude"],
                        r.get("Ingredient_Names", ""),
                        r.get("Ingredients", "")
                    )
                    
                    if user_filters["ingredients"]:
                        if score > 0:
                            ranked_results.append((score, r))
                    else:
                        if score != -1:
                            ranked_results.append((0, r))
                
                ranked_results.sort(reverse=True, key=lambda x: x[0])
                
                if not ranked_results:
                    flash('No recipes found matching your criteria. Try adjusting your search.', 'info')
                
                return render_template('search.html', results=ranked_results, prompt=user_prompt, filters=user_filters)
            except Error as e:
                flash(f'Database error: {str(e)}', 'danger')
                return render_template('search.html')
            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()
        except Exception as e:
            flash(f'An error occurred while processing your search: {str(e)}', 'danger')
            return render_template('search.html')
    
    return render_template('search.html')

@app.route('/recipe/<int:recipe_id>')
@login_required
def recipe_detail(recipe_id):
    conn = get_db_connection()
    if not conn:
        flash('Database connection error.', 'danger')
        return redirect(url_for('search'))
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT * FROM recipes WHERE id = %s
    """, (recipe_id,))
    recipe = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not recipe:
        flash('Recipe not found.', 'danger')
        return redirect(url_for('search'))
    
    return render_template('recipe_detail.html', recipe=recipe)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    conn = get_db_connection()
    if not conn:
        flash('Database connection error.', 'danger')
        return redirect(url_for('search'))
    
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        # Handle basic user info update
        if 'update_basic_info' in request.form:
            full_name = request.form.get('full_name')
            date_of_birth = request.form.get('date_of_birth')
            phone_number = request.form.get('phone_number')
            
            cursor.execute("""
                UPDATE users SET
                    full_name = %s, date_of_birth = %s, phone_number = %s
                WHERE id = %s
            """, (full_name, date_of_birth if date_of_birth else None, phone_number, session['user_id']))
            conn.commit()
            flash('Basic information updated successfully!', 'success')
        
        # Handle email update
        elif 'update_email' in request.form:
            new_email = request.form.get('new_email')
            if new_email:
                try:
                    cursor.execute("UPDATE users SET email = %s WHERE id = %s", (new_email, session['user_id']))
                    conn.commit()
                    flash('Email updated successfully!', 'success')
                except mysql.connector.IntegrityError:
                    flash('Email already exists. Please use a different email.', 'danger')
        
        # Handle password update
        elif 'update_password' in request.form:
            current_password = request.form.get('current_password')
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')
            
            # Get current user
            cursor.execute("SELECT password_hash FROM users WHERE id = %s", (session['user_id'],))
            user = cursor.fetchone()
            
            if user and check_password_hash(user['password_hash'], current_password):
                if new_password == confirm_password:
                    if len(new_password) >= 6:
                        new_hash = generate_password_hash(new_password)
                        cursor.execute("UPDATE users SET password_hash = %s WHERE id = %s", (new_hash, session['user_id']))
                        conn.commit()
                        flash('Password updated successfully!', 'success')
                    else:
                        flash('Password must be at least 6 characters long.', 'danger')
                else:
                    flash('New passwords do not match.', 'danger')
            else:
                flash('Current password is incorrect.', 'danger')
        
        # Handle nutritional profile update
        else:
            age = request.form.get('age')
            gender = request.form.get('gender')
            height_cm = request.form.get('height_cm')
            weight_kg = request.form.get('weight_kg')
            activity_level = request.form.get('activity_level')
            dietary_preference = request.form.get('dietary_preference')
            allergies = request.form.get('allergies')
            health_conditions = request.form.get('health_conditions')
            daily_calorie_goal = request.form.get('daily_calorie_goal')
            
            # Check if profile exists
            cursor.execute("SELECT id FROM user_profiles WHERE user_id = %s", (session['user_id'],))
            profile_exists = cursor.fetchone()
            
            if profile_exists:
                cursor.execute("""
                    UPDATE user_profiles SET
                        age = %s, gender = %s, height_cm = %s, weight_kg = %s,
                        activity_level = %s, dietary_preference = %s, allergies = %s,
                        health_conditions = %s, daily_calorie_goal = %s
                    WHERE user_id = %s
                """, (age, gender, height_cm, weight_kg, activity_level, dietary_preference,
                      allergies, health_conditions, daily_calorie_goal, session['user_id']))
            else:
                cursor.execute("""
                    INSERT INTO user_profiles 
                    (user_id, age, gender, height_cm, weight_kg, activity_level,
                     dietary_preference, allergies, health_conditions, daily_calorie_goal)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (session['user_id'], age, gender, height_cm, weight_kg, activity_level,
                      dietary_preference, allergies, health_conditions, daily_calorie_goal))
            
            conn.commit()
            flash('Nutritional profile updated successfully!', 'success')
    
    # Get current user info
    cursor.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
    user_data = cursor.fetchone()
    
    # Get current profile
    cursor.execute("SELECT * FROM user_profiles WHERE user_id = %s", (session['user_id'],))
    profile_data = cursor.fetchone()
    cursor.close()
    conn.close()
    
    return render_template('profile.html', user=user_data, profile=profile_data)

@app.route('/help')
def help():
    """Help page explaining how to write prompts"""
    return render_template('help.html')

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    app.run(debug=debug, host='0.0.0.0', port=port)

