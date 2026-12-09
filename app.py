

import sqlite3
import pandas as pd
import streamlit as st
from pathlib import Path
from datetime import datetime

# --------------------------------
# DATABASE CONNECTION
# --------------------------------

DB_PATH = Path(__file__).resolve().parent / "inventory.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def create_tables():
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)

    conn.execute("""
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
    conn.close()


# --------------------------------
# DATABASE FUNCTIONS
# --------------------------------

def get_products():
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM products", conn)
    conn.close()
    return df


def get_sales():
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM sales", conn)
    conn.close()
    return df


def add_product(name, price, quantity):
    conn = get_connection()

    conn.execute("""
        INSERT INTO products (name, price, quantity)
        VALUES (?, ?, ?)
    """, (name, price, quantity))

    conn.commit()
    conn.close()


def update_product(product_id, price, quantity):
    conn = get_connection()

    conn.execute("""
        UPDATE products
        SET price = ?, quantity = ?
        WHERE id = ?
    """, (price, quantity, product_id))

    conn.commit()
    conn.close()


def delete_product(product_id):
    conn = get_connection()

    conn.execute(
        "DELETE FROM products WHERE id = ?",
        (product_id,)
    )

    conn.commit()
    conn.close()


def record_sale(product_id, quantity):
    conn = get_connection()

    try:
        product = conn.execute("""
            SELECT name, price, quantity
            FROM products
            WHERE id = ?
        """, (product_id,)).fetchone()

        if product is None:
            return False, "Product not found."

        name, price, stock = product

        if quantity <= 0:
            return False, "Quantity must be greater than zero."

        if quantity > stock:
            return False, f"Only {stock} units are available."

        total = price * quantity
        sale_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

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

        return True, f"Sale completed! Total: Rs. {total:,.2f}"

    except sqlite3.Error as error:
        return False, f"Database error: {error}"

    finally:
        conn.close()


# --------------------------------
# PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="Inventory Management",
    page_icon="📦",
    layout="wide"
)

create_tables()

# --------------------------------
# SIDEBAR
# --------------------------------

st.sidebar.title("📦 Inventory System")
st.sidebar.caption("Product & Sales Management")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Product Management",
        "Sales Management",
        "Sales Reports"
    ]
)

st.sidebar.divider()
st.sidebar.info("Built using Python, SQLite and Streamlit")


# --------------------------------
# DASHBOARD
# --------------------------------

if page == "Dashboard":

    st.title("📊 Inventory Dashboard")
    st.write("Overview of your products, stock and sales.")

    products = get_products()
    sales = get_sales()

    total_products = len(products)

    total_stock = (
        int(products["quantity"].sum())
        if not products.empty else 0
    )

    total_revenue = (
        float(sales["total_amount"].sum())
        if not sales.empty else 0
    )

    total_transactions = len(sales)

    low_stock = (
        int((products["quantity"] <= 5).sum())
        if not products.empty else 0
    )

    # KPI CARDS

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Products", total_products)
    col2.metric("Available Stock", total_stock)
    col3.metric("Total Revenue", f"₹{total_revenue:,.2f}")
    col4.metric("Sales Transactions", total_transactions)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("📦 Product Inventory")

        if not products.empty:
            st.dataframe(
                products,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No products added yet.")

    with right:
        st.subheader("⚠️ Low Stock Alerts")

        if not products.empty:
            alerts = products[
                products["quantity"] <= 5
            ][["name", "quantity"]]

            if not alerts.empty:
                st.dataframe(
                    alerts,
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.success("All products have sufficient stock.")
        else:
            st.info("Add products to monitor stock.")

    st.divider()

    st.subheader("📈 Sales Overview")

    if not sales.empty:
        chart_data = (
            sales.groupby("product_name")["total_amount"]
            .sum()
            .sort_values(ascending=False)
        )

        st.bar_chart(chart_data)
    else:
        st.info("Sales data will appear here after transactions.")


# --------------------------------
# PRODUCT MANAGEMENT
# --------------------------------

elif page == "Product Management":

    st.title("📦 Product Management")

    tab1, tab2, tab3 = st.tabs(
        ["Add Product", "Update Product", "Delete Product"]
    )

    # ADD PRODUCT

    with tab1:

        st.subheader("Add New Product")

        with st.form("add_product_form"):

            name = st.text_input("Product Name")
            price = st.number_input(
                "Product Price (₹)",
                min_value=0.01,
                value=100.0
            )

            quantity = st.number_input(
                "Product Quantity",
                min_value=0,
                step=1
            )

            submitted = st.form_submit_button(
                "Add Product",
                use_container_width=True
            )

            if submitted:

                if not name.strip():
                    st.error("Product name cannot be empty.")

                else:
                    add_product(name.strip(), price, quantity)
                    st.success("Product added successfully!")
                    st.rerun()

    # UPDATE PRODUCT

    with tab2:

        st.subheader("Update Product Details")

        products = get_products()

        if not products.empty:

            product_ids = products["id"].tolist()

            selected_id = st.selectbox(
                "Select Product",
                product_ids,
                format_func=lambda x: (
                    f"{products.loc[products['id'] == x, 'name'].iloc[0]} "
                    f"(ID: {x})"
                )
            )

            selected = products[
                products["id"] == selected_id
            ].iloc[0]

            with st.form("update_product_form"):

                new_price = st.number_input(
                    "New Price (₹)",
                    min_value=0.01,
                    value=float(selected["price"])
                )

                new_quantity = st.number_input(
                    "New Quantity",
                    min_value=0,
                    value=int(selected["quantity"])
                )

                submitted = st.form_submit_button(
                    "Update Product",
                    use_container_width=True
                )

                if submitted:
                    update_product(
                        selected_id,
                        new_price,
                        new_quantity
                    )

                    st.success("Product updated successfully!")
                    st.rerun()

        else:
            st.info("No products available to update.")

    # DELETE PRODUCT

    with tab3:

        st.subheader("Delete Product")

        products = get_products()

        if not products.empty:

            product_ids = products["id"].tolist()

            delete_id = st.selectbox(
                "Select Product to Delete",
                product_ids,
                format_func=lambda x: (
                    f"{products.loc[products['id'] == x, 'name'].iloc[0]} "
                    f"(ID: {x})"
                )
            )

            if st.button("Delete Selected Product", type="primary"):

                delete_product(delete_id)

                st.success("Product deleted successfully!")
                st.rerun()

        else:
            st.info("No products available to delete.")


# --------------------------------
# SALES MANAGEMENT
# --------------------------------

elif page == "Sales Management":

    st.title("🛒 Sales Management")

    products = get_products()

    if products.empty:

        st.warning("Please add products before recording sales.")

    else:

        st.subheader("Record a New Sale")

        available_products = products[
            products["quantity"] > 0
        ]

        if available_products.empty:

            st.warning("No products are currently in stock.")

        else:

            product_ids = available_products["id"].tolist()

            selected_id = st.selectbox(
                "Select Product",
                product_ids,
                format_func=lambda x: (
                    f"{available_products.loc[available_products['id'] == x, 'name'].iloc[0]} "
                    f"(Stock: {int(available_products.loc[available_products['id'] == x, 'quantity'].iloc[0])})"
                )
            )

            selected = available_products[
                available_products["id"] == selected_id
            ].iloc[0]

            st.write(f"Product Price: ₹{selected['price']:,.2f}")
            st.write(f"Available Stock: {int(selected['quantity'])}")

            sale_quantity = st.number_input(
                "Quantity Sold",
                min_value=1,
                max_value=int(selected["quantity"]),
                value=1,
                step=1
            )

            st.metric(
                "Total Sale Amount",
                f"₹{selected['price'] * sale_quantity:,.2f}"
            )

            if st.button("Complete Sale", type="primary"):

                success, message = record_sale(
                    selected_id,
                    sale_quantity
                )

                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    st.divider()

    st.subheader("Recent Sales")

    sales = get_sales()

    if not sales.empty:

        sales = sales.sort_values(
            "id",
            ascending=False
        )

        st.dataframe(
            sales,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No sales transactions recorded yet.")


# --------------------------------
# SALES REPORTS
# --------------------------------

elif page == "Sales Reports":

    st.title("📈 Sales Reports")

    sales = get_sales()
    products = get_products()

    total_revenue = (
        float(sales["total_amount"].sum())
        if not sales.empty else 0
    )

    total_quantity = (
        int(sales["quantity"].sum())
        if not sales.empty else 0
    )

    col1, col2 = st.columns(2)

    col1.metric("Total Revenue", f"₹{total_revenue:,.2f}")
    col2.metric("Total Items Sold", total_quantity)

    st.divider()

    st.subheader("Product-wise Sales")

    if not sales.empty:

        report = (
            sales.groupby("product_name")
            .agg(
                Total_Quantity=("quantity", "sum"),
                Total_Revenue=("total_amount", "sum")
            )
            .reset_index()
        )

        st.dataframe(
            report,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Revenue by Product")

        chart = report.set_index("product_name")[
            "Total_Revenue"
        ]

        st.bar_chart(chart)

    else:
        st.info("No sales records available.")

    st.divider()

    st.subheader("Export Inventory Report")

    if not products.empty:

        csv_data = products.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Inventory CSV",
            data=csv_data,
            file_name="inventory_report.csv",
            mime="text/csv"
        )

    else:
        st.info("No inventory data available to export.")
