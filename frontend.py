import streamlit as st
import pandas as pd
from backend_fin import (
    create_product, get_all_products, update_stock, create_order,
    create_shipment, update_shipment_status, get_dashboard_insights,
    get_stock_levels, get_low_stock_alerts, get_shipment_history,
    get_order_history
)

st.set_page_config(page_title="Supply Chain Dashboard", layout="wide")
st.title("📦 Supply Chain Operations Dashboard")

# --- Helper function for displaying messages ---
def show_status(success, message):
    if success:
        st.success(message)
    else:
        st.error(f"Failed: {message}")

# --- Navigation Bar ---
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Dashboard", "Inventory Management", "Orders & Shipments"])

# --- Dashboard Section ---
if page == "Dashboard":
    st.header("📊 Real-time Business Insights")

    insights = get_dashboard_insights()
    if insights:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Products", insights['total_products'])
            st.metric("Avg. Order Value", f"${insights['avg_order_value']:.2f}")
        with col2:
            st.metric("Total Orders", insights['total_orders'])
            st.metric("Min. Order Value", f"${insights['min_order_value']:.2f}")
        with col3:
            st.metric("Total Revenue", f"${insights['total_revenue']:.2f}")
            st.metric("Max. Order Value", f"${insights['max_order_value']:.2f}")
    
    st.subheader("Low Stock Alerts")
    low_stock = get_low_stock_alerts()
    if low_stock:
        df_low_stock = pd.DataFrame(low_stock, columns=["Product", "SKU", "Stock"])
        st.warning(f"⚠️ **{len(df_low_stock)} items are running low on stock!**")
        st.dataframe(df_low_stock, use_container_width=True, hide_index=True)
    else:
        st.info("✅ All products are well-stocked.")

    st.subheader("Current Inventory Stock Levels")
    stock_levels = get_stock_levels()
    if stock_levels:
        df_stock = pd.DataFrame(stock_levels, columns=["Product", "SKU", "Stock"])
        st.dataframe(df_stock, use_container_width=True, hide_index=True)
    else:
        st.info("No products in the inventory.")

# --- Inventory Management Section ---
elif page == "Inventory Management":
    st.header("📦 Inventory Management")
    
    with st.expander("Add New Product"):
        with st.form("new_product_form"):
            product_name = st.text_input("Product Name")
            sku = st.text_input("SKU")
            initial_stock = st.number_input("Initial Stock Quantity", min_value=0, step=1)
            submitted = st.form_submit_button("Add Product")
            if submitted:
                product_id = create_product(product_name, sku, initial_stock)
                if product_id:
                    show_status(True, f"Product '{product_name}' added with ID: {product_id}")
                else:
                    show_status(False, "Could not add product.")

    with st.expander("Update Existing Stock"):
        products = get_all_products()
        if products:
            product_options = {f"{p[1]} ({p[2]}) - Current Stock: {p[3]}": p[2] for p in products}
            selected_sku = st.selectbox("Select Product to Update", list(product_options.keys()))
            sku_to_update = product_options.get(selected_sku)

            stock_change = st.number_input("Stock Change (Use a negative number for shipments)", step=1)
            if st.button("Update Stock"):
                success = update_stock(sku_to_update, stock_change)
                if success:
                    show_status(True, f"Stock updated for SKU: {sku_to_update}.")
                else:
                    show_status(False, "Stock update failed. Check if stock goes below zero.")

# --- Orders & Shipments Section ---
elif page == "Orders & Shipments":
    st.header("🚚 Orders & Shipments")

    tab1, tab2, tab3 = st.tabs(["New Order", "Shipment History", "Order History"])

    with tab1:
        st.subheader("Create a New Order")
        # Simplified order creation for demonstration
        customer_name = st.text_input("Customer Name")
        customer_email = st.text_input("Customer Email")
        products = get_all_products()
        
        selected_items = []
        if products:
            st.info("Please manually enter product details for now.")
            # This would be a more complex multi-select in a real app
            # For this example, you can pre-fill based on known products
            
            # Placeholder for a real-world multi-item order form
            st.write("Enter product details for the order:")
            product_id = st.number_input("Product ID", min_value=1, step=1)
            quantity = st.number_input("Quantity", min_value=1, step=1)
            price = st.number_input("Price", min_value=0.01, step=0.01)

            if st.button("Submit Order"):
                items = [(product_id, quantity, price)]
                order_id = create_order(customer_name, customer_email, items)
                if order_id:
                    show_status(True, f"Order created successfully with ID: {order_id}")
                else:
                    show_status(False, "Failed to create order.")
        else:
            st.info("No products available to create an order.")

    with tab2:
        st.subheader("Shipment History")
        shipment_history = get_shipment_history()
        if shipment_history:
            df_shipments = pd.DataFrame(shipment_history, columns=["Shipment ID", "Order ID", "Customer Name", "Date", "Carrier", "Tracking No.", "Status"])
            st.dataframe(df_shipments, use_container_width=True, hide_index=True)
            
            st.subheader("Update Shipment Status")
            shipment_ids = [s[0] for s in shipment_history]
            selected_shipment_id = st.selectbox("Select Shipment to Update", shipment_ids)
            new_status = st.selectbox("New Status", ["In Transit", "Delivered", "Canceled"])
            if st.button("Update Status"):
                success = update_shipment_status(selected_shipment_id, new_status)
                if success:
                    show_status(True, f"Shipment {selected_shipment_id} status updated to '{new_status}'.")
                else:
                    show_status(False, "Failed to update shipment status.")
        else:
            st.info("No shipment history available.")

    with tab3:
        st.subheader("Order History")
        order_history = get_order_history()
        if order_history:
            df_orders = pd.DataFrame(order_history, columns=["Order ID", "Customer", "Date", "Product", "Quantity", "Price"])
            st.dataframe(df_orders, use_container_width=True, hide_index=True)
        else:
            st.info("No order history available.")