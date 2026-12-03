from flask import Flask, render_template, request, redirect, flash, session, Response
from database import get_db_connection
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import date, datetime
import csv
import io

import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")


# ==========================================
# HOME PAGE
# ==========================================
@app.route("/")
def home():
    return render_template("index.html")
# ==========================================
# ADMIN LOGIN
# ==========================================
@app.route("/login", methods=["POST"])
def login():

    connection = None
    cursor = None

    try:
        username = request.form.get("username")
        password = request.form.get("password")

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM admin WHERE username = %s",
            (username,)
        )

        admin = cursor.fetchone()

        if admin and check_password_hash(admin["password"], password):

            session["admin_id"] = admin["admin_id"]
            session["username"] = admin["username"]

            flash("Login successful!", "success")
            return redirect("/dashboard")

        flash("Invalid username or password!", "danger")
        return redirect("/")

    except Exception as e:
        return f"Login Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

# ==========================================
# ADMIN PROFILE
# ==========================================
@app.route("/admin-profile")
def admin_profile():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT admin_id, username, email, created_at
            FROM admin
            WHERE admin_id = %s
            """,
            (session["admin_id"],)
        )

        admin = cursor.fetchone()

        return render_template("admin_profile.html", admin=admin)

    except Exception as e:
        return f"Admin Profile Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
           # ==========================================
# EDIT ADMIN PROFILE
# ==========================================
@app.route("/edit-admin-profile", methods=["GET", "POST"])
def edit_admin_profile():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip()

            if not username:
                flash("Username cannot be empty!", "danger")
                return redirect("/edit-admin-profile")

            cursor.execute(
                """
                SELECT admin_id FROM admin
                WHERE username = %s AND admin_id != %s
                """,
                (username, session["admin_id"])
            )

            existing_admin = cursor.fetchone()

            if existing_admin:
                flash("Username already exists!", "danger")
                return redirect("/edit-admin-profile")

            cursor.execute(
                """
                UPDATE admin
                SET username = %s, email = %s
                WHERE admin_id = %s
                """,
                (username, email or None, session["admin_id"])
            )

            connection.commit()

            session["username"] = username

            flash("Profile updated successfully!", "success")
            return redirect("/admin-profile")

        cursor.execute(
            """
            SELECT admin_id, username, email, created_at
            FROM admin
            WHERE admin_id = %s
            """,
            (session["admin_id"],)
        )

        admin = cursor.fetchone()

        return render_template("edit_admin_profile.html", admin=admin)

    except Exception as e:
        if connection:
            connection.rollback()
        return f"Edit Profile Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

# ==========================================
# CHANGE ADMIN PASSWORD
# ==========================================
@app.route("/change-password", methods=["GET", "POST"])
def change_password():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            current_password = request.form.get("current_password")
            new_password = request.form.get("new_password")
            confirm_password = request.form.get("confirm_password")

            cursor.execute(
                "SELECT password FROM admin WHERE admin_id = %s",
                (session["admin_id"],)
            )

            admin = cursor.fetchone()

            if not admin or not check_password_hash(
                admin["password"], current_password
            ):
                flash("Current password is incorrect!", "danger")
                return redirect("/change-password")

            if len(new_password) < 8:
                flash("New password must contain at least 8 characters!", "danger")
                return redirect("/change-password")

            if new_password != confirm_password:
                flash("New passwords do not match!", "danger")
                return redirect("/change-password")

            if new_password == current_password:
                flash("New password must be different from current password!", "danger")
                return redirect("/change-password")

            hashed_password = generate_password_hash(new_password)

            cursor.execute(
                "UPDATE admin SET password = %s WHERE admin_id = %s",
                (hashed_password, session["admin_id"])
            )

            connection.commit()

            flash("Password changed successfully!", "success")
            return redirect("/admin-profile")

        return render_template("change_password.html")

    except Exception as e:
        if connection:
            connection.rollback()
        return f"Change Password Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

# ==========================================
# DASHBOARD
# ==========================================
@app.route("/dashboard")
def dashboard():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # TOTAL PRODUCTS
        cursor.execute("""
            SELECT COUNT(*) AS total_products
            FROM products
        """)
        total_products = cursor.fetchone()["total_products"]

        # TOTAL STOCK
        cursor.execute("""
            SELECT COALESCE(SUM(quantity), 0) AS total_stock
            FROM products
        """)
        total_stock = cursor.fetchone()["total_stock"]

        # LOW STOCK COUNT
        cursor.execute("""
            SELECT COUNT(*) AS low_stock
            FROM products
            WHERE quantity <= reorder_level
        """)
        low_stock = cursor.fetchone()["low_stock"]

        # TOTAL SALES REVENUE
        cursor.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS total_revenue
            FROM sales
        """)
        total_revenue = cursor.fetchone()["total_revenue"]

        # TOTAL UNITS SOLD
        cursor.execute("""
            SELECT COALESCE(SUM(quantity_sold), 0) AS total_units_sold
            FROM sales
        """)
        total_units_sold = cursor.fetchone()["total_units_sold"]

        # TOTAL TRANSACTIONS
        cursor.execute("""
            SELECT COUNT(*) AS total_transactions
            FROM sales
        """)
        total_transactions = cursor.fetchone()["total_transactions"]

        # LOW STOCK PRODUCTS
        cursor.execute("""
            SELECT product_name, quantity, reorder_level
            FROM products
            WHERE quantity <= reorder_level
            ORDER BY quantity ASC
            LIMIT 5
        """)
        low_stock_products = cursor.fetchall()

        # DASHBOARD INVENTORY OVERVIEW
        cursor.execute("""
            SELECT product_name,
                   category,
                   quantity,
                   reorder_level
            FROM products
            ORDER BY product_id DESC
            LIMIT 8
        """)
        dashboard_products = cursor.fetchall()

        # TOP SELLING PRODUCTS
        cursor.execute("""
            SELECT p.product_name,
                   SUM(s.quantity_sold) AS total_sold
            FROM sales s
            JOIN products p ON s.product_id = p.product_id
            GROUP BY p.product_id, p.product_name
            ORDER BY total_sold DESC
            LIMIT 5
        """)
        top_products = cursor.fetchall()

        return render_template(
            "dashboard.html",
            total_products=total_products,
            total_stock=total_stock,
            low_stock=low_stock,
            total_revenue=total_revenue,
            total_units_sold=total_units_sold,
            total_transactions=total_transactions,
            low_stock_products=low_stock_products,
            dashboard_products=dashboard_products,
            top_products=top_products
        )

    except Exception as e:
        return f"Dashboard Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# PRODUCT MANAGEMENT
