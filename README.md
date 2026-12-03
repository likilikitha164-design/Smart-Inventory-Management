# Smart Inventory Management with Demand Forecasting

## Project Overview
Smart Inventory Management is a web-based application developed to simplify inventory tracking, monitor stock levels, record sales, and support better purchasing decisions through demand forecasting.

## Features
- Admin Login and Profile Management
- Product Management
- Inventory Tracking and Stock Valuation
- Sales Management
- Low Stock and Out-of-Stock Alerts
- Demand Forecasting using Historical Sales Averages
- Smart Reorder Recommendations
- Reports and Analytics
- CSV Export for Sales and Inventory

## Technologies Used
- Python
- Flask
- MySQL
- HTML
- CSS
- JavaScript

## Project Structure
- `app.py` – Main Flask application
- `database.py` – Database connection
- `templates/` – HTML templates
- `static/` – CSS and JavaScript files
- `requirements.txt` – Python dependencies
- `config.example.py` – Sample database configuration
- `.env.example` – Sample environment configuration

## Installation and Setup

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies:
   `pip install -r requirements.txt`
4. Create a MySQL database named `smart_inventory`.
5. Copy `config.example.py` to `config.py` and enter your own database credentials.
6. Copy `.env.example` to `.env` and generate your own Flask secret key.
7. Run the application:
   `python app.py`
8. Open `http://127.0.0.1:5000/` in your browser.

## Project Purpose
This project was developed as an academic mini-project to gain practical experience in Python web development, database integration, backend programming, and inventory management.