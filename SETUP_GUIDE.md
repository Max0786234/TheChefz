# Complete Setup Guide for Local Development

## Step 1: Install Required Libraries

### Option A: Install from requirements.txt (Recommended)

Open your terminal/command prompt in the project folder and run:

```bash
pip install -r requirements.txt
```

### Option B: Install Libraries Manually

If you prefer to install one by one, run these commands:

```bash
pip install Flask==3.0.0
pip install mysql-connector-python==9.0.0
pip install Werkzeug==3.0.1
pip install spacy==3.8.1
pip install nltk==3.9.2
pip install gunicorn==21.2.0
pip install pandas==2.2.0
```

### Step 1.5: Download Required NLP Models

After installing the libraries, you need to download the spaCy English model:

```bash
python -m spacy download en_core_web_sm
```

**Note:** NLTK's wordnet will be downloaded automatically when you first run the app.

---

## Step 2: Set Up MySQL Database

### 2.1 Install MySQL (if not already installed)

- **Windows**: Download MySQL Installer from https://dev.mysql.com/downloads/installer/
- **Mac**: `brew install mysql` or download from MySQL website
- **Linux**: `sudo apt-get install mysql-server` (Ubuntu/Debian) or `sudo yum install mysql-server` (CentOS/RHEL)

### 2.2 Start MySQL Service

- **Windows**: MySQL should start automatically, or use Services app
- **Mac/Linux**: `sudo systemctl start mysql` or `sudo service mysql start`

### 2.3 Create Database and User

Open MySQL command line or MySQL Workbench and run:

```sql
-- Create database
CREATE DATABASE recipe_system;

-- Create user (optional, or use root)
CREATE USER 'recipe_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON recipe_system.* TO 'recipe_user'@'localhost';
FLUSH PRIVILEGES;
```

### 2.4 Import Recipe Data

If you have a CSV file with recipes, you can use the `SQLConnector.py` script:

```bash
python SQLConnector.py
```

Or manually import your recipe data into the `recipes` table.

---

## Step 3: Configure Database Connection

### Option A: Update app.py directly (for local testing)

Open `app.py` and find the `get_db_config()` function (around line 74). Update it with your MySQL credentials:

```python
def get_db_config():
    return {
        "host": "localhost",
        "user": "root",  # or your MySQL username
        "password": "Xam@786687",  # your MySQL password
        "database": "recipe_system"
    }
```

### Option B: Use Environment Variables (Recommended)

Create a `.env` file in your project root (optional, for better security):

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=recipe_system
SECRET_KEY=your-secret-key-here
```

Then install python-dotenv:
```bash
pip install python-dotenv
```

And update `app.py` to load from .env (add at the top):
```python
from dotenv import load_dotenv
load_dotenv()
```

---

## Step 4: Verify Required Files

Make sure these files exist in your project folder:

- ✅ `app.py` - Main Flask application
- ✅ `unique_ingredients_master.txt` - Ingredient list (required!)
- ✅ `templates/` folder with all HTML files
- ✅ `static/css/style.css` and `static/js/main.js`

---

## Step 5: Initialize Database Tables

The app will automatically create the `users` and `user_profiles` tables on first run. But you can also run this manually:

```bash
python app.py
```

The `init_db()` function will run automatically and create the tables.

---

## Step 6: Run the Flask Application

### Method 1: Run directly with Python (Development)

```bash
python app.py
```

The app will start at: **http://localhost:5000**

### Method 2: Run with Flask command

```bash
flask run
```

### Method 3: Run with Gunicorn (Production-like)

```bash
gunicorn app:app
```

---

## Step 7: Access the Web Application

1. Open your web browser
2. Navigate to: **http://localhost:5000** or **http://127.0.0.1:5000**
3. You should see the login page
4. Create a new account or login
5. Start searching for recipes!

---

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'flask'"
**Solution:** Make sure you installed all requirements: `pip install -r requirements.txt`

### Issue: "OSError: Can't find model 'en_core_web_sm'"
**Solution:** Download the spaCy model: `python -m spacy download en_core_web_sm`

### Issue: "Error connecting to MySQL"
**Solution:** 
- Check MySQL is running: `mysql --version`
- Verify database credentials in `app.py`
- Make sure database `recipe_system` exists

### Issue: "FileNotFoundError: unique_ingredients_master.txt"
**Solution:** Make sure `unique_ingredients_master.txt` is in the same folder as `app.py`

### Issue: Port 5000 already in use
**Solution:** 
- Change port in `app.py` (last line): `app.run(debug=True, host='0.0.0.0', port=5001)`
- Or kill the process using port 5000

### Issue: "Table 'recipes' doesn't exist"
**Solution:** Import your recipe data using `SQLConnector.py` or manually create the recipes table

---

## Quick Start Checklist

- [ ] Install Python 3.12+ (check with `python --version`)
- [ ] Install all libraries: `pip install -r requirements.txt`
- [ ] Download spaCy model: `python -m spacy download en_core_web_sm`
- [ ] Install and start MySQL
- [ ] Create database: `CREATE DATABASE recipe_system;`
- [ ] Update database credentials in `app.py`
- [ ] Verify `unique_ingredients_master.txt` exists
- [ ] Import recipe data (if needed)
- [ ] Run: `python app.py`
- [ ] Open browser: http://localhost:5000

---

## Testing the Application

1. **Register a new account** at http://localhost:5000/register
2. **Login** with your credentials
3. **Search for recipes** using natural language like:
   - "chicken recipes with vegetables"
   - "vegetarian pasta, easy difficulty"
   - "high energy breakfast recipes"
4. **View recipe details** by clicking on any recipe
5. **Update your profile** with nutritional information

---

## Development vs Production

- **Development**: Use `python app.py` (enables debug mode)
- **Production**: Use `gunicorn app:app` (better performance)

For local testing, development mode is fine!