# ==========================================
@app.route("/products", methods=["GET", "POST"])
def products():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            product_name = request.form.get("product_name")
            category = request.form.get("category")
            price = request.form.get("price")
            quantity = request.form.get("quantity")
            reorder_level = request.form.get("reorder_level")
            supplier = request.form.get("supplier")
            expiry_date = request.form.get("expiry_date") or None

            cursor.execute("""
                INSERT INTO products
                (product_name, category, price, quantity,
                 reorder_level, supplier, expiry_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                product_name,
                category,
                price,
                quantity,
                reorder_level,
                supplier,
                expiry_date
            ))

            connection.commit()

            flash("Product added successfully!", "success")
            return redirect("/products")

        cursor.execute("""
            SELECT *
            FROM products
            ORDER BY product_id DESC
        """)

        products_list = cursor.fetchall()

        return render_template(
            "products.html",
            products=products_list
        )

    except Exception as e:
        if connection:
            connection.rollback()
        flash(str(e), "danger")
        return redirect("/products")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# EDIT PRODUCT
# ==========================================
@app.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            product_name = request.form.get("product_name")
            category = request.form.get("category")
            price = request.form.get("price")
            quantity = request.form.get("quantity")
            reorder_level = request.form.get("reorder_level")
            supplier = request.form.get("supplier")
            expiry_date = request.form.get("expiry_date") or None

            cursor.execute("""
                UPDATE products
                SET product_name=%s,
                    category=%s,
                    price=%s,
                    quantity=%s,
                    reorder_level=%s,
                    supplier=%s,
                    expiry_date=%s
                WHERE product_id=%s
            """, (
                product_name,
                category,
                price,
                quantity,
                reorder_level,
                supplier,
                expiry_date,
                product_id
            ))

            connection.commit()

            flash("Product updated successfully!", "success")
            return redirect("/products")

        cursor.execute("""
            SELECT *
            FROM products
            WHERE product_id=%s
        """, (product_id,))

        product = cursor.fetchone()

        if not product:
            flash("Product not found!", "danger")
            return redirect("/products")

        return render_template(
            "edit_product.html",
            product=product
        )

    except Exception as e:
        if connection:
            connection.rollback()
        flash(str(e), "danger")
        return redirect("/products")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# DELETE PRODUCT
# ==========================================
@app.route("/products/delete/<int:product_id>")
def delete_product(product_id):

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM products WHERE product_id=%s",
            (product_id,)
        )

        connection.commit()

        flash("Product deleted successfully!", "success")

    except Exception as e:
        if connection:
            connection.rollback()
        flash(str(e), "danger")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect("/products")


# ==========================================
# INVENTORY MANAGEMENT
# ==========================================
@app.route("/inventory")
def inventory():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT COUNT(*) AS total_products,
                   COALESCE(SUM(quantity), 0) AS total_stock,
                   COALESCE(SUM(price * quantity), 0) AS total_value,
                   COALESCE(
                       SUM(CASE WHEN quantity <= reorder_level
                           THEN 1 ELSE 0 END), 0
                   ) AS low_stock
            FROM products
        """)

        stats = cursor.fetchone()

        cursor.execute("""
            SELECT *,
                   (price * quantity) AS stock_value
            FROM products
            ORDER BY product_name
        """)

        products_list = cursor.fetchall()

        cursor.execute("""
            SELECT category,
                   SUM(price * quantity) AS category_value
            FROM products
            GROUP BY category
        """)

        category_values = cursor.fetchall()

        cursor.execute("""
            SELECT product_name,
                   (price * quantity) AS stock_value
            FROM products
            ORDER BY stock_value DESC
            LIMIT 1
        """)

        highest_value_product = cursor.fetchone()

        return render_template(
            "inventory.html",
            total_products=stats["total_products"],
            total_stock=stats["total_stock"],
            low_stock=stats["low_stock"],
            total_value=stats["total_value"],
            products=products_list,
            category_values=category_values,
            highest_value_product=highest_value_product
        )

    except Exception as e:
        return f"Inventory Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# SALES MANAGEMENT
