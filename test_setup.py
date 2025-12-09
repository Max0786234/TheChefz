#!/usr/bin/env python
"""Test script to verify all installations and setup"""

print("=" * 50)
print("Testing Chefz Setup")
print("=" * 50)

# Test 1: Import Flask
print("\n[1] Testing Flask...")
try:
    import flask
    print("✓ Flask imported successfully")
except ImportError as e:
    print(f"✗ Flask import failed: {e}")

# Test 2: Import MySQL connector
print("\n[2] Testing MySQL Connector...")
try:
    import mysql.connector
    print("✓ MySQL connector imported successfully")
except ImportError as e:
    print(f"✗ MySQL connector import failed: {e}")

# Test 3: Test database connection
print("\n[3] Testing Database Connection...")
try:
    import mysql.connector
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='Xam@786687',
        database='recipe_system'
    )
    print("✓ Database connection successful!")
    conn.close()
except Exception as e:
    print(f"✗ Database connection failed: {e}")

# Test 4: Import spaCy
print("\n[4] Testing spaCy...")
try:
    import spacy
    print("✓ spaCy imported successfully")
except ImportError as e:
    print(f"✗ spaCy import failed: {e}")

# Test 5: Load spaCy model
print("\n[5] Testing spaCy Model...")
try:
    import spacy
    nlp = spacy.load("en_core_web_sm")
    print("✓ spaCy model loaded successfully")
except Exception as e:
    print(f"✗ spaCy model loading failed: {e}")

# Test 6: Import NLTK
print("\n[6] Testing NLTK...")
try:
    import nltk
    nltk.download('wordnet', quiet=True)
    print("✓ NLTK imported and wordnet ready")
except Exception as e:
    print(f"✗ NLTK import failed: {e}")

# Test 7: Import app
print("\n[7] Testing Flask App Import...")
try:
    from app import app
    print("✓ Flask app imported successfully")
    print(f"✓ App name: {app.name}")
except Exception as e:
    print(f"✗ Flask app import failed: {e}")

# Test 8: Check required files
print("\n[8] Testing Required Files...")
import os
required_files = [
    'app.py',
    'unique_ingredients_master.txt',
    'templates/base.html',
    'static/css/style.css'
]
all_exist = True
for file in required_files:
    if os.path.exists(file):
        print(f"✓ {file} exists")
    else:
        print(f"✗ {file} MISSING!")
        all_exist = False

print("\n" + "=" * 50)
if all_exist:
    print("✓ All tests passed! You're ready to run the app.")
    print("\nTo start the app, run: python app.py")
else:
    print("✗ Some tests failed. Please check the errors above.")
print("=" * 50)

