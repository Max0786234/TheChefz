#!/bin/bash

echo "========================================"
echo "Installing Required Libraries for Chefz"
echo "========================================"
echo ""

echo "Installing Flask..."
pip install Flask==3.0.0

echo "Installing MySQL Connector..."
pip install mysql-connector-python==9.0.0

echo "Installing Werkzeug..."
pip install Werkzeug==3.0.1

echo "Installing spaCy..."
pip install spacy==3.8.1

echo "Installing NLTK..."
pip install nltk==3.9.2

echo "Installing Gunicorn..."
pip install gunicorn==21.2.0

echo "Installing Pandas..."
pip install pandas==2.2.0

echo ""
echo "========================================"
echo "Downloading spaCy English Model..."
echo "========================================"
python -m spacy download en_core_web_sm

echo ""
echo "========================================"
echo "Installation Complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "1. Set up MySQL database"
echo "2. Update database credentials in app.py"
echo "3. Run: python app.py"
echo ""