# ==========================================
@app.route("/sales", methods=["GET", "POST"])
def sales():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            product_id = request.form.get("product_id")
            quantity_sold = int(request.form.get("quantity_sold", 0))

            if quantity_sold <= 0:
                flash("Enter a valid sales quantity!", "danger")
                return redirect("/sales")

            cursor.execute("""
                SELECT *
                FROM products
                WHERE product_id = %s
                FOR UPDATE
            """, (product_id,))

            product = cursor.fetchone()

            if not product:
                flash("Product not found!", "danger")
                return redirect("/sales")

            if product["quantity"] < quantity_sold:
                flash("Insufficient stock available!", "danger")
                return redirect("/sales")

            unit_price = product["price"]
            total_amount = unit_price * quantity_sold

            cursor.execute("""
                INSERT INTO sales
                (product_id, quantity_sold, unit_price, total_amount)
                VALUES (%s, %s, %s, %s)
            """, (
                product_id,
                quantity_sold,
                unit_price,
                total_amount
            ))

            cursor.execute("""
                UPDATE products
                SET quantity = quantity - %s
                WHERE product_id = %s
            """, (quantity_sold, product_id))

            connection.commit()

            flash("Sale recorded and stock updated successfully!", "success")
            return redirect("/sales")

        cursor.execute("""
            SELECT product_id, product_name, price, quantity
            FROM products
            ORDER BY product_name
        """)

        products_list = cursor.fetchall()

        cursor.execute("""
            SELECT s.*, p.product_name
            FROM sales s
            JOIN products p ON s.product_id = p.product_id
            ORDER BY s.sale_date DESC
        """)

        sales_list = cursor.fetchall()

        return render_template(
            "sales.html",
            products=products_list,
            sales=sales_list
        )

    except Exception as e:
        if connection:
            connection.rollback()
        return f"Sales Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# STOCK ALERTS
