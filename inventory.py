

import sqlite3
import csv
from datetime import datetime

# Database connection
conn = sqlite3.connect("inventory.db")
cursor = conn.cursor()


# Create database tables
def create_tables():
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            product_name TEXT,
            quantity INTEGER,
            total_amount REAL,
            sale_date TEXT
        )
    """)

    conn.commit()


# Add a new product
def add_product():
    print("\n--- Add New Product ---")

    name = input("Enter product name: ").strip()

    if not name:
        print("Product name cannot be empty.")
        return

    try:
        price = float(input("Enter product price: "))
        quantity = int(input("Enter product quantity: "))

        if price <= 0 or quantity < 0:
            print("Price must be positive and quantity cannot be negative.")
            return

        cursor.execute(
            "INSERT INTO products (name, price, quantity) VALUES (?, ?, ?)",
            (name, price, quantity)
        )

        conn.commit()
        print("Product added successfully!")

    except ValueError:
        print("Please enter valid numeric values.")


# Display all products
def view_products():
    print("\n--- Product Inventory ---")

    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    if not products:
        print("No products available.")
        return

    print("-" * 65)
    print(f"{'ID':<5}{'Name':<22}{'Price':<15}{'Quantity':<10}")
    print("-" * 65)

    for product in products:
        print(
            f"{product[0]:<5}"
            f"{product[1]:<22}"
            f"{product[2]:<15.2f}"
            f"{product[3]:<10}"
        )


# Update product details
def update_product():
    print("\n--- Update Product ---")

    try:
        product_id = int(input("Enter product ID: "))

        cursor.execute(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        )

        product = cursor.fetchone()

        if product is None:
            print("Product not found.")
            return

        price = float(input("Enter new price: "))
        quantity = int(input("Enter new quantity: "))

        if price <= 0 or quantity < 0:
            print("Invalid price or quantity.")
            return

        cursor.execute("""
            UPDATE products
            SET price = ?, quantity = ?
            WHERE id = ?
        """, (price, quantity, product_id))

        conn.commit()
        print("Product updated successfully!")

    except ValueError:
        print("Enter valid numeric values.")


# Delete a product
def delete_product():
    print("\n--- Delete Product ---")

    try:
        product_id = int(input("Enter product ID: "))

        cursor.execute(
            "SELECT id FROM products WHERE id = ?",
            (product_id,)
        )

        if cursor.fetchone() is None:
            print("Product not found.")
            return

        cursor.execute(
            "DELETE FROM products WHERE id = ?",
            (product_id,)
        )

        conn.commit()
        print("Product deleted successfully!")

    except ValueError:
        print("Enter a valid product ID.")


# Record a sale
def record_sale():
    print("\n--- Record Product Sale ---")

    try:
        product_id = int(input("Enter product ID: "))
        quantity = int(input("Enter quantity sold: "))

        if quantity <= 0:
            print("Quantity must be greater than zero.")
            return

        cursor.execute(
            "SELECT name, price, quantity FROM products WHERE id = ?",
            (product_id,)
        )

        product = cursor.fetchone()

        if product is None:
            print("Product not found.")
            return

        name, price, available_stock = product

        if quantity > available_stock:
            print("Insufficient stock!")
            print("Available stock:", available_stock)
            return

        total = price * quantity
        sale_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Save sale and update stock together
        with conn:
            conn.execute("""
                INSERT INTO sales
                (product_id, product_name, quantity,
                 total_amount, sale_date)
                VALUES (?, ?, ?, ?, ?)
            """, (product_id, name, quantity, total, sale_date))

            conn.execute("""
                UPDATE products
                SET quantity = quantity - ?
                WHERE id = ?
            """, (quantity, product_id))

        print("\nSale completed successfully!")
        print("Product:", name)
        print("Quantity sold:", quantity)
        print(f"Total amount: Rs. {total:.2f}")

    except ValueError:
        print("Enter valid numeric values.")


# Low stock alert
def low_stock_alert():
    print("\n--- Low Stock Products ---")

    cursor.execute("""
        SELECT name, quantity
        FROM products
        WHERE quantity <= 5
        ORDER BY quantity
    """)

    products = cursor.fetchall()

    if not products:
        print("No low-stock products.")
        return

    for product in products:
        print(f"{product[0]} - Only {product[1]} units remaining!")


# Sales report
def sales_report():
    print("\n--- Sales Report ---")

    cursor.execute("""
        SELECT COUNT(*), COALESCE(SUM(total_amount), 0)
        FROM sales
    """)

    total_transactions, revenue = cursor.fetchone()

    print("Total transactions:", total_transactions)
    print(f"Total revenue: Rs. {revenue:.2f}")

    cursor.execute("""
        SELECT product_name, SUM(quantity),
               SUM(total_amount)
        FROM sales
        GROUP BY product_name
    """)

    print("\nProduct-wise Sales:")

    for row in cursor.fetchall():
        print(
            f"{row[0]} | Quantity: {row[1]} | "
            f"Revenue: Rs. {row[2]:.2f}"
        )


# Export inventory to CSV
def export_inventory():
    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    with open("inventory_report.csv", "w", newline="",
              encoding="utf-8") as file:

        writer = csv.writer(file)

        writer.writerow(["ID", "Product Name", "Price", "Quantity"])
        writer.writerows(products)

    print("Inventory exported to inventory_report.csv")


# Main application
def main():

    create_tables()

    while True:

        print("\n================================")
        print(" INVENTORY MANAGEMENT SYSTEM")
        print("================================")

        print("1. Add Product")
        print("2. View Products")
        print("3. Update Product")
        print("4. Delete Product")
        print("5. Record Sale")
        print("6. Low Stock Alert")
        print("7. Sales Report")
        print("8. Export Inventory to CSV")
        print("9. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "1":
            add_product()

        elif choice == "2":
            view_products()

        elif choice == "3":
            update_product()

        elif choice == "4":
            delete_product()

        elif choice == "5":
            record_sale()

        elif choice == "6":
            low_stock_alert()

        elif choice == "7":
            sales_report()

        elif choice == "8":
            export_inventory()

        elif choice == "9":
            print("Thank you for using the system!")
            break

        else:
            print("Invalid choice! Please try again.")


if __name__ == "__main__":
    try:
        main()
    finally:
        conn.close()
        
