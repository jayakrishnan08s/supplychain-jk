import psycopg2
from psycopg2 import sql
import datetime

def connect_db():
    """Connect to the PostgreSQL database."""
    conn = None
    try:
        conn = psycopg2.connect(
            dbname="db_supplychain",
            user="postgres",
            password="jksql",
            host="localhost"
        )
        return conn
    except psycopg2.Error as e:
        print(f"Error connecting to database: {e}")
        return None

# --- CRUD Functions for Products (Inventory Management) ---
def create_product(product_name, sku, initial_stock):
    """Create: Add a new product to inventory."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO products (product_name, sku, stock_quantity) VALUES (%s, %s, %s) RETURNING product_id;",
                    (product_name, sku, initial_stock)
                )
                product_id = cur.fetchone()[0]
            conn.commit()
            return product_id
        except psycopg2.Error as e:
            print(f"Error creating product: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()
    return None

def get_all_products():
    """Read: Retrieve all products from inventory."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT product_id, product_name, sku, stock_quantity FROM products ORDER BY product_name;")
                products = cur.fetchall()
                return products
        except psycopg2.Error as e:
            print(f"Error fetching products: {e}")
        finally:
            conn.close()
    return None

def update_stock(sku, quantity_change):
    """Update: Adjust stock level for a product."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT stock_quantity FROM products WHERE sku = %s;", (sku,))
                current_stock = cur.fetchone()
                if current_stock is None:
                    return False
                new_stock = current_stock[0] + quantity_change
                if new_stock < 0:
                    print("Error: Stock level cannot be negative.")
                    return False
                cur.execute(
                    "UPDATE products SET stock_quantity = %s WHERE sku = %s;",
                    (new_stock, sku)
                )
            conn.commit()
            return True
        except psycopg2.Error as e:
            print(f"Error updating stock: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    return False

# --- CRUD Functions for Orders & Shipments ---
def create_order(customer_name, customer_email, items):
    """Create: Record a new order with multiple items."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO orders (customer_name, customer_email) VALUES (%s, %s) RETURNING order_id;",
                    (customer_name, customer_email)
                )
                order_id = cur.fetchone()[0]
                
                for item in items:
                    product_id, quantity, price = item
                    cur.execute(
                        "INSERT INTO order_items (order_id, product_id, quantity, price_at_sale) VALUES (%s, %s, %s, %s);",
                        (order_id, product_id, quantity, price)
                    )
                
                conn.commit()
                return order_id
        except psycopg2.Error as e:
            print(f"Error creating order: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()
    return None

def get_all_orders():
    """Read: Retrieve all orders."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT order_id, customer_name, order_date, order_status FROM orders ORDER BY order_date DESC;")
                orders = cur.fetchall()
                return orders
        except psycopg2.Error as e:
            print(f"Error fetching orders: {e}")
        finally:
            conn.close()
    return None

def create_shipment(order_id, carrier, tracking_number):
    """Create: Create a new shipment for an order."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO shipments (order_id, carrier, tracking_number) VALUES (%s, %s, %s) RETURNING shipment_id;",
                    (order_id, carrier, tracking_number)
                )
                shipment_id = cur.fetchone()[0]
                cur.execute(
                    "UPDATE orders SET order_status = 'Shipped' WHERE order_id = %s;",
                    (order_id,)
                )
            conn.commit()
            return shipment_id
        except psycopg2.Error as e:
            print(f"Error creating shipment: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()
    return None

def update_shipment_status(shipment_id, new_status):
    """Update: Change the status of a shipment."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE shipments SET shipment_status = %s WHERE shipment_id = %s;",
                    (new_status, shipment_id)
                )
                cur.execute(
                    "UPDATE orders SET order_status = %s WHERE order_id = (SELECT order_id FROM shipments WHERE shipment_id = %s);",
                    (new_status, shipment_id)
                )
            conn.commit()
            return True
        except psycopg2.Error as e:
            print(f"Error updating shipment status: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    return False

# --- Business Insights Functions ---
def get_dashboard_insights():
    """Read: Get key business insights for the dashboard."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                # Total Products (COUNT)
                cur.execute("SELECT COUNT(*) FROM products;")
                total_products = cur.fetchone()[0]

                # Total Orders (COUNT)
                cur.execute("SELECT COUNT(*) FROM orders;")
                total_orders = cur.fetchone()[0]

                # Total Revenue (SUM)
                cur.execute("SELECT SUM(price_at_sale) FROM order_items;")
                total_revenue = cur.fetchone()[0]

                # Average Order Value (AVG)
                cur.execute("""
                    SELECT AVG(total_price) FROM (
                        SELECT SUM(price_at_sale) as total_price
                        FROM order_items
                        GROUP BY order_id
                    ) as subquery;
                """)
                avg_order_value = cur.fetchone()[0]

                # Max Order Value (MAX)
                cur.execute("""
                    SELECT MAX(total_price) FROM (
                        SELECT SUM(price_at_sale) as total_price
                        FROM order_items
                        GROUP BY order_id
                    ) as subquery;
                """)
                max_order_value = cur.fetchone()[0]

                # Min Order Value (MIN)
                cur.execute("""
                    SELECT MIN(total_price) FROM (
                        SELECT SUM(price_at_sale) as total_price
                        FROM order_items
                        GROUP BY order_id
                    ) as subquery;
                """)
                min_order_value = cur.fetchone()[0]
                
                return {
                    "total_products": total_products,
                    "total_orders": total_orders,
                    "total_revenue": total_revenue if total_revenue else 0,
                    "avg_order_value": avg_order_value if avg_order_value else 0,
                    "max_order_value": max_order_value if max_order_value else 0,
                    "min_order_value": min_order_value if min_order_value else 0
                }
        except psycopg2.Error as e:
            print(f"Error fetching insights: {e}")
            return None
        finally:
            conn.close()
    return None

def get_stock_levels():
    """Read: Get real-time stock levels for the dashboard."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT product_name, sku, stock_quantity FROM products ORDER BY stock_quantity ASC;")
                stock_levels = cur.fetchall()
                return stock_levels
        except psycopg2.Error as e:
            print(f"Error fetching stock levels: {e}")
        finally:
            conn.close()
    return None

def get_low_stock_alerts(threshold=10):
    """Read: Get products with stock below a specified threshold."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT product_name, sku, stock_quantity FROM products WHERE stock_quantity < %s ORDER BY stock_quantity ASC;", (threshold,))
                low_stock_items = cur.fetchall()
                return low_stock_items
        except psycopg2.Error as e:
            print(f"Error fetching low stock alerts: {e}")
        finally:
            conn.close()
    return None
    
def get_shipment_history():
    """Read: Get detailed shipment history."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        s.shipment_id,
                        o.order_id,
                        o.customer_name,
                        s.shipment_date,
                        s.carrier,
                        s.tracking_number,
                        s.shipment_status
                    FROM shipments s
                    JOIN orders o ON s.order_id = o.order_id
                    ORDER BY s.shipment_date DESC;
                """)
                shipment_history = cur.fetchall()
                return shipment_history
        except psycopg2.Error as e:
            print(f"Error fetching shipment history: {e}")
        finally:
            conn.close()
    return None

def get_order_history():
    """Read: Get detailed order history."""
    conn = connect_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        o.order_id,
                        o.customer_name,
                        o.order_date,
                        p.product_name,
                        oi.quantity,
                        oi.price_at_sale
                    FROM orders o
                    JOIN order_items oi ON o.order_id = oi.order_id
                    JOIN products p ON oi.product_id = p.product_id
                    ORDER BY o.order_date DESC;
                """)
                order_history = cur.fetchall()
                return order_history
        except psycopg2.Error as e:
            print(f"Error fetching order history: {e}")
        finally:
            conn.close()
    return None