# ==========================================
@app.route("/stock-alerts")
def stock_alerts():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM products
            WHERE quantity <= reorder_level
            ORDER BY quantity ASC
        """)

        products_list = cursor.fetchall()

        for product in products_list:

            if product["quantity"] <= 0:
                product["alert_priority"] = "Critical"
                product["alert_recommendation"] = "Restock immediately"

            elif product["quantity"] <= max(
                1, product["reorder_level"] // 2
            ):
                product["alert_priority"] = "High"
                product["alert_recommendation"] = "Order stock soon"

            else:
                product["alert_priority"] = "Medium"
                product["alert_recommendation"] = "Monitor stock"

        cursor.execute("""
            SELECT *
            FROM products
            WHERE expiry_date IS NOT NULL
            AND expiry_date >= CURDATE()
            AND expiry_date <= DATE_ADD(CURDATE(), INTERVAL 30 DAY)
            ORDER BY expiry_date ASC
        """)

        expiring_products = cursor.fetchall()

        cursor.execute("""
            SELECT *
            FROM products
            WHERE expiry_date IS NOT NULL
            AND expiry_date < CURDATE()
            ORDER BY expiry_date ASC
        """)

        expired_products = cursor.fetchall()

        critical_count = sum(
            1 for p in products_list
            if p["alert_priority"] == "Critical"
        )

        high_priority_count = sum(
            1 for p in products_list
            if p["alert_priority"] == "High"
        )

        medium_priority_count = sum(
            1 for p in products_list
            if p["alert_priority"] == "Medium"
        )

        return render_template(
            "stock_alerts.html",
            products=products_list,
            expiring_products=expiring_products,
            expired_products=expired_products,
            critical_count=critical_count,
            high_priority_count=high_priority_count,
            medium_priority_count=medium_priority_count
        )

    except Exception as e:
        return f"Stock Alerts Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# DEMAND FORECASTING
# ==========================================
@app.route("/forecast")
def forecast():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                p.product_id,
                p.product_name,
                p.category,
                p.quantity,
                p.reorder_level,
                p.price,
                COALESCE(SUM(s.quantity_sold), 0) AS total_sold,

                COALESCE(
                    SUM(
                        CASE
                            WHEN s.sale_date >= DATE_SUB(
                                CURDATE(), INTERVAL 29 DAY
                            )
                            THEN s.quantity_sold
                            ELSE 0
                        END
                    ), 0
                ) AS units_sold_last_30_days

            FROM products p

            LEFT JOIN sales s
            ON p.product_id = s.product_id

            GROUP BY
                p.product_id,
                p.product_name,
                p.category,
                p.quantity,
                p.reorder_level,
                p.price

            ORDER BY p.product_name
        """)

        products_data = cursor.fetchall()

        total_products = len(products_data)

        total_units_sold = sum(
            p["total_sold"] for p in products_data
        )

        restock_count = 0
        forecast_data = []

        for product in products_data:

            current_stock = product["quantity"]
            reorder_level = product["reorder_level"]

            daily_demand = (
                product["units_sold_last_30_days"] / 30
            )

            predicted_demand = round(daily_demand * 7, 2)

            recommended_stock = max(
                0,
                round(
                    predicted_demand
                    + reorder_level
                    - current_stock
                )
            )

            if daily_demand > 0:
                days_until_stockout = round(
                    current_stock / daily_demand, 1
                )
            else:
                days_until_stockout = None

            if current_stock <= 0:
                status = "Out of Stock"

            elif days_until_stockout is not None and days_until_stockout <= 3:
                status = "Critical"

            elif days_until_stockout is not None and days_until_stockout <= 7:
                status = "Low Stock"

            elif recommended_stock > 0:
                status = "Watch"

            else:
                status = "Stable"

            if recommended_stock > 0:
                restock_count += 1
                recommendation = (
                    "Consider ordering "
                    + str(recommended_stock)
                    + " units"
                )
            else:
                recommendation = "Current stock appears sufficient"

            product["daily_demand"] = round(daily_demand, 2)
            product["predicted_demand"] = predicted_demand
            product["recommended_stock"] = recommended_stock
            product["days_until_stockout"] = days_until_stockout
            product["status"] = status
            product["recommendation"] = recommendation

            forecast_data.append(product)

        return render_template(
            "forecast.html",
            products=forecast_data,
            total_products=total_products,
            total_units_sold=total_units_sold,
            restock_count=restock_count,
            forecast_method="30-day average sales-rate estimate"
        )

    except Exception as e:
        return f"Forecast Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

