"""
Tanara E-Commerce Analytics Dashboard
=====================================
A comprehensive Streamlit dashboard for analyzing your Wix store data.
Includes orders, products, customers, and inventory analytics.

Features:
- Real-time data fetching from Wix API
- Auto-refresh every hour (configurable)
- Manual refresh button
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import json
from datetime import datetime, timedelta
from collections import Counter
import re
import time

# ===== PAGE CONFIG =====
st.set_page_config(
    page_title="Tanara Analytics Dashboard",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ===== AUTO-REFRESH CONFIGURATION =====
# Auto-refresh interval in seconds (3600 = 1 hour)
AUTO_REFRESH_INTERVAL = 3600  # 1 hour

# Initialize session state for tracking refresh
if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = datetime.now()
if "data_loaded" not in st.session_state:
    st.session_state.data_loaded = False
if "refresh_count" not in st.session_state:
    st.session_state.refresh_count = 0

# ===== CUSTOM CSS =====
# Clean, modern theme with better readability - Slate & Teal
st.markdown("""
<style>
    /* Main theme - Clean slate with teal accents */
    :root {
        --primary: #0EA5E9;
        --primary-light: #38BDF8;
        --accent: #14B8A6;
        --success: #22C55E;
        --warning: #F59E0B;
        --danger: #EF4444;
        --bg-dark: #0F172A;
        --bg-card: #1E293B;
        --text-primary: #F1F5F9;
        --text-secondary: #94A3B8;
        --border: #334155;
    }
    
    .main {
        background: #0F172A;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1E293B 0%, #0F172A 100%);
        border-right: 1px solid #334155;
    }
    
    [data-testid="stSidebar"] .stMarkdown h1 {
        color: #F1F5F9 !important;
        text-align: center;
        font-family: 'Inter', sans-serif;
    }
    
    /* Metric cards */
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
    }
    
    [data-testid="stMetric"] label {
        color: #94A3B8 !important;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        font-size: 0.8rem !important;
    }
    
    [data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #F1F5F9 !important;
        font-size: 1.8rem !important;
        font-weight: 600;
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #F1F5F9 !important;
        font-family: 'Inter', sans-serif;
    }
    
    h1 {
        text-align: center;
        padding: 20px 0;
        border-bottom: 1px solid #334155;
        margin-bottom: 30px !important;
    }
    
    /* Section headers */
    .section-header {
        background: linear-gradient(90deg, rgba(14, 165, 233, 0.1) 0%, transparent 100%);
        padding: 10px 20px;
        border-left: 3px solid #0EA5E9;
        margin: 20px 0;
        border-radius: 0 8px 8px 0;
    }
    
    /* Dataframes */
    [data-testid="stDataFrame"] {
        border: 1px solid #334155;
        border-radius: 8px;
        overflow: hidden;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #1E293B;
        padding: 10px;
        border-radius: 10px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: #0F172A;
        border: 1px solid #334155;
        border-radius: 8px;
        color: #94A3B8;
        padding: 10px 24px;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #0EA5E9 0%, #0284C7 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
    }
    
    /* Alert boxes */
    .stAlert {
        border-radius: 10px;
        border: 1px solid #334155;
    }
    
    /* Progress bars */
    .stProgress > div > div {
        background: linear-gradient(90deg, #0EA5E9, #14B8A6);
    }
    
    /* Custom info boxes */
    .info-box {
        background: #1E293B;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 20px;
        margin: 10px 0;
    }
    
    .insight-card {
        background: rgba(14, 165, 233, 0.05);
        border-left: 3px solid #0EA5E9;
        padding: 15px 20px;
        margin: 10px 0;
        border-radius: 0 8px 8px 0;
    }
    
    /* Reorder suggestion card */
    .reorder-card {
        background: linear-gradient(135deg, rgba(20, 184, 166, 0.1) 0%, #1E293B 100%);
        border: 1px solid #14B8A6;
        border-radius: 12px;
        padding: 20px;
        margin: 10px 0;
    }
    
    .reorder-item {
        background: #0F172A;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 8px 0;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Custom scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    ::-webkit-scrollbar-track {
        background: #0F172A;
    }
    ::-webkit-scrollbar-thumb {
        background: #334155;
        border-radius: 4px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #475569;
    }
    
    /* Better text readability */
    p, span, div {
        color: #E2E8F0;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #0EA5E9 0%, #0284C7 100%);
        color: white;
        border: none;
        border-radius: 8px;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #38BDF8 0%, #0EA5E9 100%);
    }
</style>
""", unsafe_allow_html=True)

# ===== COLOR PALETTE FOR CHARTS =====
# Clean, professional colors that are easy to read
CHART_COLORS = ["#0EA5E9", "#14B8A6", "#8B5CF6", "#F59E0B", "#EF4444", "#22C55E", "#EC4899", "#6366F1"]
CHART_COLORS_GRADIENT = ["#0F172A", "#0EA5E9", "#38BDF8"]

# ===== WIX API CONFIGURATION =====
# Try to load from Streamlit secrets first (for Streamlit Cloud deployment)
# Falls back to hardcoded values for local development
def get_api_credentials():
    """Get API credentials from secrets or fallback to defaults"""
    try:
        if hasattr(st, 'secrets') and 'wix' in st.secrets:
            return {
                "api_key": st.secrets["wix"]["api_key"],
                "account_id": st.secrets["wix"]["account_id"],
                "site_id": st.secrets["wix"]["site_id"]
            }
    except Exception:
        pass
    
    # Fallback to hardcoded values (for local development)
    return {
        "api_key": "IST.eyJraWQiOiJQb3pIX2FDMiIsImFsZyI6IlJTMjU2In0.eyJkYXRhIjoie1wiaWRcIjpcImU2YTE1MDg2LTYwYjUtNDdkYy04ZGFjLTI2NGE4MzYyYzAyMlwiLFwiaWRlbnRpdHlcIjp7XCJ0eXBlXCI6XCJhcHBsaWNhdGlvblwiLFwiaWRcIjpcIjNhY2MzZDllLWEwMWItNDUyNy1hZTRlLWQyMDY2NGFjYWFmNVwifSxcInRlbmFudFwiOntcInR5cGVcIjpcImFjY291bnRcIixcImlkXCI6XCI3MzlmMzYzMy00ZTBlLTRlOWQtODIzNi02Zjk3YTdlZjAyNDhcIn19IiwiaWF0IjoxNzY4MTM2MDY4fQ.GCgb6etk9Atq1twRVprkT2AeY2roc-54m7y7fOkMHuxI2LdwunCWT8koHoe7rnEbgH9lkLsXFn_wo0oKdLnRkbtTVuXxq9BJS-JIluxiGCwBoDN6PjtwuQY4Tu6n2Ptyr3SFYaCSU2jWPOnIeXWdlqp9cYaFF4dzfQ6GQAaQw2JoIyVJF-d7cRl4Yq1MquRqGEE1VHI3HCbuKXVTVi8eypOD3_L1AwQoEZSqmUPHiCch0iEPA1JVzUiqxhoyYYkqNxROeJQX07b7cotjlTKCqIIGJ7sSvonXesSGGRieIGSvSmY6dVtmYNqJFD6oFmScmsrKbiF37xEhXeOESv2b2w",
        "account_id": "739f3633-4e0e-4e9d-8236-6f97a7ef0248",
        "site_id": "edebf3dc-30df-485d-9c32-c56277977d6d"
    }

# Load credentials
_creds = get_api_credentials()
API_KEY = _creds["api_key"]
ACCOUNT_ID = _creds["account_id"]
SITE_ID = _creds["site_id"]
BASE_URL = "https://www.wixapis.com"

def get_headers():
    return {
        "Authorization": API_KEY,
        "wix-site-id": SITE_ID,
        "Content-Type": "application/json"
    }

# ===== DATA FETCHING FUNCTIONS =====
@st.cache_data(ttl=300)  # Cache for 5 minutes
def fetch_orders():
    """Fetch all orders from Wix"""
    all_orders = []
    url = f"{BASE_URL}/ecom/v1/orders/query"
    
    payload = {"query": {"paging": {"limit": 100}}}
    
    try:
        response = requests.post(url, headers=get_headers(), json=payload)
        if response.status_code == 200:
            all_orders = response.json().get("orders", [])
    except Exception as e:
        st.error(f"Error fetching orders: {e}")
    
    return all_orders

@st.cache_data(ttl=300)
def fetch_products():
    """Fetch all products from Wix"""
    all_products = []
    offset = 0
    
    while True:
        url = f"{BASE_URL}/stores/v1/products/query"
        payload = {"query": {"paging": {"limit": 100, "offset": offset}}}
        
        try:
            response = requests.post(url, headers=get_headers(), json=payload)
            if response.status_code == 200:
                products = response.json().get("products", [])
                all_products.extend(products)
                if len(products) < 100:
                    break
                offset += 100
            else:
                break
        except:
            break
    
    return all_products

@st.cache_data(ttl=300)
def fetch_contacts():
    """Fetch all contacts from Wix"""
    all_contacts = []
    url = f"{BASE_URL}/contacts/v4/contacts"
    
    try:
        response = requests.get(url, headers=get_headers(), params={"paging.limit": 100})
        if response.status_code == 200:
            all_contacts = response.json().get("contacts", [])
    except:
        pass
    
    return all_contacts

@st.cache_data(ttl=300)
def fetch_inventory():
    """Fetch inventory data"""
    url = f"{BASE_URL}/stores/v2/inventoryItems/query"
    payload = {"query": {"paging": {"limit": 100}}}
    
    try:
        response = requests.post(url, headers=get_headers(), json=payload)
        if response.status_code == 200:
            return response.json().get("inventoryItems", [])
    except:
        pass
    
    return []

# ===== DATA PROCESSING FUNCTIONS =====
def process_orders(orders):
    """Process raw orders into a DataFrame"""
    rows = []
    for order in orders:
        buyer_info = order.get("buyerInfo", {})
        pricing = order.get("priceSummary", {})
        line_items = order.get("lineItems", [])
        shipping = order.get("shippingInfo", {}).get("shippingDestination", {}).get("address", {})
        
        # Extract product names and calculate item-level details
        item_names = []
        item_categories = []
        for item in line_items:
            name = item.get("productName", {}).get("original", "Unknown")
            item_names.append(name)
            # Extract category from product name
            if "ring" in name.lower():
                item_categories.append("Rings")
            elif "earring" in name.lower() or "stud" in name.lower() or "hoop" in name.lower():
                item_categories.append("Earrings")
            elif "necklace" in name.lower() or "pendant" in name.lower() or "chain" in name.lower():
                item_categories.append("Necklaces")
            elif "bracelet" in name.lower():
                item_categories.append("Bracelets")
            else:
                item_categories.append("Other")
        
        created_date = order.get("createdDate", "")
        if created_date:
            try:
                dt = datetime.fromisoformat(created_date.replace("Z", "+00:00"))
                date_only = dt.date()
                month_year = dt.strftime("%Y-%m")
                day_of_week = dt.strftime("%A")
                hour = dt.hour
            except:
                date_only = None
                month_year = ""
                day_of_week = ""
                hour = 0
        else:
            date_only = None
            month_year = ""
            day_of_week = ""
            hour = 0
        
        rows.append({
            "order_number": order.get("number"),
            "order_id": order.get("id"),
            "created_date": created_date,
            "date": date_only,
            "month_year": month_year,
            "day_of_week": day_of_week,
            "hour": hour,
            "status": order.get("status"),
            "payment_status": order.get("paymentStatus"),
            "fulfillment_status": order.get("fulfillmentStatus"),
            "buyer_email": buyer_info.get("email", ""),
            "buyer_name": f"{buyer_info.get('firstName', '')} {buyer_info.get('lastName', '')}".strip(),
            "buyer_phone": buyer_info.get("phone", ""),
            "shipping_city": shipping.get("city", ""),
            "shipping_state": shipping.get("subdivision", ""),
            "shipping_country": shipping.get("country", "IN"),
            "subtotal": float(pricing.get("subtotal", {}).get("amount", 0)),
            "shipping_cost": float(pricing.get("shipping", {}).get("amount", 0)),
            "discount": float(pricing.get("discount", {}).get("amount", 0)),
            "total": float(pricing.get("total", {}).get("amount", 0)),
            "items_count": len(line_items),
            "items": ", ".join(item_names),
            "categories": item_categories,
            "item_names_list": item_names
        })
    
    return pd.DataFrame(rows)

def process_products(products):
    """Process raw products into a DataFrame"""
    rows = []
    for product in products:
        price_data = product.get("priceData", {})
        stock_data = product.get("stock", {})
        name = product.get("name", "")
        
        # Categorize product
        if "ring" in name.lower():
            category = "Rings"
        elif "earring" in name.lower() or "stud" in name.lower() or "hoop" in name.lower():
            category = "Earrings"
        elif "necklace" in name.lower() or "pendant" in name.lower() or "chain" in name.lower():
            category = "Necklaces"
        elif "bracelet" in name.lower():
            category = "Bracelets"
        else:
            category = "Other"
        
        # Extract material/features
        features = []
        if "anti tarnish" in name.lower() or "anti-tarnish" in name.lower():
            features.append("Anti-Tarnish")
        if "waterproof" in name.lower() or "water proof" in name.lower():
            features.append("Waterproof")
        if "gold" in name.lower():
            features.append("Gold-Plated")
        if "stainless steel" in name.lower():
            features.append("Stainless Steel")
        if "zircon" in name.lower() or "zirconia" in name.lower():
            features.append("Zirconia")
        if "pearl" in name.lower():
            features.append("Pearl")
        
        price = float(price_data.get("price", 0))
        discounted = float(price_data.get("discountedPrice", 0))
        discount_pct = ((price - discounted) / price * 100) if price > 0 else 0
        
        rows.append({
            "product_id": product.get("id"),
            "name": name,
            "slug": product.get("slug", ""),
            "category": category,
            "features": features,
            "features_str": ", ".join(features) if features else "Standard",
            "visible": product.get("visible", False),
            "price": price,
            "discounted_price": discounted,
            "discount_percent": round(discount_pct, 1),
            "currency": price_data.get("currency", "INR"),
            "in_stock": stock_data.get("inStock", False),
            "quantity": stock_data.get("quantity", 0),
            "track_inventory": stock_data.get("trackInventory", False),
            "inventory_status": stock_data.get("inventoryStatus", ""),
            "created_date": product.get("createdDate", ""),
            "updated_date": product.get("lastUpdated", "")
        })
    
    return pd.DataFrame(rows)

def process_contacts(contacts):
    """Process raw contacts into a DataFrame"""
    rows = []
    for contact in contacts:
        info = contact.get("info", {})
        name = info.get("name", {})
        emails = info.get("emails", {}).get("items", [])
        phones = info.get("phones", {}).get("items", [])
        addresses = info.get("addresses", {}).get("items", [])
        
        email = emails[0].get("email", "") if emails else ""
        phone = phones[0].get("phone", "") if phones else ""
        
        city = ""
        state = ""
        country = ""
        if addresses:
            addr = addresses[0].get("address", {})
            city = addr.get("city", "")
            state = addr.get("subdivision", "")
            country = addr.get("country", "IN")
        
        rows.append({
            "contact_id": contact.get("id"),
            "first_name": name.get("first", ""),
            "last_name": name.get("last", ""),
            "full_name": f"{name.get('first', '')} {name.get('last', '')}".strip(),
            "email": email,
            "phone": phone,
            "city": city,
            "state": state,
            "country": country,
            "created_date": contact.get("createdDate", ""),
            "source": contact.get("source", {}).get("sourceType", "")
        })
    
    return pd.DataFrame(rows)

# ===== ANALYTICS FUNCTIONS =====
def get_best_selling_products(orders_df):
    """Analyze which products are selling the most"""
    all_items = []
    for items in orders_df["item_names_list"]:
        all_items.extend(items)
    
    item_counts = Counter(all_items)
    return pd.DataFrame(item_counts.most_common(20), columns=["Product", "Times Sold"])

def get_category_sales(orders_df):
    """Analyze sales by category"""
    all_categories = []
    for cats in orders_df["categories"]:
        all_categories.extend(cats)
    
    cat_counts = Counter(all_categories)
    return pd.DataFrame(cat_counts.items(), columns=["Category", "Units Sold"])

def get_sales_by_time(orders_df):
    """Analyze sales patterns by time"""
    if orders_df.empty:
        return pd.DataFrame()
    
    # Daily sales
    daily = orders_df.groupby("date").agg({
        "total": "sum",
        "order_number": "count"
    }).reset_index()
    daily.columns = ["Date", "Revenue", "Orders"]
    
    return daily

# ===== SIDEBAR =====
with st.sidebar:
    st.markdown("# 💎 TANARA")
    st.markdown("### Analytics Dashboard")
    st.markdown("---")
    
    # Navigation
    page = st.radio(
        "📍 Navigation",
        ["🏠 Overview", "📦 Orders Analysis", "🛍️ Product Insights", 
         "👥 Customer Analytics", "📊 Inventory Management", "💰 Price & Buyer Behavior"],
        index=0
    )
    
    st.markdown("---")
    
    # ===== DATA REFRESH SECTION =====
    st.markdown("### 🔄 Data Refresh")
    
    # Check if auto-refresh is due (every hour)
    time_since_refresh = (datetime.now() - st.session_state.last_refresh).total_seconds()
    auto_refresh_due = time_since_refresh >= AUTO_REFRESH_INTERVAL
    
    # Show last refresh time
    st.markdown(f"""
    <div style="background: rgba(212, 175, 55, 0.1); padding: 10px; border-radius: 8px; margin-bottom: 10px;">
        <small style="color: #888;">Last Refresh:</small><br>
        <strong style="color: #0EA5E9;">{st.session_state.last_refresh.strftime('%Y-%m-%d %H:%M:%S')}</strong>
    </div>
    """, unsafe_allow_html=True)
    
    # Time until next auto-refresh
    next_refresh_in = max(0, AUTO_REFRESH_INTERVAL - time_since_refresh)
    minutes_left = int(next_refresh_in // 60)
    seconds_left = int(next_refresh_in % 60)
    
    st.markdown(f"""
    <div style="background: rgba(100, 100, 100, 0.1); padding: 8px; border-radius: 8px; margin-bottom: 10px;">
        <small style="color: #888;">Auto-refresh in:</small><br>
        <strong style="color: #F1F5F9;">{minutes_left}m {seconds_left}s</strong>
    </div>
    """, unsafe_allow_html=True)
    
    # Manual Refresh Button
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Refresh Now", use_container_width=True, type="primary"):
            st.cache_data.clear()
            st.session_state.last_refresh = datetime.now()
            st.session_state.refresh_count += 1
            st.rerun()
    
    with col2:
        if st.button("🗑️ Clear Cache", use_container_width=True):
            st.cache_data.clear()
            st.toast("Cache cleared!", icon="✅")
    
    # Auto-refresh indicator
    if auto_refresh_due:
        st.warning("⏰ Auto-refresh due! Click 'Refresh Now'")
    
    # Refresh counter
    st.markdown(f"<small style='color: #666;'>Refresh count: {st.session_state.refresh_count}</small>", 
                unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Settings
    with st.expander("⚙️ Settings"):
        st.markdown("**Auto-Refresh Interval**")
        refresh_options = {
            "15 minutes": 900,
            "30 minutes": 1800,
            "1 hour": 3600,
            "2 hours": 7200,
            "6 hours": 21600
        }
        # Note: This is informational - actual interval is set in code
        st.info(f"Current: {AUTO_REFRESH_INTERVAL // 60} minutes")
        st.markdown("*Modify AUTO_REFRESH_INTERVAL in code to change*")
    
    st.markdown("---")
    st.markdown("##### 🌐 [tanara.co.in](https://www.tanara.co.in/)")
    st.markdown(f"<small style='color: #888;'>Dashboard v1.0</small>", unsafe_allow_html=True)

# ===== AUTO-REFRESH CHECK =====
# Trigger auto-refresh if interval has passed
time_since_refresh = (datetime.now() - st.session_state.last_refresh).total_seconds()
if time_since_refresh >= AUTO_REFRESH_INTERVAL:
    st.cache_data.clear()
    st.session_state.last_refresh = datetime.now()
    st.session_state.refresh_count += 1
    st.rerun()

# ===== LOAD DATA =====
def load_all_data():
    """Load all data from Wix API with progress indicator"""
    progress_bar = st.progress(0, text="Connecting to Wix API...")
    
    progress_bar.progress(10, text="Fetching orders...")
    orders_raw = fetch_orders()
    
    progress_bar.progress(40, text="Fetching products...")
    products_raw = fetch_products()
    
    progress_bar.progress(70, text="Fetching contacts...")
    contacts_raw = fetch_contacts()
    
    progress_bar.progress(90, text="Fetching inventory...")
    inventory_raw = fetch_inventory()
    
    progress_bar.progress(100, text="Data loaded successfully!")
    time.sleep(0.5)
    progress_bar.empty()
    
    return orders_raw, products_raw, contacts_raw, inventory_raw

# Load data with status
with st.spinner("Loading data from Wix..."):
    orders_raw, products_raw, contacts_raw, inventory_raw = load_all_data()
    st.session_state.data_loaded = True
    
    orders_df = process_orders(orders_raw)
    products_df = process_products(products_raw)
    contacts_df = process_contacts(contacts_raw)

# ===== DATA FRESHNESS BANNER =====
data_age_seconds = (datetime.now() - st.session_state.last_refresh).total_seconds()
data_age_minutes = int(data_age_seconds // 60)

if data_age_minutes < 5:
    freshness_color = "#4CAF50"  # Green
    freshness_text = "🟢 Data is fresh"
elif data_age_minutes < 30:
    freshness_color = "#0EA5E9"  # Gold
    freshness_text = f"🟡 Data is {data_age_minutes} minutes old"
else:
    freshness_color = "#FF6B6B"  # Red
    freshness_text = f"🔴 Data is {data_age_minutes} minutes old - Consider refreshing"

st.markdown(f"""
<div style="background: linear-gradient(90deg, rgba(212, 175, 55, 0.1), transparent); 
            padding: 8px 20px; border-radius: 8px; margin-bottom: 20px; 
            display: flex; justify-content: space-between; align-items: center;
            border-left: 3px solid {freshness_color};">
    <span style="color: {freshness_color}; font-weight: 500;">{freshness_text}</span>
    <span style="color: #888; font-size: 0.85rem;">
        📦 {len(orders_df)} orders • 🛍️ {len(products_df)} products • 👥 {len(contacts_df)} customers
    </span>
</div>
""", unsafe_allow_html=True)

# ===== PAGE: OVERVIEW =====
if page == "🏠 Overview":
    st.markdown("# 💎 TANARA Analytics Dashboard")
    
    # Key Metrics Row
    col1, col2, col3, col4, col5 = st.columns(5)
    
    total_revenue = orders_df["total"].sum() if not orders_df.empty else 0
    paid_orders = orders_df[orders_df["payment_status"] == "PAID"] if not orders_df.empty else pd.DataFrame()
    paid_revenue = paid_orders["total"].sum() if not paid_orders.empty else 0
    avg_order_value = orders_df["total"].mean() if not orders_df.empty else 0
    
    with col1:
        st.metric("💰 Total Revenue", f"₹{total_revenue:,.0f}")
    with col2:
        st.metric("✅ Paid Revenue", f"₹{paid_revenue:,.0f}")
    with col3:
        st.metric("📦 Total Orders", len(orders_df))
    with col4:
        st.metric("🛍️ Products", len(products_df))
    with col5:
        st.metric("👥 Customers", len(contacts_df))
    
    st.markdown("---")
    
    # Second row of metrics
    col1, col2, col3, col4 = st.columns(4)
    
    paid_count = len(paid_orders)
    unpaid_count = len(orders_df) - paid_count if not orders_df.empty else 0
    fulfilled_count = len(orders_df[orders_df["fulfillment_status"] == "FULFILLED"]) if not orders_df.empty else 0
    in_stock_count = len(products_df[products_df["in_stock"] == True]) if not products_df.empty else 0
    
    with col1:
        st.metric("💳 Avg Order Value", f"₹{avg_order_value:,.0f}")
    with col2:
        st.metric("⏳ Pending Payment", f"{unpaid_count} orders")
    with col3:
        st.metric("📬 Fulfilled", f"{fulfilled_count} orders")
    with col4:
        st.metric("📦 In Stock", f"{in_stock_count} products")
    
    st.markdown("---")
    
    # Charts Row
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📈 Revenue Trend")
        if not orders_df.empty and orders_df["date"].notna().any():
            daily_sales = orders_df.groupby("date")["total"].sum().reset_index()
            daily_sales.columns = ["Date", "Revenue"]
            daily_sales = daily_sales.sort_values("Date")
            
            fig = px.area(daily_sales, x="Date", y="Revenue",
                         color_discrete_sequence=["#0EA5E9"])
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#F1F5F9",
                xaxis=dict(gridcolor="rgba(212,175,55,0.1)"),
                yaxis=dict(gridcolor="rgba(212,175,55,0.1)")
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No date data available for trend chart")
    
    with col2:
        st.markdown("### 🎯 Order Status")
        if not orders_df.empty:
            status_counts = orders_df["payment_status"].value_counts()
            fig = px.pie(values=status_counts.values, names=status_counts.index,
                        color_discrete_sequence=["#0EA5E9", "#1E293B", "#F1F5F9", "#0284C7"])
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#F1F5F9"
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # Best Sellers
    st.markdown("---")
    st.markdown("### 🏆 Top Selling Products")
    
    if not orders_df.empty:
        best_sellers = get_best_selling_products(orders_df)
        if not best_sellers.empty:
            col1, col2 = st.columns([2, 1])
            
            with col1:
                fig = px.bar(best_sellers.head(10), x="Times Sold", y="Product",
                           orientation="h", color="Times Sold",
                           color_continuous_scale=["#1E293B", "#0EA5E9", "#F1F5F9"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9",
                    yaxis=dict(autorange="reversed"),
                    showlegend=False,
                    coloraxis_showscale=False
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("#### 📊 Top 5 Products")
                for i, row in best_sellers.head(5).iterrows():
                    st.markdown(f"""
                    <div class="insight-card">
                        <strong>{i+1}. {row['Product'][:40]}...</strong><br>
                        <span style="color: #0EA5E9;">Sold {row['Times Sold']} times</span>
                    </div>
                    """, unsafe_allow_html=True)
    
    # Category Distribution
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📦 Sales by Category")
        if not orders_df.empty:
            cat_sales = get_category_sales(orders_df)
            fig = px.pie(cat_sales, values="Units Sold", names="Category",
                        color_discrete_sequence=["#0EA5E9", "#0284C7", "#F1F5F9", "#1E293B", "#14B8A6"])
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#F1F5F9"
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### 📋 Inventory Status")
        if not products_df.empty:
            inventory_status = products_df["inventory_status"].value_counts()
            fig = px.pie(values=inventory_status.values, names=inventory_status.index,
                        color_discrete_sequence=["#0EA5E9", "#FF6B6B", "#4ECDC4"])
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#F1F5F9"
            )
            st.plotly_chart(fig, use_container_width=True)

# ===== PAGE: ORDERS ANALYSIS =====
elif page == "📦 Orders Analysis":
    st.markdown("# 📦 Orders Analysis")
    
    if orders_df.empty:
        st.warning("No orders data available")
    else:
        # Filters
        col1, col2, col3 = st.columns(3)
        with col1:
            payment_filter = st.multiselect("Payment Status", 
                                           orders_df["payment_status"].unique().tolist(),
                                           default=orders_df["payment_status"].unique().tolist())
        with col2:
            fulfillment_filter = st.multiselect("Fulfillment Status",
                                               orders_df["fulfillment_status"].unique().tolist(),
                                               default=orders_df["fulfillment_status"].unique().tolist())
        with col3:
            min_amount = st.number_input("Min Order Value (₹)", value=0, step=100)
        
        # Apply filters
        filtered_df = orders_df[
            (orders_df["payment_status"].isin(payment_filter)) &
            (orders_df["fulfillment_status"].isin(fulfillment_filter)) &
            (orders_df["total"] >= min_amount)
        ]
        
        st.markdown("---")
        
        # Key Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("📦 Filtered Orders", len(filtered_df))
        with col2:
            st.metric("💰 Total Value", f"₹{filtered_df['total'].sum():,.0f}")
        with col3:
            st.metric("💳 Avg Order", f"₹{filtered_df['total'].mean():,.0f}" if len(filtered_df) > 0 else "₹0")
        with col4:
            st.metric("🛍️ Total Items", filtered_df["items_count"].sum())
        
        st.markdown("---")
        
        # Tabs for different views
        tab1, tab2, tab3, tab4 = st.tabs(["📋 All Orders", "📈 Trends", "📊 Analysis", "🎯 Insights"])
        
        with tab1:
            # Orders Table - Show buyer name instead of email
            display_cols = ["order_number", "created_date", "buyer_name", "buyer_email", "payment_status", 
                          "fulfillment_status", "total", "items_count"]
            
            # Create display dataframe with better formatting
            display_df = filtered_df[display_cols].copy()
            display_df["buyer_name"] = display_df["buyer_name"].replace("", "Guest")
            
            st.dataframe(
                display_df.sort_values("order_number", ascending=False),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "order_number": st.column_config.NumberColumn("Order #", format="%d"),
                    "created_date": st.column_config.DatetimeColumn("Date", format="MMM DD, YYYY"),
                    "buyer_name": "Customer Name",
                    "buyer_email": "Email",
                    "payment_status": "Payment",
                    "fulfillment_status": "Fulfillment",
                    "total": st.column_config.NumberColumn("Total", format="₹%.0f"),
                    "items_count": st.column_config.NumberColumn("Items", format="%d")
                }
            )
        
        with tab2:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Daily Orders")
                if filtered_df["date"].notna().any():
                    daily = filtered_df.groupby("date").agg({
                        "order_number": "count",
                        "total": "sum"
                    }).reset_index()
                    daily.columns = ["Date", "Orders", "Revenue"]
                    
                    fig = make_subplots(specs=[[{"secondary_y": True}]])
                    fig.add_trace(
                        go.Bar(x=daily["Date"], y=daily["Orders"], name="Orders",
                              marker_color="#0EA5E9"),
                        secondary_y=False
                    )
                    fig.add_trace(
                        go.Scatter(x=daily["Date"], y=daily["Revenue"], name="Revenue",
                                  line=dict(color="#14B8A6", width=2)),
                        secondary_y=True
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9"
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("### Orders by Day of Week")
                if filtered_df["day_of_week"].notna().any():
                    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                    dow_counts = filtered_df["day_of_week"].value_counts().reindex(dow_order).fillna(0)
                    
                    fig = px.bar(x=dow_counts.index, y=dow_counts.values,
                               color=dow_counts.values,
                               color_continuous_scale=["#1E293B", "#0EA5E9", "#F1F5F9"])
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        showlegend=False,
                        coloraxis_showscale=False,
                        xaxis_title="Day",
                        yaxis_title="Orders"
                    )
                    st.plotly_chart(fig, use_container_width=True)
        
        with tab3:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Order Value Distribution")
                fig = px.histogram(filtered_df, x="total", nbins=20,
                                 color_discrete_sequence=["#0EA5E9"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9",
                    xaxis_title="Order Value (₹)",
                    yaxis_title="Count"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("### Items per Order")
                fig = px.histogram(filtered_df, x="items_count", nbins=10,
                                 color_discrete_sequence=["#0284C7"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9",
                    xaxis_title="Number of Items",
                    yaxis_title="Count"
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with tab4:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 💡 Key Insights")
                
                # Calculate insights
                avg_items = filtered_df["items_count"].mean()
                max_order = filtered_df["total"].max()
                most_common_day = filtered_df["day_of_week"].mode().iloc[0] if len(filtered_df) > 0 and filtered_df["day_of_week"].notna().any() else "N/A"
                
                paid_pct = (len(filtered_df[filtered_df["payment_status"] == "PAID"]) / len(filtered_df) * 100) if len(filtered_df) > 0 else 0
                
                st.markdown(f"""
                <div class="insight-card">
                    <strong>📊 Average Items per Order:</strong> {avg_items:.1f} items
                </div>
                <div class="insight-card">
                    <strong>💰 Highest Order Value:</strong> ₹{max_order:,.0f}
                </div>
                <div class="insight-card">
                    <strong>📅 Most Popular Day:</strong> {most_common_day}
                </div>
                <div class="insight-card">
                    <strong>💳 Payment Conversion:</strong> {paid_pct:.1f}% orders paid
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                st.markdown("### ⚠️ Action Required")
                
                unpaid = filtered_df[filtered_df["payment_status"] != "PAID"]
                unfulfilled = filtered_df[(filtered_df["payment_status"] == "PAID") & 
                                         (filtered_df["fulfillment_status"] != "FULFILLED")]
                
                if len(unpaid) > 0:
                    st.warning(f"💳 **{len(unpaid)} orders** pending payment (₹{unpaid['total'].sum():,.0f})")
                
                if len(unfulfilled) > 0:
                    st.info(f"📬 **{len(unfulfilled)} orders** paid but not fulfilled")
                
                if len(unpaid) == 0 and len(unfulfilled) == 0:
                    st.success("✅ All orders are processed!")

# ===== PAGE: PRODUCT INSIGHTS =====
elif page == "🛍️ Product Insights":
    st.markdown("# 🛍️ Product Insights")
    
    if products_df.empty:
        st.warning("No products data available")
    else:
        # Key Metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("🛍️ Total Products", len(products_df))
        with col2:
            st.metric("👁️ Visible", len(products_df[products_df["visible"] == True]))
        with col3:
            st.metric("📦 In Stock", len(products_df[products_df["in_stock"] == True]))
        with col4:
            avg_price = products_df["discounted_price"].mean()
            st.metric("💰 Avg Price", f"₹{avg_price:.0f}")
        with col5:
            avg_discount = products_df["discount_percent"].mean()
            st.metric("🏷️ Avg Discount", f"{avg_discount:.0f}%")
        
        st.markdown("---")
        
        tabs = st.tabs(["📊 Overview", "🏆 Best Sellers", "📦 Categories", "🏷️ Pricing Analysis"])
        
        with tabs[0]:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Products by Category")
                cat_counts = products_df["category"].value_counts()
                fig = px.bar(x=cat_counts.index, y=cat_counts.values,
                           color=cat_counts.values,
                           color_continuous_scale=["#1E293B", "#0EA5E9", "#F1F5F9"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9",
                    showlegend=False,
                    coloraxis_showscale=False,
                    xaxis_title="Category",
                    yaxis_title="Products"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("### Stock Status by Category")
                stock_by_cat = products_df.groupby(["category", "in_stock"]).size().unstack(fill_value=0)
                fig = px.bar(stock_by_cat, barmode="group",
                           color_discrete_sequence=["#FF6B6B", "#0EA5E9"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9",
                    xaxis_title="Category",
                    yaxis_title="Products"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Products Table
            st.markdown("### 📋 All Products")
            display_cols = ["name", "category", "discounted_price", "price", "discount_percent", 
                          "in_stock", "quantity", "features_str"]
            st.dataframe(
                products_df[display_cols].sort_values("discounted_price", ascending=False),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "name": "Product Name",
                    "category": "Category",
                    "discounted_price": st.column_config.NumberColumn("Sale Price", format="₹%.0f"),
                    "price": st.column_config.NumberColumn("MRP", format="₹%.0f"),
                    "discount_percent": st.column_config.NumberColumn("Discount %", format="%.0f%%"),
                    "in_stock": "In Stock",
                    "quantity": "Qty",
                    "features_str": "Features"
                }
            )
        
        with tabs[1]:
            st.markdown("### 🏆 Best Selling Products")
            
            if not orders_df.empty:
                best_sellers = get_best_selling_products(orders_df)
                
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    fig = px.bar(best_sellers.head(15), y="Product", x="Times Sold",
                               orientation="h",
                               color="Times Sold",
                               color_continuous_scale=["#1E293B", "#0EA5E9", "#F1F5F9"])
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        yaxis=dict(autorange="reversed"),
                        showlegend=False,
                        coloraxis_showscale=False,
                        height=600
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    st.markdown("#### 📈 Sales Distribution")
                    
                    # Category breakdown of sales
                    cat_sales = get_category_sales(orders_df)
                    fig = px.pie(cat_sales, values="Units Sold", names="Category",
                               color_discrete_sequence=["#0EA5E9", "#0284C7", "#F1F5F9", "#1E293B", "#14B8A6"])
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Top performers
                    st.markdown("#### 🌟 Top Performers")
                    for i, row in best_sellers.head(5).iterrows():
                        st.markdown(f"""
                        <div class="insight-card">
                            <strong>#{i+1}</strong><br>
                            {row['Product'][:35]}...<br>
                            <span style="color: #0EA5E9; font-size: 1.2em;">
                                {row['Times Sold']} sales
                            </span>
                        </div>
                        """, unsafe_allow_html=True)
            else:
                st.info("No sales data available to determine best sellers")
        
        with tabs[2]:
            st.markdown("### 📦 Category Analysis")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Category distribution
                cat_data = products_df.groupby("category").agg({
                    "product_id": "count",
                    "discounted_price": "mean",
                    "quantity": "sum"
                }).reset_index()
                cat_data.columns = ["Category", "Products", "Avg Price", "Total Stock"]
                
                fig = px.sunburst(products_df, path=["category", "features_str"],
                                color_discrete_sequence=["#0EA5E9", "#0284C7", "#F1F5F9", "#1E293B"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("#### Category Metrics")
                st.dataframe(cat_data, use_container_width=True, hide_index=True,
                           column_config={
                               "Avg Price": st.column_config.NumberColumn(format="₹%.0f"),
                               "Total Stock": st.column_config.NumberColumn(format="%d")
                           })
                
                # Feature analysis
                st.markdown("#### Product Features")
                all_features = []
                for features in products_df["features"]:
                    all_features.extend(features)
                feature_counts = Counter(all_features)
                
                for feature, count in feature_counts.most_common(6):
                    pct = count / len(products_df) * 100
                    st.markdown(f"**{feature}**: {count} products ({pct:.0f}%)")
                    st.progress(pct / 100)
        
        with tabs[3]:
            st.markdown("### 🏷️ Pricing Analysis")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### Price Distribution")
                fig = px.histogram(products_df, x="discounted_price", nbins=20,
                                 color_discrete_sequence=["#0EA5E9"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9",
                    xaxis_title="Price (₹)",
                    yaxis_title="Products"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("#### Discount Distribution")
                fig = px.histogram(products_df, x="discount_percent", nbins=15,
                                 color_discrete_sequence=["#0284C7"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9",
                    xaxis_title="Discount %",
                    yaxis_title="Products"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Price vs Category
            st.markdown("#### Average Price by Category")
            price_by_cat = products_df.groupby("category").agg({
                "price": "mean",
                "discounted_price": "mean",
                "discount_percent": "mean"
            }).reset_index()
            price_by_cat.columns = ["Category", "MRP", "Sale Price", "Discount %"]
            
            fig = go.Figure()
            fig.add_trace(go.Bar(x=price_by_cat["Category"], y=price_by_cat["MRP"],
                                name="MRP", marker_color="#1E293B"))
            fig.add_trace(go.Bar(x=price_by_cat["Category"], y=price_by_cat["Sale Price"],
                                name="Sale Price", marker_color="#0EA5E9"))
            fig.update_layout(
                barmode="group",
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#F1F5F9"
            )
            st.plotly_chart(fig, use_container_width=True)

# ===== PAGE: CUSTOMER ANALYTICS =====
elif page == "👥 Customer Analytics":
    st.markdown("# 👥 Customer Analytics")
    
    if contacts_df.empty:
        st.warning("No customer data available")
    else:
        # Key Metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("👥 Total Customers", len(contacts_df))
        with col2:
            with_email = len(contacts_df[contacts_df["email"] != ""])
            st.metric("📧 With Email", with_email)
        with col3:
            with_phone = len(contacts_df[contacts_df["phone"] != ""])
            st.metric("📱 With Phone", with_phone)
        with col4:
            unique_cities = contacts_df[contacts_df["city"] != ""]["city"].nunique()
            st.metric("🏙️ Cities", unique_cities)
        
        st.markdown("---")
        
        tabs = st.tabs(["📊 Overview", "🗺️ Geography", "💰 Top Customers", "📋 All Customers"])
        
        with tabs[0]:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Customer Source")
                source_counts = contacts_df["source"].value_counts()
                fig = px.pie(values=source_counts.values, names=source_counts.index,
                           color_discrete_sequence=["#0EA5E9", "#0284C7", "#F1F5F9", "#1E293B"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("### Customer Growth")
                if contacts_df["created_date"].notna().any():
                    contacts_df["month"] = pd.to_datetime(contacts_df["created_date"]).dt.to_period("M")
                    monthly = contacts_df.groupby("month").size().reset_index(name="New Customers")
                    monthly["month"] = monthly["month"].astype(str)
                    
                    fig = px.bar(monthly, x="month", y="New Customers",
                               color="New Customers",
                               color_continuous_scale=["#1E293B", "#0EA5E9", "#F1F5F9"])
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        showlegend=False,
                        coloraxis_showscale=False
                    )
                    st.plotly_chart(fig, use_container_width=True)
        
        with tabs[1]:
            st.markdown("### 🗺️ Customer Geography")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### Top Cities")
                city_counts = contacts_df[contacts_df["city"] != ""]["city"].value_counts().head(10)
                
                if len(city_counts) > 0:
                    fig = px.bar(x=city_counts.values, y=city_counts.index,
                               orientation="h",
                               color=city_counts.values,
                               color_continuous_scale=["#1E293B", "#0EA5E9", "#F1F5F9"])
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        yaxis=dict(autorange="reversed"),
                        showlegend=False,
                        coloraxis_showscale=False,
                        xaxis_title="Customers",
                        yaxis_title="City"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No city data available")
            
            with col2:
                st.markdown("#### State Distribution")
                state_map = {
                    "IN-MH": "Maharashtra", "IN-KA": "Karnataka", "IN-DL": "Delhi",
                    "IN-TN": "Tamil Nadu", "IN-UP": "Uttar Pradesh", "IN-GJ": "Gujarat",
                    "IN-WB": "West Bengal", "IN-RJ": "Rajasthan", "IN-AP": "Andhra Pradesh",
                    "IN-TS": "Telangana", "IN-KL": "Kerala", "IN-MP": "Madhya Pradesh"
                }
                contacts_df["state_name"] = contacts_df["state"].map(state_map).fillna(contacts_df["state"])
                state_counts = contacts_df[contacts_df["state_name"] != ""]["state_name"].value_counts().head(10)
                
                if len(state_counts) > 0:
                    fig = px.pie(values=state_counts.values, names=state_counts.index,
                               color_discrete_sequence=["#0EA5E9", "#0284C7", "#F1F5F9", 
                                                       "#1E293B", "#14B8A6", "#8B5CF6"])
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No state data available")
        
        with tabs[2]:
            st.markdown("### 💰 Top Customers by Order Value")
            
            if not orders_df.empty:
                # Calculate customer stats
                customer_stats = orders_df.groupby("buyer_email").agg({
                    "total": "sum",
                    "order_number": "count",
                    "items_count": "sum"
                }).reset_index()
                customer_stats.columns = ["Email", "Total Spent", "Orders", "Items"]
                customer_stats = customer_stats.sort_values("Total Spent", ascending=False)
                
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    fig = px.bar(customer_stats.head(10), y="Email", x="Total Spent",
                               orientation="h",
                               color="Total Spent",
                               color_continuous_scale=["#1E293B", "#0EA5E9", "#F1F5F9"])
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        yaxis=dict(autorange="reversed"),
                        showlegend=False,
                        coloraxis_showscale=False
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    st.markdown("#### 🌟 VIP Customers")
                    for i, row in customer_stats.head(5).iterrows():
                        st.markdown(f"""
                        <div class="insight-card">
                            <strong>{row['Email'][:25]}...</strong><br>
                            <span style="color: #0EA5E9;">₹{row['Total Spent']:,.0f}</span> • 
                            {row['Orders']} orders
                        </div>
                        """, unsafe_allow_html=True)
            else:
                st.info("No order data available to calculate top customers")
        
        with tabs[3]:
            st.markdown("### 📋 All Customers")
            display_cols = ["full_name", "email", "phone", "city", "source", "created_date"]
            st.dataframe(
                contacts_df[display_cols],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "full_name": "Name",
                    "email": "Email",
                    "phone": "Phone",
                    "city": "City",
                    "source": "Source",
                    "created_date": "Joined"
                }
            )

# ===== PAGE: INVENTORY MANAGEMENT =====
elif page == "📊 Inventory Management":
    st.markdown("# 📊 Inventory Management")
    
    if products_df.empty:
        st.warning("No inventory data available")
    else:
        # Key Metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        in_stock = products_df[products_df["in_stock"] == True]
        out_of_stock = products_df[products_df["in_stock"] == False]
        low_stock = products_df[(products_df["quantity"] > 0) & (products_df["quantity"] <= 3)]
        total_inventory = products_df["quantity"].sum()
        
        with col1:
            st.metric("📦 Total Products", len(products_df))
        with col2:
            st.metric("✅ In Stock", len(in_stock))
        with col3:
            st.metric("❌ Out of Stock", len(out_of_stock))
        with col4:
            st.metric("⚠️ Low Stock", len(low_stock))
        with col5:
            st.metric("📊 Total Units", total_inventory)
        
        st.markdown("---")
        
        tabs = st.tabs(["⚠️ Alerts", "📊 Stock Levels", "📈 Analysis", "🛒 Reorder Suggestions"])
        
        with tabs[0]:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### ❌ Out of Stock Products")
                if len(out_of_stock) > 0:
                    for _, row in out_of_stock.head(15).iterrows():
                        st.markdown(f"""
                        <div style="background: rgba(255,107,107,0.1); border-left: 3px solid #FF6B6B; 
                                    padding: 10px 15px; margin: 5px 0; border-radius: 0 8px 8px 0;">
                            <strong>{row['name'][:45]}...</strong><br>
                            <span style="color: #888;">Category: {row['category']}</span>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.success("✅ All products are in stock!")
            
            with col2:
                st.markdown("### ⚠️ Low Stock Alert (≤3 units)")
                if len(low_stock) > 0:
                    for _, row in low_stock.iterrows():
                        st.markdown(f"""
                        <div style="background: rgba(255,193,7,0.1); border-left: 3px solid #FFC107; 
                                    padding: 10px 15px; margin: 5px 0; border-radius: 0 8px 8px 0;">
                            <strong>{row['name'][:45]}...</strong><br>
                            <span style="color: #FFC107; font-weight: bold;">
                                Only {row['quantity']} left
                            </span>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.success("✅ No products with low stock!")
        
        with tabs[1]:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Stock Status Distribution")
                status_data = pd.DataFrame({
                    "Status": ["In Stock", "Out of Stock", "Low Stock"],
                    "Count": [len(in_stock) - len(low_stock), len(out_of_stock), len(low_stock)]
                })
                fig = px.pie(status_data, values="Count", names="Status",
                           color="Status",
                           color_discrete_map={
                               "In Stock": "#0EA5E9",
                               "Out of Stock": "#FF6B6B",
                               "Low Stock": "#FFC107"
                           })
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("### Stock by Category")
                cat_stock = products_df.groupby("category")["quantity"].sum().reset_index()
                fig = px.bar(cat_stock, x="category", y="quantity",
                           color="quantity",
                           color_continuous_scale=["#1E293B", "#0EA5E9", "#F1F5F9"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9",
                    showlegend=False,
                    coloraxis_showscale=False,
                    xaxis_title="Category",
                    yaxis_title="Total Units"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Full inventory table
            st.markdown("### 📋 Full Inventory")
            inventory_cols = ["name", "category", "quantity", "in_stock", "discounted_price"]
            st.dataframe(
                products_df[inventory_cols].sort_values("quantity"),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "name": "Product",
                    "category": "Category",
                    "quantity": st.column_config.ProgressColumn("Stock Level", max_value=20, format="%d"),
                    "in_stock": "Available",
                    "discounted_price": st.column_config.NumberColumn("Price", format="₹%.0f")
                }
            )
        
        with tabs[2]:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Stock Value by Category")
                products_df["stock_value"] = products_df["quantity"] * products_df["discounted_price"]
                cat_value = products_df.groupby("category")["stock_value"].sum().reset_index()
                
                fig = px.pie(cat_value, values="stock_value", names="category",
                           color_discrete_sequence=["#0EA5E9", "#0284C7", "#F1F5F9", "#1E293B", "#14B8A6"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9"
                )
                st.plotly_chart(fig, use_container_width=True)
                
                total_value = products_df["stock_value"].sum()
                st.markdown(f"### 💰 Total Inventory Value: **₹{total_value:,.0f}**")
            
            with col2:
                st.markdown("### 📊 Inventory Insights")
                
                # Calculate insights
                avg_stock = products_df["quantity"].mean()
                max_stock_product = products_df.loc[products_df["quantity"].idxmax()]
                out_of_stock_pct = len(out_of_stock) / len(products_df) * 100
                
                st.markdown(f"""
                <div class="insight-card">
                    <strong>📦 Average Stock Level:</strong> {avg_stock:.1f} units per product
                </div>
                <div class="insight-card">
                    <strong>🏆 Highest Stock:</strong><br>
                    {max_stock_product['name'][:40]}...<br>
                    <span style="color: #0EA5E9;">{max_stock_product['quantity']} units</span>
                </div>
                <div class="insight-card">
                    <strong>⚠️ Out of Stock Rate:</strong> {out_of_stock_pct:.1f}%
                </div>
                <div class="insight-card">
                    <strong>💡 Recommendation:</strong><br>
                    {"Restock " + str(len(out_of_stock)) + " products to maximize sales" if len(out_of_stock) > 0 else "Inventory is well-maintained!"}
                </div>
                """, unsafe_allow_html=True)
        
        with tabs[3]:
            st.markdown("### 🛒 Smart Reorder Suggestions")
            st.markdown("Based on sales velocity, current stock levels, and category performance")
            
            st.markdown("---")
            
            # Calculate reorder suggestions based on sales data and stock levels
            if not orders_df.empty:
                # Get category-wise sales from orders
                cat_sales = get_category_sales(orders_df)
                cat_sales_dict = dict(zip(cat_sales["Category"], cat_sales["Units Sold"]))
                
                # Calculate category-wise stock
                cat_stock = products_df.groupby("category").agg({
                    "quantity": "sum",
                    "product_id": "count"
                }).reset_index()
                cat_stock.columns = ["Category", "Current Stock", "Products"]
                
                # Merge with sales data
                cat_stock["Units Sold"] = cat_stock["Category"].map(cat_sales_dict).fillna(0).astype(int)
                cat_stock["Stock/Sales Ratio"] = (cat_stock["Current Stock"] / cat_stock["Units Sold"].replace(0, 1)).round(1)
                
                # Calculate suggested order quantity
                # Logic: If stock/sales ratio < 2, need to reorder more
                cat_stock["Priority"] = cat_stock["Stock/Sales Ratio"].apply(
                    lambda x: "🔴 Critical" if x < 1 else ("🟡 Low" if x < 3 else "🟢 OK")
                )
                
                # Suggested quantities based on sales velocity (target 30-day stock)
                target_days = 30
                avg_daily_sales = cat_stock["Units Sold"] / 30  # Assuming data spans ~30 days
                cat_stock["Suggested Order"] = ((avg_daily_sales * target_days) - cat_stock["Current Stock"]).clip(lower=0).astype(int)
                
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.markdown("#### 📊 Category-wise Reorder Analysis")
                    
                    # Display as styled table
                    st.dataframe(
                        cat_stock[["Category", "Current Stock", "Units Sold", "Priority", "Suggested Order"]],
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "Category": "Category",
                            "Current Stock": st.column_config.NumberColumn("In Stock", format="%d units"),
                            "Units Sold": st.column_config.NumberColumn("Sold (Last 30d)", format="%d units"),
                            "Priority": "Priority",
                            "Suggested Order": st.column_config.NumberColumn("Order Qty", format="%d units")
                        }
                    )
                
                with col2:
                    st.markdown("#### 🎯 Quick Summary")
                    
                    total_to_order = cat_stock["Suggested Order"].sum()
                    critical_cats = len(cat_stock[cat_stock["Priority"] == "🔴 Critical"])
                    low_cats = len(cat_stock[cat_stock["Priority"] == "🟡 Low"])
                    
                    st.metric("📦 Total Units to Order", f"{total_to_order:,}")
                    st.metric("🔴 Critical Categories", critical_cats)
                    st.metric("🟡 Low Stock Categories", low_cats)
                
                st.markdown("---")
                
                # Detailed reorder list by category
                st.markdown("#### 📋 Detailed Reorder List")
                
                for _, cat_row in cat_stock.sort_values("Suggested Order", ascending=False).iterrows():
                    if cat_row["Suggested Order"] > 0:
                        priority_color = "#EF4444" if "Critical" in cat_row["Priority"] else "#F59E0B" if "Low" in cat_row["Priority"] else "#22C55E"
                        
                        with st.expander(f"**{cat_row['Category']}** — Order {cat_row['Suggested Order']} units", expanded=cat_row["Suggested Order"] > 10):
                            # Get out of stock and low stock products in this category
                            cat_products = products_df[products_df["category"] == cat_row["Category"]]
                            oos_products = cat_products[cat_products["in_stock"] == False]
                            low_products = cat_products[(cat_products["quantity"] > 0) & (cat_products["quantity"] <= 3)]
                            
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.markdown(f"**Current Stock:** {cat_row['Current Stock']} units")
                            with col2:
                                st.markdown(f"**Sales Velocity:** {cat_row['Units Sold']} units/month")
                            with col3:
                                st.markdown(f"<span style='color: {priority_color}; font-weight: bold;'>{cat_row['Priority']}</span>", 
                                          unsafe_allow_html=True)
                            
                            if len(oos_products) > 0:
                                st.markdown("**❌ Out of Stock Products:**")
                                for _, prod in oos_products.head(5).iterrows():
                                    st.markdown(f"- {prod['name'][:50]}...")
                            
                            if len(low_products) > 0:
                                st.markdown("**⚠️ Low Stock Products:**")
                                for _, prod in low_products.head(5).iterrows():
                                    st.markdown(f"- {prod['name'][:50]}... ({prod['quantity']} left)")
                
                st.markdown("---")
                
                # Visual recommendation
                st.markdown("#### 📈 Reorder Priority Chart")
                
                fig = px.bar(
                    cat_stock.sort_values("Suggested Order", ascending=True),
                    y="Category",
                    x="Suggested Order",
                    orientation="h",
                    color="Suggested Order",
                    color_continuous_scale=["#1E293B", "#0EA5E9", "#14B8A6"]
                )
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F1F5F9",
                    showlegend=False,
                    coloraxis_showscale=False,
                    xaxis_title="Suggested Order Quantity",
                    yaxis_title=""
                )
                st.plotly_chart(fig, use_container_width=True)
                
            else:
                st.info("📊 No sales data available. Reorder suggestions require order history to calculate sales velocity.")
                
                # Still show basic stock levels by category
                st.markdown("#### Current Stock by Category")
                cat_stock = products_df.groupby("category")["quantity"].sum().reset_index()
                cat_stock.columns = ["Category", "Current Stock"]
                cat_stock["Out of Stock Count"] = products_df.groupby("category").apply(
                    lambda x: (x["in_stock"] == False).sum()
                ).values
                
                st.dataframe(cat_stock, use_container_width=True, hide_index=True)

# ===== PAGE: PRICE & BUYER BEHAVIOR =====
elif page == "💰 Price & Buyer Behavior":
    st.markdown("# 💰 Price & Buyer Behavior Analysis")
    st.markdown("*Understand your customers' purchasing patterns to optimize pricing and marketing*")
    
    if orders_df.empty or products_df.empty:
        st.warning("Insufficient data for analysis. Need both orders and products data.")
    else:
        # Extract item-level data from orders for detailed price analysis
        item_level_data = []
        for _, order in orders_df.iterrows():
            for item_name in order["item_names_list"]:
                # Try to find the product in products_df to get price info
                matching_product = products_df[products_df["name"] == item_name]
                if not matching_product.empty:
                    prod = matching_product.iloc[0]
                    item_level_data.append({
                        "product_name": item_name,
                        "category": prod["category"],
                        "price": prod["discounted_price"],
                        "original_price": prod["price"],
                        "discount_percent": prod["discount_percent"],
                        "order_date": order["date"],
                        "day_of_week": order["day_of_week"],
                        "hour": order["hour"],
                        "payment_status": order["payment_status"],
                        "buyer_email": order["buyer_email"]
                    })
        
        items_df = pd.DataFrame(item_level_data)
        
        # Key Metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        avg_item_price = items_df["price"].mean() if not items_df.empty else 0
        median_price = items_df["price"].median() if not items_df.empty else 0
        mode_price_range = ""
        if not items_df.empty:
            price_bins = pd.cut(items_df["price"], bins=[0, 150, 200, 250, 300, 500, 1000])
            mode_price_range = price_bins.mode().iloc[0] if not price_bins.mode().empty else "N/A"
        
        with col1:
            st.metric("💰 Avg Item Price", f"₹{avg_item_price:.0f}")
        with col2:
            st.metric("📊 Median Price", f"₹{median_price:.0f}")
        with col3:
            st.metric("🎯 Sweet Spot Range", str(mode_price_range))
        with col4:
            avg_discount = items_df["discount_percent"].mean() if not items_df.empty else 0
            st.metric("🏷️ Avg Discount", f"{avg_discount:.0f}%")
        with col5:
            unique_buyers = orders_df["buyer_email"].nunique()
            st.metric("👥 Unique Buyers", unique_buyers)
        
        st.markdown("---")
        
        tabs = st.tabs(["💵 Price Sweet Spot", "📊 Price Distribution", "🛒 Buyer Patterns", "📈 Marketing Insights"])
        
        with tabs[0]:
            st.markdown("### 🎯 Optimal Price Points")
            st.markdown("*Discover which price ranges drive the most sales*")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### Price Range Performance")
                
                if not items_df.empty:
                    # Create price bins
                    items_df["price_range"] = pd.cut(
                        items_df["price"], 
                        bins=[0, 150, 175, 200, 225, 250, 300, 500, 1000],
                        labels=["Under ₹150", "₹150-175", "₹175-200", "₹200-225", 
                               "₹225-250", "₹250-300", "₹300-500", "₹500+"]
                    )
                    
                    price_range_sales = items_df["price_range"].value_counts().sort_index()
                    
                    fig = px.bar(
                        x=price_range_sales.index.astype(str),
                        y=price_range_sales.values,
                        color=price_range_sales.values,
                        color_continuous_scale=["#1E293B", "#0EA5E9", "#14B8A6"],
                        labels={"x": "Price Range", "y": "Units Sold"}
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        showlegend=False,
                        coloraxis_showscale=False,
                        xaxis_title="Price Range",
                        yaxis_title="Units Sold"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Best performing price range
                    best_range = price_range_sales.idxmax()
                    best_count = price_range_sales.max()
                    st.success(f"🏆 **Best Selling Price Range:** {best_range} with {best_count} units sold")
            
            with col2:
                st.markdown("#### Revenue by Price Range")
                
                if not items_df.empty:
                    revenue_by_range = items_df.groupby("price_range")["price"].sum()
                    
                    fig = px.pie(
                        values=revenue_by_range.values,
                        names=revenue_by_range.index.astype(str),
                        color_discrete_sequence=["#0EA5E9", "#14B8A6", "#8B5CF6", "#F59E0B", 
                                                "#22C55E", "#EC4899", "#6366F1", "#EF4444"]
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9"
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            st.markdown("---")
            
            # Category-wise optimal pricing
            st.markdown("#### 💎 Optimal Price by Category")
            
            if not items_df.empty:
                cat_price_analysis = items_df.groupby("category").agg({
                    "price": ["mean", "median", "min", "max", "count"]
                }).round(0)
                cat_price_analysis.columns = ["Avg Price", "Median Price", "Min Price", "Max Price", "Units Sold"]
                cat_price_analysis = cat_price_analysis.reset_index()
                
                st.dataframe(
                    cat_price_analysis,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "category": "Category",
                        "Avg Price": st.column_config.NumberColumn("Avg Price", format="₹%.0f"),
                        "Median Price": st.column_config.NumberColumn("Sweet Spot", format="₹%.0f"),
                        "Min Price": st.column_config.NumberColumn("Min", format="₹%.0f"),
                        "Max Price": st.column_config.NumberColumn("Max", format="₹%.0f"),
                        "Units Sold": st.column_config.NumberColumn("Units Sold", format="%d")
                    }
                )
                
                # Insight cards
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("""
                    <div class="insight-card">
                        <strong>💡 Pricing Insight:</strong><br>
                        The median price (Sweet Spot) represents where 50% of your sales occur. 
                        Products priced around this point have the highest conversion rates.
                    </div>
                    """, unsafe_allow_html=True)
                with col2:
                    highest_selling_cat = cat_price_analysis.loc[cat_price_analysis["Units Sold"].idxmax()]
                    st.markdown(f"""
                    <div class="insight-card">
                        <strong>🏆 Top Category:</strong><br>
                        <strong>{highest_selling_cat['category']}</strong> sells best at 
                        <span style="color: #14B8A6;">₹{highest_selling_cat['Median Price']:.0f}</span> median price
                    </div>
                    """, unsafe_allow_html=True)
        
        with tabs[1]:
            st.markdown("### 📊 Price Distribution Analysis")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### Product Price Histogram")
                if not items_df.empty:
                    fig = px.histogram(
                        items_df, x="price", nbins=25,
                        color_discrete_sequence=["#0EA5E9"],
                        marginal="box"
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        xaxis_title="Price (₹)",
                        yaxis_title="Frequency"
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("#### Price vs Category")
                if not items_df.empty:
                    fig = px.box(
                        items_df, x="category", y="price",
                        color="category",
                        color_discrete_sequence=["#0EA5E9", "#14B8A6", "#8B5CF6", "#F59E0B", "#22C55E"]
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        showlegend=False,
                        xaxis_title="Category",
                        yaxis_title="Price (₹)"
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            st.markdown("---")
            
            # Discount effectiveness
            st.markdown("#### 🏷️ Discount Effectiveness Analysis")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("##### Sales by Discount Level")
                if not items_df.empty:
                    items_df["discount_range"] = pd.cut(
                        items_df["discount_percent"],
                        bins=[0, 50, 60, 70, 80, 100],
                        labels=["0-50%", "50-60%", "60-70%", "70-80%", "80%+"]
                    )
                    
                    discount_sales = items_df["discount_range"].value_counts().sort_index()
                    
                    fig = px.bar(
                        x=discount_sales.index.astype(str),
                        y=discount_sales.values,
                        color=discount_sales.values,
                        color_continuous_scale=["#1E293B", "#14B8A6", "#22C55E"]
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        showlegend=False,
                        coloraxis_showscale=False,
                        xaxis_title="Discount Range",
                        yaxis_title="Units Sold"
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("##### Discount Impact on Sales")
                if not items_df.empty:
                    # Scatter plot of discount vs sales count
                    discount_impact = items_df.groupby("discount_percent").size().reset_index(name="count")
                    
                    fig = px.scatter(
                        discount_impact, x="discount_percent", y="count",
                        size="count", color="count",
                        color_continuous_scale=["#1E293B", "#0EA5E9", "#14B8A6"]
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        coloraxis_showscale=False,
                        xaxis_title="Discount %",
                        yaxis_title="Units Sold"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Best discount
                    best_discount = discount_impact.loc[discount_impact["count"].idxmax(), "discount_percent"]
                    st.info(f"📊 **Most Effective Discount:** {best_discount:.0f}% generates the most sales")
        
        with tabs[2]:
            st.markdown("### 🛒 Buyer Behavior Patterns")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### 📅 When Do People Buy?")
                
                # Day of week analysis
                if not items_df.empty and items_df["day_of_week"].notna().any():
                    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                    dow_sales = items_df["day_of_week"].value_counts().reindex(dow_order).fillna(0)
                    
                    fig = px.bar(
                        x=dow_sales.index,
                        y=dow_sales.values,
                        color=dow_sales.values,
                        color_continuous_scale=["#1E293B", "#0EA5E9", "#14B8A6"]
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        showlegend=False,
                        coloraxis_showscale=False,
                        xaxis_title="Day of Week",
                        yaxis_title="Items Sold"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    
                    best_day = dow_sales.idxmax()
                    st.success(f"🎯 **Best Day for Sales:** {best_day}")
            
            with col2:
                st.markdown("#### ⏰ Peak Shopping Hours")
                
                if not items_df.empty:
                    hour_sales = items_df["hour"].value_counts().sort_index()
                    
                    fig = px.area(
                        x=hour_sales.index,
                        y=hour_sales.values,
                        color_discrete_sequence=["#0EA5E9"]
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9",
                        xaxis_title="Hour of Day (24h)",
                        yaxis_title="Items Sold"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    
                    if len(hour_sales) > 0:
                        peak_hour = hour_sales.idxmax()
                        st.success(f"🎯 **Peak Hour:** {peak_hour}:00 - {peak_hour+1}:00")
            
            st.markdown("---")
            
            # Customer segments
            st.markdown("#### 👥 Customer Segments by Spending")
            
            if not orders_df.empty:
                customer_spending = orders_df.groupby("buyer_email").agg({
                    "total": "sum",
                    "order_number": "count",
                    "items_count": "sum"
                }).reset_index()
                customer_spending.columns = ["Email", "Total Spent", "Orders", "Items"]
                customer_spending["Avg Order Value"] = customer_spending["Total Spent"] / customer_spending["Orders"]
                
                # Segment customers
                def segment_customer(row):
                    if row["Total Spent"] >= 2000:
                        return "💎 VIP (₹2000+)"
                    elif row["Total Spent"] >= 1000:
                        return "🥇 High Value (₹1000-2000)"
                    elif row["Total Spent"] >= 500:
                        return "🥈 Medium Value (₹500-1000)"
                    else:
                        return "🥉 Low Value (<₹500)"
                
                customer_spending["Segment"] = customer_spending.apply(segment_customer, axis=1)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    segment_counts = customer_spending["Segment"].value_counts()
                    fig = px.pie(
                        values=segment_counts.values,
                        names=segment_counts.index,
                        color_discrete_sequence=["#8B5CF6", "#0EA5E9", "#14B8A6", "#F59E0B"]
                    )
                    fig.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F1F5F9"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    st.markdown("##### Segment Statistics")
                    segment_stats = customer_spending.groupby("Segment").agg({
                        "Email": "count",
                        "Total Spent": "sum",
                        "Avg Order Value": "mean"
                    }).round(0)
                    segment_stats.columns = ["Customers", "Revenue", "Avg Order"]
                    st.dataframe(
                        segment_stats,
                        use_container_width=True,
                        column_config={
                            "Revenue": st.column_config.NumberColumn(format="₹%.0f"),
                            "Avg Order": st.column_config.NumberColumn(format="₹%.0f")
                        }
                    )
            
            st.markdown("---")
            
            # Repeat purchase analysis
            st.markdown("#### 🔄 Repeat Purchase Analysis")
            
            if not orders_df.empty:
                repeat_buyers = customer_spending[customer_spending["Orders"] > 1]
                one_time_buyers = customer_spending[customer_spending["Orders"] == 1]
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("🔁 Repeat Buyers", len(repeat_buyers))
                with col2:
                    st.metric("1️⃣ One-Time Buyers", len(one_time_buyers))
                with col3:
                    repeat_rate = len(repeat_buyers) / len(customer_spending) * 100 if len(customer_spending) > 0 else 0
                    st.metric("📈 Repeat Rate", f"{repeat_rate:.1f}%")
                
                if len(repeat_buyers) > 0:
                    avg_repeat_value = repeat_buyers["Total Spent"].mean()
                    avg_onetime_value = one_time_buyers["Total Spent"].mean() if len(one_time_buyers) > 0 else 0
                    
                    st.markdown(f"""
                    <div class="insight-card">
                        <strong>💡 Repeat Buyer Insight:</strong><br>
                        Repeat buyers spend <strong style="color: #14B8A6;">₹{avg_repeat_value:.0f}</strong> on average, 
                        compared to ₹{avg_onetime_value:.0f} for one-time buyers 
                        (<strong style="color: #22C55E;">{(avg_repeat_value/avg_onetime_value - 1)*100:.0f}% more</strong>)
                    </div>
                    """, unsafe_allow_html=True)
        
        with tabs[3]:
            st.markdown("### 📈 Marketing Insights & Recommendations")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### 🎯 Pricing Recommendations")
                
                if not items_df.empty:
                    # Find optimal price for each category
                    for category in items_df["category"].unique():
                        cat_items = items_df[items_df["category"] == category]
                        median_price = cat_items["price"].median()
                        sales_count = len(cat_items)
                        
                        st.markdown(f"""
                        <div class="insight-card">
                            <strong>{category}</strong><br>
                            Sweet Spot: <span style="color: #14B8A6; font-size: 1.2em;">₹{median_price:.0f}</span><br>
                            <small style="color: #888;">{sales_count} units sold at this range</small>
                        </div>
                        """, unsafe_allow_html=True)
            
            with col2:
                st.markdown("#### 📢 Marketing Recommendations")
                
                # Generate insights
                insights = []
                
                if not items_df.empty:
                    # Best day insight
                    if items_df["day_of_week"].notna().any():
                        dow_sales = items_df["day_of_week"].value_counts()
                        best_day = dow_sales.idxmax()
                        insights.append(f"📅 Run promotions on **{best_day}** - your highest sales day")
                    
                    # Price insight
                    median_price = items_df["price"].median()
                    insights.append(f"💰 Focus inventory on **₹{median_price-50:.0f} - ₹{median_price+50:.0f}** range - highest demand")
                    
                    # Discount insight
                    avg_discount = items_df["discount_percent"].mean()
                    insights.append(f"🏷️ Maintain **{avg_discount:.0f}%** discount - current sweet spot for conversions")
                    
                    # Category insight
                    top_cat = items_df["category"].value_counts().idxmax()
                    insights.append(f"📦 Expand **{top_cat}** collection - top performing category")
                    
                    # Repeat buyer insight
                    if not orders_df.empty:
                        customer_spending = orders_df.groupby("buyer_email")["order_number"].count()
                        repeat_rate = (customer_spending > 1).sum() / len(customer_spending) * 100
                        if repeat_rate < 20:
                            insights.append("🔄 Launch loyalty program to increase repeat purchases")
                        else:
                            insights.append(f"🔄 Great repeat rate ({repeat_rate:.0f}%)! Reward loyal customers")
                
                for insight in insights:
                    st.markdown(f"""
                    <div style="background: rgba(14, 165, 233, 0.1); border-left: 3px solid #0EA5E9; 
                                padding: 12px 16px; margin: 8px 0; border-radius: 0 8px 8px 0;">
                        {insight}
                    </div>
                    """, unsafe_allow_html=True)
            
            st.markdown("---")
            
            # Action items summary
            st.markdown("#### ✅ Action Items for Growth")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("""
                <div class="reorder-card">
                    <h4 style="color: #0EA5E9; margin-top: 0;">📣 Advertising</h4>
                    <ul style="color: #E2E8F0;">
                        <li>Target ads during peak hours</li>
                        <li>Promote best-selling categories</li>
                        <li>Highlight popular price points</li>
                    </ul>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                st.markdown("""
                <div class="reorder-card">
                    <h4 style="color: #14B8A6; margin-top: 0;">💰 Pricing Strategy</h4>
                    <ul style="color: #E2E8F0;">
                        <li>Price new products at sweet spot</li>
                        <li>Bundle slow movers with bestsellers</li>
                        <li>Test price elasticity on low-performers</li>
                    </ul>
                </div>
                """, unsafe_allow_html=True)
            
            with col3:
                st.markdown("""
                <div class="reorder-card">
                    <h4 style="color: #8B5CF6; margin-top: 0;">👥 Customer Retention</h4>
                    <ul style="color: #E2E8F0;">
                        <li>Email VIP customers first</li>
                        <li>Offer loyalty discounts</li>
                        <li>Win-back one-time buyers</li>
                    </ul>
                </div>
                """, unsafe_allow_html=True)

# ===== FOOTER =====
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #888; padding: 20px;">
    <p>💎 <strong>Tanara Analytics Dashboard</strong> | 
    Powered by Wix API | 
    Built with Streamlit</p>
</div>
""", unsafe_allow_html=True)

