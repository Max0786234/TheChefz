# Deployment Checklist for Render

## Pre-Deployment Checklist

### ✅ Code Ready
- [x] Flask app (`app.py`) is production-ready
- [x] All templates use Bootstrap 5
- [x] RecipeResults_prompt.py functionality integrated
- [x] Error handling implemented
- [x] Environment variables configured

### ✅ Files Required
- [x] `Procfile` - Created for gunicorn
- [x] `requirements.txt` - All dependencies listed
- [x] `runtime.txt` - Python version specified
- [x] `unique_ingredients_master.txt` - Must be in repository
- [x] `.gitignore` - Properly configured

### ✅ Database Setup
- [ ] MySQL database created on Render (or external service)
- [ ] Database tables created (users, user_profiles, recipes)
- [ ] Recipe data imported into `recipes` table
- [ ] Database connection tested

### ✅ Environment Variables (Set in Render Dashboard)
- [ ] `DB_HOST` - Your MySQL host
- [ ] `DB_USER` - Your MySQL username
- [ ] `DB_PASSWORD` - Your MySQL password
- [ ] `DB_NAME` - Database name (e.g., `recipe_system`)
- [ ] `SECRET_KEY` - Random secret key (generate with: `python -c "import secrets; print(secrets.token_hex(32))"`)
- [ ] `FLASK_ENV` - Set to `production` (optional)

### ✅ Build Settings (Render)
- [ ] Build Command: `pip install -r requirements.txt && python -m spacy download en_core_web_sm`
- [ ] Start Command: `gunicorn app:app`

### ✅ Testing
- [ ] Test user registration
- [ ] Test user login
- [ ] Test recipe search with natural language
- [ ] Test recipe detail view
- [ ] Test profile update

## Quick Start Commands

### Generate Secret Key:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Test Locally:
```bash
python app.py
```

### Test with Gunicorn (Production-like):
```bash
gunicorn app:app
```

## Common Issues

1. **spaCy model not found**: Make sure build command includes `python -m spacy download en_core_web_sm`
2. **Database connection failed**: Verify environment variables are set correctly
3. **Module not found**: Check `requirements.txt` has all dependencies
4. **Port issues**: Render automatically sets PORT environment variable