# ==========================================
# REPORTS AND ANALYTICS
# ==========================================
@app.route("/reports")
def reports():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Total Products
        cursor.execute("""
            SELECT COUNT(*) AS total_products
            FROM products
        """)
        total_products = cursor.fetchone()["total_products"]

        # Total Revenue
        cursor.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS total_revenue
            FROM sales
        """)
        total_revenue = cursor.fetchone()["total_revenue"]

        # Total Units Sold
        cursor.execute("""
            SELECT COALESCE(SUM(quantity_sold), 0) AS total_units_sold
            FROM sales
        """)
        total_units_sold = cursor.fetchone()["total_units_sold"]

        # Total Transactions
        cursor.execute("""
            SELECT COUNT(*) AS total_transactions
            FROM sales
        """)
        total_transactions = cursor.fetchone()["total_transactions"]

        # Top Selling Products
        cursor.execute("""
            SELECT
                p.product_name,
                SUM(s.quantity_sold) AS total_quantity,
                SUM(s.total_amount) AS total_revenue
            FROM sales s
            JOIN products p ON s.product_id = p.product_id
            GROUP BY p.product_id, p.product_name
            ORDER BY total_quantity DESC
            LIMIT 5
        """)
        top_products = cursor.fetchall()

        # Category-wise Sales
        cursor.execute("""
            SELECT
                p.category,
                COALESCE(SUM(s.quantity_sold), 0) AS total_quantity,
                COALESCE(SUM(s.total_amount), 0) AS total_revenue
            FROM products p
            LEFT JOIN sales s ON p.product_id = s.product_id
            GROUP BY p.category
            ORDER BY total_revenue DESC
        """)
        category_sales = cursor.fetchall()

        # Daily Sales
        cursor.execute("""
    SELECT
        DATE(sale_date) AS sale_day,
        SUM(total_amount) AS daily_revenue
    FROM sales
    WHERE sale_date >= DATE_SUB(CURDATE(), INTERVAL 29 DAY)
    GROUP BY DATE(sale_date)
    ORDER BY sale_day
""")
        daily_sales = cursor.fetchall()

        # Monthly Sales
        cursor.execute("""
            SELECT
                DATE_FORMAT(sale_date, '%Y-%m') AS sale_month,
                SUM(total_amount) AS monthly_revenue
            FROM sales
            WHERE sale_date >= DATE_SUB(CURDATE(), INTERVAL 5 MONTH)
            GROUP BY DATE_FORMAT(sale_date, '%Y-%m')
            ORDER BY sale_month
        """)
        monthly_sales = cursor.fetchall()

        # Best Selling Product
        cursor.execute("""
            SELECT
                p.product_name,
                SUM(s.quantity_sold) AS total_quantity,
                SUM(s.total_amount) AS total_revenue
            FROM sales s
            JOIN products p ON s.product_id = p.product_id
            GROUP BY p.product_id, p.product_name
            ORDER BY total_quantity DESC
            LIMIT 1
        """)
        best_product = cursor.fetchone()

        # Low Selling Products
        cursor.execute("""
            SELECT
                p.product_name,
                p.category,
                COALESCE(SUM(s.quantity_sold), 0) AS total_quantity,
                COALESCE(SUM(s.total_amount), 0) AS total_revenue
            FROM products p
            LEFT JOIN sales s ON p.product_id = s.product_id
            GROUP BY p.product_id, p.product_name, p.category
            ORDER BY total_quantity ASC
            LIMIT 5
        """)
        low_selling_products = cursor.fetchall()

        return render_template(
            "reports.html",
            total_products=total_products,
            total_revenue=total_revenue,
            total_units_sold=total_units_sold,
            total_transactions=total_transactions,
            top_products=top_products,
            category_sales=category_sales,
            daily_sales=daily_sales,
            monthly_sales=monthly_sales,
            best_product=best_product,
            low_selling_products=low_selling_products
        )

    except Exception as e:
        return f"Reports Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# EXPORT SALES REPORT TO CSV
# ==========================================
@app.route("/export-sales")
def export_sales():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                s.sale_id,
                p.product_name,
                s.quantity_sold,
                s.unit_price,
                s.total_amount,
                s.sale_date
            FROM sales s
            JOIN products p ON s.product_id = p.product_id
            ORDER BY s.sale_date DESC
        """)

        sales_data = cursor.fetchall()

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "Sale ID",
            "Product Name",
            "Quantity Sold",
            "Unit Price",
            "Total Amount",
            "Sale Date"
        ])

        for sale in sales_data:
            writer.writerow([
                sale["sale_id"],
                sale["product_name"],
                sale["quantity_sold"],
                sale["unit_price"],
                sale["total_amount"],
                sale["sale_date"]
            ])

        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition":
                "attachment; filename=sales_report.csv"
            }
        )

    except Exception as e:
        return f"Sales Export Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# EXPORT INVENTORY TO CSV
