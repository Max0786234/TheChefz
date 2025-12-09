# Chefz Recipe Finder

A Flask-based web application for finding recipes using natural language processing. Users can create accounts, search for recipes using natural language prompts, and manage their nutritional profile.

## Features

- **User Authentication**: Register and login system
- **Natural Language Recipe Search**: Enter prompts like "chicken recipes with vegetables, easy difficulty"
- **Recipe Display**: View recipes with images, ingredients, instructions, and nutritional information
- **User Profile**: Manage demographic and nutritional information

## Tech Stack

- **Frontend**: HTML + CSS + JavaScript + Bootstrap 5
- **Backend**: Python (Flask)
- **Database**: MySQL
- **NLP**: spaCy + NLTK
- **Deployment**: GitHub + Render

## Setup Instructions

### Prerequisites

- Python 3.12+
- MySQL Server
- pip

### Installation

1. Clone the repository:
```bash
git clone <your-repo-url>
cd Chefz
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Download spaCy model:
```bash
python -m spacy download en_core_web_sm
```

5. Set up MySQL database:
   - Create a database named `recipe_system`
   - Import your recipe data into the `recipes` table
   - Update database credentials in `app.py` or use environment variables

6. Configure environment variables (optional):
```bash
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=your_password
export DB_NAME=recipe_system
export SECRET_KEY=your_secret_key
```

7. Run the application:
```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Database Schema

### Users Table
- id (INT, PRIMARY KEY, AUTO_INCREMENT)
- username (VARCHAR(80), UNIQUE)
- email (VARCHAR(120), UNIQUE)
- password_hash (VARCHAR(255))
- created_at (TIMESTAMP)

### User Profiles Table
- id (INT, PRIMARY KEY, AUTO_INCREMENT)
- user_id (INT, FOREIGN KEY)
- age (INT)
- gender (VARCHAR(20))
- height_cm (DECIMAL)
- weight_kg (DECIMAL)
- activity_level (VARCHAR(20))
- dietary_preference (VARCHAR(50))
- allergies (TEXT)
- health_conditions (TEXT)
- daily_calorie_goal (INT)
- updated_at (TIMESTAMP)

### Recipes Table
- Should contain recipe data with columns matching the schema used in `RecipeResults_prompt.py`

## Deployment on Render

1. **Push your code to GitHub**
   - Make sure all files are committed and pushed to your repository

2. **Create a MySQL Database on Render**
   - Go to Render Dashboard → New → PostgreSQL (or MySQL if available)
   - Note down the connection details (host, database, user, password, port)

3. **Create a new Web Service on Render**
   - Go to Render Dashboard → New → Web Service
   - Connect your GitHub repository
   - Select the repository and branch

4. **Configure Build Settings:**
   - **Build Command**: `pip install -r requirements.txt && python -m spacy download en_core_web_sm`
   - **Start Command**: `gunicorn app:app` (or `python app.py` for development)

5. **Add Environment Variables in Render Dashboard:**
   - `DB_HOST`: Your MySQL database host
   - `DB_USER`: Your MySQL database user
   - `DB_PASSWORD`: Your MySQL database password
   - `DB_NAME`: Your MySQL database name (e.g., `recipe_system`)
   - `SECRET_KEY`: A random secret key for Flask sessions (generate using: `python -c "import secrets; print(secrets.token_hex(32))"`)
   - `FLASK_ENV`: Set to `production` (optional)

6. **Deploy!**
   - Click "Create Web Service"
   - Wait for the build to complete
   - Your app will be live at the provided URL

### Important Notes for Deployment:
- Make sure your MySQL database is accessible from Render's servers
- The `unique_ingredients_master.txt` file must be in the root directory
- Ensure your `recipes` table is populated with data before deploying
- For production, use a managed MySQL service (like Render's MySQL addon or external service)

## File Structure

```
Chefz/
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── runtime.txt                 # Python version
├── README.md                   # This file
├── templates/                  # HTML templates
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── search.html
│   ├── recipe_detail.html
│   └── profile.html
├── static/                     # Static files
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
├── unique_ingredients_master.txt  # Ingredient list
└── RecipeResults_prompt.py     # Original NLP logic
```

## License

This project is open source and available under the MIT License.