# ==========================================
@app.route("/export-inventory")
def export_inventory():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                product_id,
                product_name,
                category,
                price,
                quantity,
                reorder_level,
                supplier,
                expiry_date
            FROM products
            ORDER BY product_name
        """)

        inventory_data = cursor.fetchall()

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "Product ID",
            "Product Name",
            "Category",
            "Price",
            "Quantity",
            "Reorder Level",
            "Supplier",
            "Expiry Date"
        ])

        for product in inventory_data:
            writer.writerow([
                product["product_id"],
                product["product_name"],
                product["category"],
                product["price"],
                product["quantity"],
                product["reorder_level"],
                product["supplier"],
                product["expiry_date"]
            ])

        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition":
                "attachment; filename=inventory_report.csv"
            }
        )

    except Exception as e:
        return f"Inventory Export Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# SMART REORDER RECOMMENDATIONS
# ==========================================
@app.route("/reorder-recommendations")
def reorder_recommendations():

    if "admin_id" not in session:
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                product_id,
                product_name,
                category,
                price,
                quantity,
                reorder_level
            FROM products
            WHERE quantity <= reorder_level
            ORDER BY quantity ASC
        """)

        products_list = cursor.fetchall()
        print("REORDER DEBUG:", products_list)

        recommendations = []

        for product in products_list:

            target_stock = product["reorder_level"] * 2

            recommended_quantity = max(
                0,
                target_stock - product["quantity"]
            )

            estimated_cost = (
                recommended_quantity * product["price"]
            )

            if product["quantity"] <= 0:
                priority = "Critical"

            elif product["quantity"] <= max(
                1, product["reorder_level"] // 2
            ):
                priority = "High"

            else:
                priority = "Medium"

            recommendations.append({
                "product_id": product["product_id"],
                "product_name": product["product_name"],
                "category": product["category"],
                "current_stock": product["quantity"],
                "reorder_level": product["reorder_level"],
                "recommended_quantity": recommended_quantity,
"price": float(product["price"]),
"estimated_cost": float(estimated_cost),
"priority": priority
            })

        total_recommended = sum(
            p["recommended_quantity"] for p in recommendations
        )

        total_cost = sum(
            p["estimated_cost"] for p in recommendations
        )

        critical_count = sum(
            1 for p in recommendations
            if p["priority"] == "Critical"
        )

        high_count = sum(
            1 for p in recommendations
            if p["priority"] == "High"
        )

        medium_count = sum(
            1 for p in recommendations
            if p["priority"] == "Medium"
        )

        return render_template(
            "reorder_recommendations.html",
            recommendations=recommendations,
            total_recommended=total_recommended,
            total_cost=total_cost,
            critical_count=critical_count,
            high_count=high_count,
            medium_count=medium_count
        )

    except Exception as e:
        return f"Reorder Error: {str(e)}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# LOGOUT
# ==========================================
@app.route("/logout")
def logout():

    session.clear()

    flash("You have been logged out successfully!", "success")

    return redirect("/")


# ==========================================
# RUN APPLICATION
# ==========================================
if __name__ == "__main__":
    app.run(debug=True)