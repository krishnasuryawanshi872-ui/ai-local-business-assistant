#!/usr/bin/env python3
"""
AI LOCAL BUSINESS ASSISTANT - Backend Server & SQLite Database
Provides REST API endpoints for:
- Authentication & Multi-tenancy (Login, Sign Up, Token Verification)
- Products & Inventory Management
- Billing / POS & Transactions
- Customer Management & History
- Expense Tracking
- Business Analytics & Dashboard Aggregates
- Gemini AI Business Assistant API
"""

import os
import sys
import json
import sqlite3
import hashlib
import secrets
import datetime
import urllib.request
import urllib.error
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT = int(os.environ.get("PORT", 8080))
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "business.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    # Users / Store Owners
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            business_name TEXT NOT NULL,
            owner_name TEXT NOT NULL,
            phone TEXT,
            currency TEXT DEFAULT '₹',
            role TEXT DEFAULT 'user',
            created_at TEXT NOT NULL
        )
    ''')
    try:
        c.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'")
    except Exception:
        pass
    
    # Products / Inventory
    c.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            selling_price REAL NOT NULL,
            purchase_price REAL NOT NULL,
            stock REAL NOT NULL,
            min_stock REAL NOT NULL,
            supplier TEXT,
            sku TEXT,
            unit TEXT DEFAULT 'pcs',
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Customers
    c.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            notes TEXT,
            total_purchases INTEGER DEFAULT 0,
            total_spent REAL DEFAULT 0.0,
            last_purchase TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Transactions / Sales
    c.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            customer_id TEXT,
            customer_name TEXT,
            subtotal REAL NOT NULL,
            discount REAL DEFAULT 0.0,
            tax REAL DEFAULT 0.0,
            total REAL NOT NULL,
            profit REAL NOT NULL,
            payment_method TEXT NOT NULL,
            notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Transaction Items
    c.execute('''
        CREATE TABLE IF NOT EXISTS transaction_items (
            id TEXT PRIMARY KEY,
            transaction_id TEXT NOT NULL,
            product_id TEXT NOT NULL,
            product_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit_price REAL NOT NULL,
            purchase_price REAL NOT NULL,
            total REAL NOT NULL,
            FOREIGN KEY (transaction_id) REFERENCES transactions (id)
        )
    ''')
    
    # Expenses
    c.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            date TEXT NOT NULL,
            notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Settings & Gemini config
    c.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            user_id TEXT PRIMARY KEY,
            business_name TEXT NOT NULL,
            owner_name TEXT,
            phone TEXT,
            address TEXT,
            currency TEXT DEFAULT '₹',
            tax_rate REAL DEFAULT 0.0,
            receipt_message TEXT DEFAULT 'Thank you for shopping with us! Visit again.',
            gemini_api_key TEXT DEFAULT '',
            ai_model TEXT DEFAULT 'gemini-2.5-flash',
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def seed_demo_user():
    conn = get_db()
    c = conn.cursor()
    demo_user_id = "demo-user-001"
    now = datetime.datetime.now().isoformat()
    
    # Check if demo user already exists
    c.execute("SELECT id FROM users WHERE id = ?", (demo_user_id,))
    if not c.fetchone():
        pwd_hash = hashlib.sha256("demo123".encode()).hexdigest()
        c.execute('''
            INSERT INTO users (id, email, password_hash, business_name, owner_name, phone, currency, role, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'user', ?)
        ''', (demo_user_id, "demo@localstore.com", pwd_hash, "Shree Ganesh Supermarket", "Ramesh Kumar", "+91 98765 43210", "₹", now))
        
        # Default settings
        c.execute('''
            INSERT INTO settings (user_id, business_name, owner_name, phone, address, currency, tax_rate, receipt_message, gemini_api_key, ai_model)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (demo_user_id, "Shree Ganesh Supermarket", "Ramesh Kumar", "+91 98765 43210", "Shop #12, Market Complex, MG Road", "₹", 5.0, "Thank you for supporting your local community shop!", "", "gemini-2.5-flash"))

    c.execute("SELECT COUNT(id) as c FROM products WHERE user_id = ?", (demo_user_id,))
    if c.fetchone()['c'] == 0:
        # Seed Products
        sample_products = [
            ("prod-1", demo_user_id, "Parle-G Glucose Biscuits (800g)", "Biscuits & Bakery", 80.0, 65.0, 4, 10, "Parle Products Ltd", "SKU-BIS-01", "pack", now),
            ("prod-2", demo_user_id, "Amul Taaza Homogenised Toned Milk (1L)", "Dairy & Eggs", 72.0, 62.0, 5, 12, "Amul Dairy Dist.", "SKU-MLK-02", "pack", now),
            ("prod-3", demo_user_id, "Whole Wheat Brown Bread (400g)", "Biscuits & Bakery", 45.0, 35.0, 18, 8, "Daily Fresh Bakery", "SKU-BRD-03", "loaf", now),
            ("prod-4", demo_user_id, "Coca-Cola Original Taste (750ml)", "Beverages", 40.0, 31.0, 32, 10, "Hindustan Coca-Cola", "SKU-BEV-04", "bottle", now),
            ("prod-5", demo_user_id, "Haldiram's Aloo Bhujia Namkeen (400g)", "Snacks & Namkeen", 110.0, 88.0, 24, 8, "Haldiram Snacks", "SKU-SNK-05", "pack", now),
            ("prod-6", demo_user_id, "Fortune Sunlite Refined Sunflower Oil (1L)", "Oils & Ghee", 145.0, 125.0, 15, 6, "Adani Wilmar", "SKU-OIL-06", "pouch", now),
            ("prod-7", demo_user_id, "India Gate Feast Rozzana Basmati Rice (5kg)", "Grains & Staples", 450.0, 380.0, 12, 5, "KRBL Limited", "SKU-RIC-07", "bag", now),
            ("prod-8", demo_user_id, "Dettol Original Bathing Soap Bar (125g x 3)", "Personal Care", 135.0, 110.0, 20, 8, "Reckitt Benckiser", "SKU-SOP-08", "pack", now),
            ("prod-9", demo_user_id, "Aashirvaad Superior MP Shuddh Chakki Atta (5kg)", "Grains & Staples", 260.0, 220.0, 9, 8, "ITC Foods", "SKU-GRN-09", "bag", now),
            ("prod-10", demo_user_id, "Tata Tea Gold Leaf Tea (500g)", "Beverages", 290.0, 245.0, 14, 6, "Tata Consumer Products", "SKU-TEA-10", "box", now),
            ("prod-11", demo_user_id, "Surf Excel Easy Wash Detergent Powder (1kg)", "Household & Cleaning", 140.0, 118.0, 22, 6, "Hindustan Unilever", "SKU-CLN-11", "pack", now),
            ("prod-12", demo_user_id, "Cadbury Dairy Milk Silk Chocolate (60g)", "Snacks & Namkeen", 85.0, 70.0, 3, 10, "Mondelez India", "SKU-CHK-12", "bar", now),
        ]
        
        c.executemany('''
            INSERT INTO products (id, user_id, name, category, selling_price, purchase_price, stock, min_stock, supplier, sku, unit, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_products)
        
        # Seed Customers
        sample_customers = [
            ("cust-1", demo_user_id, "Priya Sharma", "+91 98234 11223", "priya.s@example.com", "Regular monthly buyer, prefers UPI", 5, 2450.0, "2026-08-23T18:30:00", now),
            ("cust-2", demo_user_id, "Amit Patel", "+91 97112 33445", "amit.patel@example.com", "Buys weekly groceries, nearby neighbor", 8, 4120.0, "2026-08-23T19:45:00", now),
            ("cust-3", demo_user_id, "Sneha Verma", "+91 99887 66554", "sneha.v@example.com", "Prefers WhatsApp delivery alerts", 3, 1580.0, "2026-08-22T14:15:00", now),
            ("cust-4", demo_user_id, "Vikram Joshi", "+91 94220 99887", "vikram.j@example.com", "Local restaurant owner, buys bulk rice & oil", 6, 8900.0, "2026-08-21T11:00:00", now),
            ("cust-5", demo_user_id, "Sunita Rao", "+91 96554 11220", "", "Senior citizen, prefers home delivery", 4, 1920.0, "2026-08-20T16:20:00", now),
        ]
        
        c.executemany('''
            INSERT INTO customers (id, user_id, name, phone, email, notes, total_purchases, total_spent, last_purchase, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_customers)
        
        # Seed Transactions
        today = datetime.date.today().isoformat()
        yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        two_days_ago = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
        
        txs = [
            ("tx-1", demo_user_id, "cust-1", "Priya Sharma", 595.0, 20.0, 28.75, 603.75, 115.0, "UPI", "Morning shopping", f"{today}T09:45:00"),
            ("tx-2", demo_user_id, "cust-2", "Amit Patel", 820.0, 0.0, 41.0, 861.0, 160.0, "Cash", "Weekly staples", f"{today}T11:20:00"),
            ("tx-3", demo_user_id, None, "Walk-in Customer", 155.0, 0.0, 7.75, 162.75, 30.0, "UPI", "Snacks & drinks", f"{today}T14:10:00"),
            ("tx-4", demo_user_id, "cust-4", "Vikram Joshi", 2390.0, 100.0, 114.5, 2404.5, 410.0, "Card", "Bulk groceries", f"{yesterday}T16:30:00"),
            ("tx-5", demo_user_id, "cust-3", "Sneha Verma", 495.0, 15.0, 24.0, 504.0, 95.0, "Cash", "Evening snacks", f"{yesterday}T18:50:00"),
            ("tx-6", demo_user_id, None, "Walk-in Customer", 370.0, 0.0, 18.5, 388.5, 75.0, "UPI", "Quick buy", f"{two_days_ago}T12:30:00"),
            ("tx-7", demo_user_id, "cust-2", "Amit Patel", 1140.0, 50.0, 54.5, 1144.5, 215.0, "UPI", "Groceries", f"{two_days_ago}T19:00:00"),
        ]
        
        c.executemany('''
            INSERT INTO transactions (id, user_id, customer_id, customer_name, subtotal, discount, tax, total, profit, payment_method, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', txs)
        
        # Seed Transaction Items
        tx_items = [
            ("txi-1", "tx-1", "prod-2", "Amul Taaza Homogenised Toned Milk (1L)", 2, 72.0, 62.0, 144.0),
            ("txi-2", "tx-1", "prod-3", "Whole Wheat Brown Bread (400g)", 1, 45.0, 35.0, 45.0),
            ("txi-3", "tx-1", "prod-7", "India Gate Feast Rozzana Basmati Rice (5kg)", 1, 450.0, 380.0, 450.0),
            
            ("txi-4", "tx-2", "prod-9", "Aashirvaad Superior MP Shuddh Chakki Atta (5kg)", 1, 260.0, 220.0, 260.0),
            ("txi-5", "tx-2", "prod-6", "Fortune Sunlite Refined Sunflower Oil (1L)", 2, 145.0, 125.0, 290.0),
            ("txi-6", "tx-2", "prod-10", "Tata Tea Gold Leaf Tea (500g)", 1, 290.0, 245.0, 290.0),
            
            ("txi-7", "tx-3", "prod-4", "Coca-Cola Original Taste (750ml)", 1, 40.0, 31.0, 40.0),
            ("txi-8", "tx-3", "prod-5", "Haldiram's Aloo Bhujia Namkeen (400g)", 1, 110.0, 88.0, 110.0),
            
            ("txi-9", "tx-4", "prod-7", "India Gate Feast Rozzana Basmati Rice (5kg)", 3, 450.0, 380.0, 1350.0),
            ("txi-10", "tx-4", "prod-9", "Aashirvaad Superior MP Shuddh Chakki Atta (5kg)", 4, 260.0, 220.0, 1040.0),
            
            ("txi-11", "tx-5", "prod-1", "Parle-G Glucose Biscuits (800g)", 2, 80.0, 65.0, 160.0),
            ("txi-12", "tx-5", "prod-8", "Dettol Original Bathing Soap Bar (125g x 3)", 1, 135.0, 110.0, 135.0),
            ("txi-13", "tx-5", "prod-4", "Coca-Cola Original Taste (750ml)", 2, 40.0, 31.0, 80.0),
            ("txi-14", "tx-5", "prod-12", "Cadbury Dairy Milk Silk Chocolate (60g)", 1, 85.0, 70.0, 85.0),
        ]
        
        c.executemany('''
            INSERT INTO transaction_items (id, transaction_id, product_id, product_name, quantity, unit_price, purchase_price, total)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', tx_items)
        
        # Seed Expenses
        sample_expenses = [
            ("exp-1", demo_user_id, "Shop Electricity Bill (August)", "Utilities", 3400.0, f"{today}", "Monthly power consumption", now),
            ("exp-2", demo_user_id, "Store Monthly Rent", "Rent", 12000.0, f"{today}", "August store rent paid to landlord", now),
            ("exp-3", demo_user_id, "Local Goods Transport & Delivery", "Logistics", 1500.0, f"{yesterday}", "Tempo charge for wholesale market stock", now),
            ("exp-4", demo_user_id, "Store Assistant Salary Advance", "Salaries", 5000.0, f"{two_days_ago}", "Advance given to helper", now),
            ("exp-5", demo_user_id, "Plastic carry bags & thermal rolls", "Supplies", 850.0, f"{two_days_ago}", "Billing and packing supplies", now),
        ]
        
        c.executemany('''
            INSERT INTO expenses (id, user_id, title, category, amount, date, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_expenses)
        
    conn.commit()
    conn.close()
    return demo_user_id

class BusinessAPIHandler(SimpleHTTPRequestHandler):
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))
        
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def get_auth_user_id(self):
        auth_header = self.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:].strip()
            if not token:
                return None
            if token.startswith("user_"):
                uid = token[5:]
                # Verify user exists in database
                conn = get_db()
                c = conn.cursor()
                c.execute("SELECT id FROM users WHERE id = ?", (uid,))
                row = c.fetchone()
                conn.close()
                if row:
                    return uid
        return None

    def is_admin(self, user_id):
        if not user_id:
            return False
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT role FROM users WHERE id = ?", (user_id,))
        row = c.fetchone()
        conn.close()
        return bool(row and row['role'] == 'admin')

    def parse_body(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 0:
                raw_data = self.rfile.read(content_length).decode('utf-8')
                return json.loads(raw_data)
        except Exception:
            pass
        return {}

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        user_id = self.get_auth_user_id()
        
        # 1. API routes
        if path.startswith("/api/"):
            # Enforce authentication for all API endpoints
            if not user_id:
                self.send_json({"success": False, "error": "Unauthorized. Please sign in to access your business store."}, 401)
                return

            if path == "/api/auth/me":
                conn = get_db()
                c = conn.cursor()
                c.execute("SELECT id, email, business_name, owner_name, phone, currency, role FROM users WHERE id = ?", (user_id,))
                row = c.fetchone()
                conn.close()
                if row:
                    self.send_json({"success": True, "user": dict(row)})
                else:
                    self.send_json({"success": False, "error": "User not found"}, 404)
                return

            elif path == "/api/admin/overview":
                if not self.is_admin(user_id):
                    self.send_json({"success": False, "error": "Forbidden: Admin access required."}, 403)
                    return
                    
                conn = get_db()
                c = conn.cursor()
                
                # Platform aggregate stats (strictly for real registered accounts, excluding demo/seed data)
                c.execute("SELECT COUNT(id) as total_users FROM users WHERE id != 'demo-user-001'")
                total_users = c.fetchone()['total_users']
                
                c.execute("SELECT COUNT(id) as total_products, COALESCE(SUM(stock * purchase_price), 0) as platform_stock_val FROM products WHERE user_id != 'demo-user-001'")
                prod_stats = dict(c.fetchone())
                
                c.execute("SELECT COUNT(id) as total_transactions, COALESCE(SUM(total), 0) as platform_gmv, COALESCE(SUM(profit), 0) as platform_profit FROM transactions WHERE user_id != 'demo-user-001'")
                tx_stats = dict(c.fetchone())
                
                c.execute("SELECT COUNT(id) as total_customers FROM customers WHERE user_id != 'demo-user-001'")
                total_customers = c.fetchone()['total_customers']
                
                # Store accounts directory (passwords/hashes are strictly excluded, and demo account is filtered out)
                c.execute("""
                    SELECT 
                        u.id, u.email, u.business_name, u.owner_name, 
                        CASE 
                            WHEN s.phone IS NOT NULL AND s.phone != '' AND s.phone NOT LIKE '%@%' THEN s.phone
                            WHEN u.phone IS NOT NULL AND u.phone != '' AND u.phone NOT LIKE '%@%' THEN u.phone
                            ELSE 'Not provided'
                        END as phone,
                        u.currency, u.role, u.created_at,
                        (SELECT COUNT(p.id) FROM products p WHERE p.user_id = u.id) as product_count,
                        (SELECT COUNT(t.id) FROM transactions t WHERE t.user_id = u.id) as order_count,
                        (SELECT COALESCE(SUM(t.total), 0) FROM transactions t WHERE t.user_id = u.id) as total_sales
                    FROM users u
                    LEFT JOIN settings s ON s.user_id = u.id
                    WHERE u.id != 'demo-user-001'
                    ORDER BY u.created_at ASC
                """)
                stores = [dict(r) for r in c.fetchall()]
                
                conn.close()
                
                self.send_json({
                    "success": True,
                    "stats": {
                        "total_businesses": total_users,
                        "platform_gmv": tx_stats['platform_gmv'],
                        "platform_profit": tx_stats['platform_profit'],
                        "total_transactions": tx_stats['total_transactions'],
                        "total_products": prod_stats['total_products'],
                        "total_customers": total_customers
                    },
                    "stores": stores
                })
                return
                
            elif path == "/api/dashboard":
                conn = get_db()
                c = conn.cursor()
                
                today_str = datetime.date.today().isoformat()
                
                # Today sales & profit
                c.execute("""
                    SELECT 
                        COALESCE(SUM(total), 0) as today_sales,
                        COALESCE(SUM(profit), 0) as today_profit,
                        COUNT(id) as today_orders
                    FROM transactions 
                    WHERE user_id = ? AND date(created_at) = ?
                """, (user_id, today_str))
                today_stats = dict(c.fetchone())
                
                # Total sales & profit overall
                c.execute("""
                    SELECT 
                        COALESCE(SUM(total), 0) as total_sales,
                        COALESCE(SUM(profit), 0) as total_profit,
                        COUNT(id) as total_orders
                    FROM transactions 
                    WHERE user_id = ?
                """, (user_id,))
                total_stats = dict(c.fetchone())
                
                # Customer count
                c.execute("SELECT COUNT(id) as count FROM customers WHERE user_id = ?", (user_id,))
                customer_count = c.fetchone()['count']
                
                # Low stock products count & list
                c.execute("""
                    SELECT id, name, category, stock, min_stock, unit, selling_price
                    FROM products 
                    WHERE user_id = ? AND stock <= min_stock
                    ORDER BY (stock - min_stock) ASC
                """, (user_id,))
                low_stock_products = [dict(r) for r in c.fetchall()]
                
                # Total Products count & inventory valuation
                c.execute("SELECT COUNT(id) as count, COALESCE(SUM(stock * purchase_price), 0) as inventory_value FROM products WHERE user_id = ?", (user_id,))
                prod_summary = dict(c.fetchone())
                
                # Recent transactions
                c.execute("""
                    SELECT id, customer_name, total, profit, payment_method, created_at
                    FROM transactions 
                    WHERE user_id = ?
                    ORDER BY created_at DESC 
                    LIMIT 10
                """, (user_id,))
                recent_transactions = [dict(r) for r in c.fetchall()]
                
                # Top selling products
                c.execute("""
                    SELECT 
                        ti.product_id, 
                        ti.product_name, 
                        SUM(ti.quantity) as total_qty, 
                        SUM(ti.total) as total_revenue
                    FROM transaction_items ti
                    JOIN transactions t ON ti.transaction_id = t.id
                    WHERE t.user_id = ?
                    GROUP BY ti.product_id, ti.product_name
                    ORDER BY total_qty DESC
                    LIMIT 6
                """, (user_id,))
                top_selling = [dict(r) for r in c.fetchall()]
                
                # Expenses summary
                c.execute("""
                    SELECT 
                        COALESCE(SUM(amount), 0) as total_expenses,
                        COALESCE(SUM(CASE WHEN date(date) = ? THEN amount ELSE 0 END), 0) as today_expenses
                    FROM expenses 
                    WHERE user_id = ?
                """, (today_str, user_id))
                expense_stats = dict(c.fetchone())
                
                # Daily sales chart data for last 7 days
                c.execute("""
                    SELECT 
                        date(created_at) as day, 
                        SUM(total) as revenue, 
                        SUM(profit) as profit,
                        COUNT(id) as order_count
                    FROM transactions
                    WHERE user_id = ? AND created_at >= date('now', '-7 days')
                    GROUP BY date(created_at)
                    ORDER BY day ASC
                """, (user_id,))
                daily_chart = [dict(r) for r in c.fetchall()]
                
                conn.close()
                
                self.send_json({
                    "success": True,
                    "data": {
                        "today_sales": today_stats["today_sales"],
                        "today_profit": today_stats["today_profit"],
                        "today_orders": today_stats["today_orders"],
                        "total_sales": total_stats["total_sales"],
                        "total_profit": total_stats["total_profit"],
                        "total_orders": total_stats["total_orders"],
                        "total_customers": customer_count,
                        "total_products": prod_summary["count"],
                        "inventory_valuation": prod_summary["inventory_value"],
                        "low_stock_count": len(low_stock_products),
                        "low_stock_products": low_stock_products,
                        "recent_transactions": recent_transactions,
                        "top_selling_products": top_selling,
                        "expenses": expense_stats,
                        "sales_chart": daily_chart
                    }
                })
                return

            elif path == "/api/products":
                conn = get_db()
                c = conn.cursor()
                category = query.get('category', [None])[0]
                search = query.get('search', [None])[0]
                low_stock_only = query.get('low_stock', [None])[0]
                
                sql = "SELECT * FROM products WHERE user_id = ?"
                params = [user_id]
                
                if category and category != "All":
                    sql += " AND category = ?"
                    params.append(category)
                    
                if search:
                    sql += " AND (name LIKE ? OR sku LIKE ? OR supplier LIKE ?)"
                    search_term = f"%{search}%"
                    params.extend([search_term, search_term, search_term])
                    
                if low_stock_only == "true":
                    sql += " AND stock <= min_stock"
                    
                sql += " ORDER BY name ASC"
                c.execute(sql, params)
                products = [dict(r) for r in c.fetchall()]
                
                # Fetch distinct categories
                c.execute("SELECT DISTINCT category FROM products WHERE user_id = ? ORDER BY category", (user_id,))
                categories = [r['category'] for r in c.fetchall()]
                
                conn.close()
                self.send_json({"success": True, "products": products, "categories": categories})
                return

            elif path == "/api/customers":
                conn = get_db()
                c = conn.cursor()
                search = query.get('search', [None])[0]
                
                sql = "SELECT * FROM customers WHERE user_id = ?"
                params = [user_id]
                
                if search:
                    sql += " AND (name LIKE ? OR phone LIKE ? OR notes LIKE ?)"
                    term = f"%{search}%"
                    params.extend([term, term, term])
                    
                sql += " ORDER BY name ASC"
                c.execute(sql, params)
                customers = [dict(r) for r in c.fetchall()]
                conn.close()
                self.send_json({"success": True, "customers": customers})
                return

            elif path.startswith("/api/customers/") and path.endswith("/history"):
                cust_id = path.split("/")[3]
                conn = get_db()
                c = conn.cursor()
                c.execute("""
                    SELECT t.*, 
                           (SELECT json_group_array(json_object('product_name', ti.product_name, 'quantity', ti.quantity, 'unit_price', ti.unit_price, 'total', ti.total))
                            FROM transaction_items ti WHERE ti.transaction_id = t.id) as items_json
                    FROM transactions t
                    WHERE t.customer_id = ? AND t.user_id = ?
                    ORDER BY t.created_at DESC
                """, (cust_id, user_id))
                history = []
                for r in c.fetchall():
                    d = dict(r)
                    if d.get('items_json'):
                        try:
                            d['items'] = json.loads(d['items_json'])
                        except Exception:
                            d['items'] = []
                    history.append(d)
                conn.close()
                self.send_json({"success": True, "history": history})
                return

            elif path == "/api/transactions":
                conn = get_db()
                c = conn.cursor()
                c.execute("""
                    SELECT * FROM transactions 
                    WHERE user_id = ? 
                    ORDER BY created_at DESC 
                    LIMIT 100
                """, (user_id,))
                txs = [dict(r) for r in c.fetchall()]
                conn.close()
                self.send_json({"success": True, "transactions": txs})
                return

            elif path.startswith("/api/transactions/"):
                tx_id = path.split("/")[3]
                conn = get_db()
                c = conn.cursor()
                c.execute("SELECT * FROM transactions WHERE id = ? AND user_id = ?", (tx_id, user_id))
                tx_row = c.fetchone()
                if not tx_row:
                    conn.close()
                    self.send_json({"success": False, "error": "Transaction not found"}, 404)
                    return
                tx = dict(tx_row)
                c.execute("SELECT * FROM transaction_items WHERE transaction_id = ?", (tx_id,))
                tx['items'] = [dict(r) for r in c.fetchall()]
                conn.close()
                self.send_json({"success": True, "transaction": tx})
                return

            elif path == "/api/expenses":
                conn = get_db()
                c = conn.cursor()
                c.execute("SELECT * FROM expenses WHERE user_id = ? ORDER BY date DESC, created_at DESC", (user_id,))
                expenses = [dict(r) for r in c.fetchall()]
                
                c.execute("""
                    SELECT category, SUM(amount) as total 
                    FROM expenses 
                    WHERE user_id = ? 
                    GROUP BY category 
                    ORDER BY total DESC
                """, (user_id,))
                category_breakdown = [dict(r) for r in c.fetchall()]
                
                conn.close()
                self.send_json({"success": True, "expenses": expenses, "breakdown": category_breakdown})
                return

            elif path == "/api/settings":
                conn = get_db()
                c = conn.cursor()
                c.execute("SELECT * FROM settings WHERE user_id = ?", (user_id,))
                settings = c.fetchone()
                if settings:
                    res = dict(settings)
                    # If phone in settings is empty, null, or accidentally has '@', check users table
                    raw_phone = str(res.get('phone') or '')
                    if not raw_phone or '@' in raw_phone:
                        c.execute("SELECT phone FROM users WHERE id = ?", (user_id,))
                        u_row = c.fetchone()
                        if u_row and u_row['phone'] and '@' not in str(u_row['phone']):
                            res['phone'] = u_row['phone']
                        else:
                            res['phone'] = ""
                    if res.get('gemini_api_key'):
                        res['has_api_key'] = True
                        res['gemini_api_key_masked'] = res['gemini_api_key'][:4] + "..." + res['gemini_api_key'][-4:]
                    else:
                        res['has_api_key'] = False
                        res['gemini_api_key_masked'] = ""
                    conn.close()
                    self.send_json({"success": True, "settings": res})
                else:
                    c.execute("SELECT business_name, owner_name, phone, currency FROM users WHERE id = ?", (user_id,))
                    u_row = c.fetchone()
                    conn.close()
                    u_dict = dict(u_row) if u_row else {}
                    phone_val = str(u_dict.get('phone') or '')
                    if '@' in phone_val:
                        phone_val = ""
                    self.send_json({"success": True, "settings": {
                        "user_id": user_id,
                        "business_name": u_dict.get('business_name', 'My Local Store'),
                        "owner_name": u_dict.get('owner_name', ''),
                        "phone": phone_val,
                        "currency": u_dict.get('currency', '₹'),
                        "tax_rate": 0.0,
                        "receipt_message": "Thank you for visiting!",
                        "has_api_key": False
                    }})
                return

            elif path == "/api/analytics":
                conn = get_db()
                c = conn.cursor()
                
                # Revenue, Profit, Cost breakdown
                c.execute("""
                    SELECT 
                        COALESCE(SUM(total), 0) as total_revenue,
                        COALESCE(SUM(profit), 0) as total_profit,
                        COALESCE(SUM(subtotal - profit), 0) as total_cogs
                    FROM transactions WHERE user_id = ?
                """, (user_id,))
                sales_summary = dict(c.fetchone())
                
                c.execute("SELECT COALESCE(SUM(amount), 0) as total_expenses FROM expenses WHERE user_id = ?", (user_id,))
                total_exp = c.fetchone()['total_expenses']
                
                net_profit = sales_summary['total_profit'] - total_exp
                
                # Slow-moving items (products with lowest sales in last 30 days)
                c.execute("""
                    SELECT p.id, p.name, p.category, p.stock, p.selling_price,
                           COALESCE(SUM(ti.quantity), 0) as sold_qty
                    FROM products p
                    LEFT JOIN transaction_items ti ON p.id = ti.product_id
                    WHERE p.user_id = ?
                    GROUP BY p.id
                    ORDER BY sold_qty ASC, p.stock DESC
                    LIMIT 6
                """, (user_id,))
                slow_moving = [dict(r) for r in c.fetchall()]
                
                # Sales by category
                c.execute("""
                    SELECT p.category, SUM(ti.total) as revenue, SUM(ti.quantity) as items_sold
                    FROM transaction_items ti
                    JOIN products p ON ti.product_id = p.id
                    JOIN transactions t ON ti.transaction_id = t.id
                    WHERE t.user_id = ?
                    GROUP BY p.category
                    ORDER BY revenue DESC
                """, (user_id,))
                category_sales = [dict(r) for r in c.fetchall()]
                
                conn.close()
                
                self.send_json({
                    "success": True,
                    "analytics": {
                        "total_revenue": sales_summary['total_revenue'],
                        "gross_profit": sales_summary['total_profit'],
                        "total_expenses": total_exp,
                        "net_profit": net_profit,
                        "profit_margin": round((net_profit / sales_summary['total_revenue'] * 100) if sales_summary['total_revenue'] > 0 else 0, 1),
                        "slow_moving_products": slow_moving,
                        "category_sales": category_sales
                    }
                })
                return

        # 2. Serve static files (HTML, JS, CSS)
        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self.parse_body()
        user_id = self.get_auth_user_id()
        now = datetime.datetime.now().isoformat()
        
        # Public Authentication Endpoints (no auth required)
        if path == "/api/auth/login":
            email = body.get("email", "").strip().lower()
            password = body.get("password", "")
            
            if not email or not password:
                self.send_json({"success": False, "error": "Email and password are required."}, 400)
                return

            pwd_hash = hashlib.sha256(password.encode()).hexdigest()
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT id, email, business_name, owner_name, phone, currency, role FROM users WHERE LOWER(email) = ? AND password_hash = ?", (email, pwd_hash))
            user = c.fetchone()
            conn.close()
            
            if user:
                u = dict(user)
                self.send_json({
                    "success": True,
                    "token": f"user_{u['id']}",
                    "user": u
                })
            else:
                self.send_json({"success": False, "error": "Invalid email or password. Please check your credentials."}, 401)
            return

        elif path == "/api/auth/signup":
            email = body.get("email", "").strip().lower()
            password = body.get("password", "")
            business_name = body.get("business_name", "").strip()
            owner_name = body.get("owner_name", "").strip()
            currency = body.get("currency", "₹").strip()
            phone = body.get("phone", "").strip()
            
            if not business_name:
                self.send_json({"success": False, "error": "Store / Business name is required."}, 400)
                return
            if not owner_name:
                self.send_json({"success": False, "error": "Owner name is required."}, 400)
                return
            if not email or "@" not in email or "." not in email:
                self.send_json({"success": False, "error": "Please enter a valid email address."}, 400)
                return
            if not password or len(password) < 6:
                self.send_json({"success": False, "error": "Password must be at least 6 characters long."}, 400)
                return
                
            new_id = f"user_{secrets.token_hex(6)}"
            pwd_hash = hashlib.sha256(password.encode()).hexdigest()
            
            conn = get_db()
            c = conn.cursor()
            try:
                # The very first real registered account becomes initial Admin, all later accounts become normal users
                c.execute("SELECT COUNT(id) as cnt FROM users WHERE id != 'demo-user-001'")
                real_count = c.fetchone()['cnt']
                role = 'admin' if real_count == 0 else 'user'

                c.execute("""
                    INSERT INTO users (id, email, password_hash, business_name, owner_name, phone, currency, role, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (new_id, email, pwd_hash, business_name, owner_name, phone, currency, role, now))
                
                c.execute("""
                    INSERT INTO settings (user_id, business_name, owner_name, phone, currency, tax_rate, receipt_message)
                    VALUES (?, ?, ?, ?, ?, 0.0, 'Thank you for your business! Visit again.')
                """, (new_id, business_name, owner_name, phone, currency))
                
                conn.commit()
                conn.close()
                
                self.send_json({
                    "success": True,
                    "token": f"user_{new_id}",
                    "user": {
                        "id": new_id,
                        "email": email,
                        "business_name": business_name,
                        "owner_name": owner_name,
                        "currency": currency,
                        "role": role
                    },
                    "message": "Account created successfully!"
                })
            except sqlite3.IntegrityError:
                conn.close()
                self.send_json({"success": False, "error": "An account with this email already exists. Please sign in."}, 400)
            return

        # All other POST endpoints require authenticated user
        if not user_id:
            self.send_json({"success": False, "error": "Unauthorized. Please sign in."}, 401)
            return

        if path == "/api/products":
            name = body.get("name", "").strip()
            category = body.get("category", "General").strip()
            selling_price = float(body.get("selling_price", 0))
            purchase_price = float(body.get("purchase_price", 0))
            stock = float(body.get("stock", 0))
            min_stock = float(body.get("min_stock", 5))
            supplier = body.get("supplier", "").strip()
            sku = body.get("sku", "").strip() or f"SKU-{secrets.token_hex(3).upper()}"
            unit = body.get("unit", "pcs").strip()
            
            if not name or selling_price < 0 or stock < 0:
                self.send_json({"success": False, "error": "Invalid product parameters"}, 400)
                return
                
            prod_id = f"prod_{secrets.token_hex(6)}"
            conn = get_db()
            c = conn.cursor()
            c.execute("""
                INSERT INTO products (id, user_id, name, category, selling_price, purchase_price, stock, min_stock, supplier, sku, unit, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (prod_id, user_id, name, category, selling_price, purchase_price, stock, min_stock, supplier, sku, unit, now))
            conn.commit()
            conn.close()
            
            self.send_json({"success": True, "product_id": prod_id, "message": "Product added successfully"})
            return

        elif path == "/api/products/adjust-stock":
            prod_id = body.get("product_id")
            delta = float(body.get("delta", 0))
            reason = body.get("reason", "Manual adjustment")
            
            if not prod_id:
                self.send_json({"success": False, "error": "Product ID required"}, 400)
                return
                
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT stock, min_stock, name FROM products WHERE id = ? AND user_id = ?", (prod_id, user_id))
            prod = c.fetchone()
            if not prod:
                conn.close()
                self.send_json({"success": False, "error": "Product not found"}, 404)
                return
                
            new_stock = max(0.0, prod['stock'] + delta)
            c.execute("UPDATE products SET stock = ? WHERE id = ? AND user_id = ?", (new_stock, prod_id, user_id))
            conn.commit()
            conn.close()
            
            self.send_json({
                "success": True, 
                "new_stock": new_stock, 
                "is_low_stock": new_stock <= prod['min_stock'],
                "message": f"Stock updated for {prod['name']}"
            })
            return

        elif path == "/api/customers":
            name = body.get("name", "").strip()
            phone = body.get("phone", "").strip()
            email = body.get("email", "").strip()
            notes = body.get("notes", "").strip()
            
            if not name or not phone:
                self.send_json({"success": False, "error": "Name and Phone number are required"}, 400)
                return
                
            cust_id = f"cust_{secrets.token_hex(6)}"
            conn = get_db()
            c = conn.cursor()
            c.execute("""
                INSERT INTO customers (id, user_id, name, phone, email, notes, total_purchases, total_spent, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 0, 0.0, ?)
            """, (cust_id, user_id, name, phone, email, notes, now))
            conn.commit()
            conn.close()
            
            self.send_json({"success": True, "customer_id": cust_id, "message": "Customer added successfully"})
            return

        elif path == "/api/expenses":
            title = body.get("title", "").strip()
            category = body.get("category", "General").strip()
            amount = float(body.get("amount", 0))
            date = body.get("date", datetime.date.today().isoformat())
            notes = body.get("notes", "").strip()
            
            if not title or amount <= 0:
                self.send_json({"success": False, "error": "Valid title and positive amount required"}, 400)
                return
                
            exp_id = f"exp_{secrets.token_hex(6)}"
            conn = get_db()
            c = conn.cursor()
            c.execute("""
                INSERT INTO expenses (id, user_id, title, category, amount, date, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (exp_id, user_id, title, category, amount, date, notes, now))
            conn.commit()
            conn.close()
            
            self.send_json({"success": True, "expense_id": exp_id, "message": "Expense recorded"})
            return

        elif path == "/api/billing/checkout":
            items = body.get("items", [])
            customer_id = body.get("customer_id")
            customer_name = body.get("customer_name", "Walk-in Customer").strip()
            discount = float(body.get("discount", 0.0))
            tax_rate = float(body.get("tax_rate", 0.0))
            payment_method = body.get("payment_method", "Cash")
            notes = body.get("notes", "").strip()
            
            if not items or len(items) == 0:
                self.send_json({"success": False, "error": "Cart is empty"}, 400)
                return
                
            conn = get_db()
            c = conn.cursor()
            
            subtotal = 0.0
            total_cost = 0.0
            processed_items = []
            
            for item in items:
                prod_id = item.get("product_id")
                qty = float(item.get("quantity", 1))
                if qty <= 0:
                    continue
                    
                c.execute("SELECT id, name, selling_price, purchase_price, stock, min_stock, unit FROM products WHERE id = ? AND user_id = ?", (prod_id, user_id))
                prod = c.fetchone()
                if not prod:
                    conn.close()
                    self.send_json({"success": False, "error": f"Product {prod_id} not found"}, 400)
                    return
                    
                unit_price = float(prod['selling_price'])
                cost_price = float(prod['purchase_price'])
                line_total = unit_price * qty
                line_cost = cost_price * qty
                
                subtotal += line_total
                total_cost += line_cost
                
                new_stock = max(0.0, prod['stock'] - qty)
                c.execute("UPDATE products SET stock = ? WHERE id = ? AND user_id = ?", (new_stock, prod_id, user_id))
                
                processed_items.append({
                    "id": f"txi_{secrets.token_hex(6)}",
                    "product_id": prod['id'],
                    "product_name": prod['name'],
                    "unit": prod['unit'],
                    "quantity": qty,
                    "unit_price": unit_price,
                    "purchase_price": cost_price,
                    "total": line_total
                })
                
            tax_amount = round((subtotal - discount) * (tax_rate / 100.0), 2) if tax_rate > 0 else 0.0
            final_total = round(max(0.0, subtotal - discount + tax_amount), 2)
            profit = round(final_total - total_cost, 2)
            
            tx_id = f"tx_{secrets.token_hex(6)}"
            
            c.execute("""
                INSERT INTO transactions (id, user_id, customer_id, customer_name, subtotal, discount, tax, total, profit, payment_method, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (tx_id, user_id, customer_id, customer_name, subtotal, discount, tax_amount, final_total, profit, payment_method, notes, now))
            
            for pi in processed_items:
                c.execute("""
                    INSERT INTO transaction_items (id, transaction_id, product_id, product_name, quantity, unit_price, purchase_price, total)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (pi['id'], tx_id, pi['product_id'], pi['product_name'], pi['quantity'], pi['unit_price'], pi['purchase_price'], pi['total']))
                
            if customer_id:
                c.execute("""
                    UPDATE customers 
                    SET total_purchases = total_purchases + 1,
                        total_spent = total_spent + ?,
                        last_purchase = ?
                    WHERE id = ? AND user_id = ?
                """, (final_total, now, customer_id, user_id))
                
            conn.commit()
            conn.close()
            
            self.send_json({
                "success": True,
                "transaction_id": tx_id,
                "subtotal": subtotal,
                "discount": discount,
                "tax": tax_amount,
                "total": final_total,
                "profit": profit,
                "items": processed_items,
                "customer_name": customer_name,
                "payment_method": payment_method,
                "created_at": now,
                "message": "Bill generated successfully!"
            })
            return

        elif path == "/api/settings":
            business_name = body.get("business_name", "").strip() or "My Local Business"
            owner_name = body.get("owner_name", "").strip()
            phone = body.get("phone", "").strip()
            address = body.get("address", "").strip()
            currency = body.get("currency", "₹").strip()
            tax_rate = float(body.get("tax_rate", 0.0))
            receipt_message = body.get("receipt_message", "Thank you!").strip()
            gemini_api_key = body.get("gemini_api_key", "").strip()
            ai_model = body.get("ai_model", "gemini-2.5-flash").strip()
            
            conn = get_db()
            c = conn.cursor()
            
            if not gemini_api_key:
                c.execute("SELECT gemini_api_key FROM settings WHERE user_id = ?", (user_id,))
                existing = c.fetchone()
                if existing and existing['gemini_api_key']:
                    gemini_api_key = existing['gemini_api_key']
                    
            c.execute("""
                INSERT INTO settings (user_id, business_name, owner_name, phone, address, currency, tax_rate, receipt_message, gemini_api_key, ai_model)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    business_name = excluded.business_name,
                    owner_name = excluded.owner_name,
                    phone = excluded.phone,
                    address = excluded.address,
                    currency = excluded.currency,
                    tax_rate = excluded.tax_rate,
                    receipt_message = excluded.receipt_message,
                    gemini_api_key = excluded.gemini_api_key,
                    ai_model = excluded.ai_model
            """, (user_id, business_name, owner_name, phone, address, currency, tax_rate, receipt_message, gemini_api_key, ai_model))
            
            if '@' in phone:
                phone = ""

            c.execute("UPDATE users SET business_name = ?, owner_name = ?, phone = ?, currency = ? WHERE id = ?", (business_name, owner_name, phone, currency, user_id))
            
            conn.commit()
            conn.close()
            
            self.send_json({"success": True, "message": "Settings saved successfully"})
            return

        elif path == "/api/data/reset-demo":
            conn = get_db()
            c = conn.cursor()
            c.execute("DELETE FROM transaction_items WHERE transaction_id IN (SELECT id FROM transactions WHERE user_id = ?)", (user_id,))
            c.execute("DELETE FROM transactions WHERE user_id = ?", (user_id,))
            c.execute("DELETE FROM products WHERE user_id = ?", (user_id,))
            c.execute("DELETE FROM customers WHERE user_id = ?", (user_id,))
            c.execute("DELETE FROM expenses WHERE user_id = ?", (user_id,))
            c.execute("DELETE FROM settings WHERE user_id = ?", (user_id,))
            conn.commit()
            conn.close()
            
            seed_demo_user()
            self.send_json({"success": True, "message": "Store reset to realistic demo data"})
            return

        elif path == "/api/ai/chat":
            user_message = body.get("message", "").strip()
            if not user_message:
                self.send_json({"success": False, "error": "Message is required"}, 400)
                return
                
            conn = get_db()
            c = conn.cursor()
            
            c.execute("SELECT * FROM settings WHERE user_id = ?", (user_id,))
            settings_row = c.fetchone()
            settings = dict(settings_row) if settings_row else {"currency": "₹", "business_name": "Store", "gemini_api_key": "", "ai_model": "gemini-2.5-flash"}
            
            currency = settings.get("currency", "₹")
            business_name = settings.get("business_name", "My Store")
            gemini_key = settings.get("gemini_api_key", "").strip() or os.environ.get("GEMINI_API_KEY", "")
            ai_model = settings.get("ai_model", "gemini-2.5-flash")
            
            today_str = datetime.date.today().isoformat()
            
            c.execute("""
                SELECT COALESCE(SUM(total), 0) as today_sales, COALESCE(SUM(profit), 0) as today_profit, COUNT(id) as today_orders
                FROM transactions WHERE user_id = ? AND date(created_at) = ?
            """, (user_id, today_str))
            today_metrics = dict(c.fetchone())
            
            c.execute("""
                SELECT COALESCE(SUM(total), 0) as total_sales, COALESCE(SUM(profit), 0) as total_profit, COUNT(id) as total_orders
                FROM transactions WHERE user_id = ?
            """, (user_id,))
            overall_metrics = dict(c.fetchone())
            
            c.execute("""
                SELECT name, category, stock, min_stock, unit, selling_price, supplier
                FROM products WHERE user_id = ? AND stock <= min_stock
                ORDER BY (stock - min_stock) ASC
            """, (user_id,))
            low_stock_items = [dict(r) for r in c.fetchall()]
            
            c.execute("""
                SELECT ti.product_name, SUM(ti.quantity) as qty_sold, SUM(ti.total) as total_revenue
                FROM transaction_items ti
                JOIN transactions t ON ti.transaction_id = t.id
                WHERE t.user_id = ?
                GROUP BY ti.product_name
                ORDER BY qty_sold DESC
                LIMIT 5
            """, (user_id,))
            top_selling = [dict(r) for r in c.fetchall()]
            
            c.execute("""
                SELECT p.name, p.category, p.stock, COALESCE(SUM(ti.quantity), 0) as sold_qty
                FROM products p
                LEFT JOIN transaction_items ti ON p.id = ti.product_id
                WHERE p.user_id = ?
                GROUP BY p.id
                ORDER BY sold_qty ASC, p.stock DESC
                LIMIT 5
            """, (user_id,))
            slow_moving = [dict(r) for r in c.fetchall()]
            
            c.execute("""
                SELECT category, SUM(amount) as total
                FROM expenses WHERE user_id = ?
                GROUP BY category ORDER BY total DESC
            """, (user_id,))
            expenses_breakdown = [dict(r) for r in c.fetchall()]
            
            c.execute("SELECT COUNT(id) as total_customers, COALESCE(AVG(total_spent), 0) as avg_spend FROM customers WHERE user_id = ?", (user_id,))
            cust_summary = dict(c.fetchone())
            
            conn.close()
            
            context_data = {
                "business_name": business_name,
                "currency": currency,
                "today": {
                    "sales": today_metrics["today_sales"],
                    "profit": today_metrics["today_profit"],
                    "orders": today_metrics["today_orders"]
                },
                "overall": {
                    "sales": overall_metrics["total_sales"],
                    "profit": overall_metrics["total_profit"],
                    "orders": overall_metrics["total_orders"]
                },
                "low_stock_items": low_stock_items,
                "top_selling": top_selling,
                "slow_moving": slow_moving,
                "expenses_by_category": expenses_breakdown,
                "customers_count": cust_summary["total_customers"]
            }
            
            ai_response_text = None
            if gemini_key:
                try:
                    system_instruction = f"""
You are the AI Business Co-Pilot for a local retail shop / small business named "{business_name}".
Your user is a local shop owner who appreciates clear, direct, practical, and highly actionable advice.
Always format currency amounts using {currency}.

CURRENT BUSINESS DATA (REAL TIME):
- Today's Sales: {currency}{today_metrics['today_sales']:,.2f} ({today_metrics['today_orders']} orders)
- Today's Estimated Profit: {currency}{today_metrics['today_profit']:,.2f}
- Overall Sales: {currency}{overall_metrics['total_sales']:,.2f} | Overall Profit: {currency}{overall_metrics['total_profit']:,.2f}
- Low Stock Products ({len(low_stock_items)} items): {json.dumps(low_stock_items)}
- Top 5 Best-Selling Items: {json.dumps(top_selling)}
- Slow-Moving / High-Stock Items: {json.dumps(slow_moving)}
- Expense Breakdown: {json.dumps(expenses_breakdown)}
- Total Registered Customers: {cust_summary['total_customers']}

RULES:
1. Ground every answer strictly in the real business numbers above. DO NOT invent fake numbers.
2. Keep answers concise, friendly, and structured (use bullet points and bold highlights).
3. Always include 1 practical recommendation / action step that the owner can take right now.
"""
                    gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/{ai_model}:generateContent?key={gemini_key}"
                    payload = {
                        "contents": [
                            {"role": "user", "parts": [{"text": f"System Context:\n{system_instruction}\n\nUser Question: {user_message}"}]}
                        ],
                        "generationConfig": {
                            "temperature": 0.2,
                            "maxOutputTokens": 800
                        }
                    }
                    
                    req = urllib.request.Request(
                        gemini_url,
                        data=json.dumps(payload).encode('utf-8'),
                        headers={"Content-Type": "application/json"}
                    )
                    
                    with urllib.request.urlopen(req, timeout=12) as response:
                        res_body = json.loads(response.read().decode('utf-8'))
                        ai_response_text = res_body['candidates'][0]['content']['parts'][0]['text']
                except Exception as e:
                    print(f"Gemini API call error: {e}", file=sys.stderr)
                    ai_response_text = None
                    
            if not ai_response_text:
                q = user_message.lower()
                
                if "restock" in q or "low stock" in q or "reorder" in q or ("stock" in q and "which" in q):
                    if low_stock_items:
                        items_str = "\n".join([f"• **{item['name']}**: Only **{item['stock']} {item.get('unit','pcs')}** left (Minimum alert set at {item['min_stock']}). Supplier: {item.get('supplier','Local')}" for item in low_stock_items])
                        ai_response_text = f"""### ⚠️ Restock Recommendations

You have **{len(low_stock_items)} items** running below safety levels:

{items_str}

**💡 Action Step:** Contact your suppliers today to place orders for these fast-moving items before they run completely out of stock."""
                    else:
                        ai_response_text = f"""### ✅ Healthy Stock Levels
All your products are currently above their minimum threshold. No urgent restocks needed right now!

**💡 Action Step:** Check your slow-moving inventory to consider running a weekend combo discount."""

                elif "best" in q or "top" in q or "popular" in q or "selling most" in q:
                    if top_selling:
                        items_str = "\n".join([f"{i+1}. **{item['product_name']}** — **{item['qty_sold']} units** sold ({currency}{item['total_revenue']:,.2f} revenue)" for i, item in enumerate(top_selling)])
                        ai_response_text = f"""### 🏆 Your Best-Selling Products

Based on your sales records:

{items_str}

**💡 Action Step:** Keep these popular items placed prominently near your store entrance or billing counter to maximize impulse purchases."""
                    else:
                        ai_response_text = f"No sales data recorded yet. Start billing items to identify your top sellers!"

                elif "slow" in q or "dead stock" in q or "not selling" in q:
                    if slow_moving:
                        items_str = "\n".join([f"• **{item['name']}** ({item['category']}): Stock **{item['stock']}**, sold only **{item['sold_qty']}** recently." for item in slow_moving[:4]])
                        ai_response_text = f"""### 📦 Slow-Moving Inventory

These items have high stock compared to sales:

{items_str}

**💡 Action Step:** Bundle slow-moving products with best-sellers at a 5-10% combo discount to free up shelf space and cash flow."""

                elif "today" in q or "sell today" in q or "today's sale" in q:
                    ai_response_text = f"""### 📊 Today's Performance Summary

• **Today's Revenue:** **{currency}{today_metrics['today_sales']:,.2f}**
• **Today's Estimated Profit:** **{currency}{today_metrics['today_profit']:,.2f}**
• **Orders Completed:** **{today_metrics['today_orders']} bills**

**💡 Action Step:** Your average order value today is **{currency}{(today_metrics['today_sales']/today_metrics['today_orders']):,.2f}** per customer. Upsell small items at checkout to grow your basket size.""" if today_metrics['today_orders'] > 0 else f"No transactions have been recorded yet today. Open the Billing tab to create bills for incoming customers."

                elif "profit" in q or "margin" in q:
                    margin_pct = round((overall_metrics['total_profit'] / overall_metrics['total_sales'] * 100), 1) if overall_metrics['total_sales'] > 0 else 0
                    ai_response_text = f"""### 💰 Profit & Margins Overview

• **Today's Estimated Profit:** **{currency}{today_metrics['today_profit']:,.2f}**
• **Total Gross Profit to Date:** **{currency}{overall_metrics['total_profit']:,.2f}** (on {currency}{overall_metrics['total_sales']:,.2f} total revenue)
• **Average Profit Margin:** **{margin_pct}%**

**💡 Action Step:** Review high-margin categories (like personal care or snacks) and negotiate volume discounts with suppliers on top staple items."""

                elif "spend" in q or "expense" in q or "cost" in q:
                    if expenses_breakdown:
                        exp_str = "\n".join([f"• **{exp['category']}**: {currency}{exp['total']:,.2f}" for exp in expenses_breakdown])
                        ai_response_text = f"""### 💸 Expense & Cost Analysis

Here is where your money is going:

{exp_str}

**💡 Action Step:** Audit recurring utility and supply expenses monthly to find potential savings."""
                    else:
                        ai_response_text = f"You haven't logged any store expenses yet. Use the Analytics & Expenses section to record rent, power, and logistics costs."

                elif "focus" in q or "advice" in q or "recommend" in q:
                    focus_points = []
                    if low_stock_items:
                        focus_points.append(f"1. **Restock {len(low_stock_items)} low-stock items** ({', '.join([i['name'].split()[0] for i in low_stock_items[:2]])})")
                    if today_metrics['today_orders'] == 0:
                        focus_points.append("2. **Kickstart sales today** by following up with your top customers via phone or WhatsApp")
                    else:
                        focus_points.append(f"2. **Maintain sales momentum** — currently at {currency}{today_metrics['today_sales']:,.2f} across {today_metrics['today_orders']} orders")
                    focus_points.append("3. **Promote combo deals** on slow-moving inventory to recover tied-up capital")
                    
                    ai_response_text = f"""### 🎯 Priority Focus for {business_name}

Here is what you should prioritize today:

{chr(10).join(focus_points)}

**💡 Action Step:** Open the POS Billing tab for fast walk-in checkouts."""

                else:
                    ai_response_text = f"""### 🤖 AI Business Co-Pilot Insights for {business_name}

I analyzed your live business database:
• **Today's Sales:** {currency}{today_metrics['today_sales']:,.2f} ({today_metrics['today_orders']} orders)
• **Low-Stock Alert:** **{len(low_stock_items)} products** need reordering.
• **Top Seller:** **{top_selling[0]['product_name'] if top_selling else 'N/A'}**

**💡 Action Step:** Ask me specific questions like *"Which product should I restock?"*, *"What are my best sellers?"*, or *"Where am I spending most money?"* to get tailored advice!"""

            self.send_json({
                "success": True,
                "reply": ai_response_text,
                "context": context_data,
                "used_gemini": bool(gemini_key and ai_response_text)
            })
            return

        self.send_json({"success": False, "error": "Endpoint not found"}, 404)

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self.parse_body()
        user_id = self.get_auth_user_id()
        
        if not user_id:
            self.send_json({"success": False, "error": "Unauthorized"}, 401)
            return
        
        if path.startswith("/api/products/"):
            prod_id = path.split("/")[3]
            name = body.get("name", "").strip()
            category = body.get("category", "General").strip()
            selling_price = float(body.get("selling_price", 0))
            purchase_price = float(body.get("purchase_price", 0))
            stock = float(body.get("stock", 0))
            min_stock = float(body.get("min_stock", 5))
            supplier = body.get("supplier", "").strip()
            sku = body.get("sku", "").strip()
            unit = body.get("unit", "pcs").strip()
            
            if not name or selling_price < 0 or stock < 0:
                self.send_json({"success": False, "error": "Invalid product fields"}, 400)
                return
                
            conn = get_db()
            c = conn.cursor()
            c.execute("""
                UPDATE products 
                SET name = ?, category = ?, selling_price = ?, purchase_price = ?, stock = ?, min_stock = ?, supplier = ?, sku = ?, unit = ?
                WHERE id = ? AND user_id = ?
            """, (name, category, selling_price, purchase_price, stock, min_stock, supplier, sku, unit, prod_id, user_id))
            conn.commit()
            conn.close()
            
            self.send_json({"success": True, "message": "Product updated successfully"})
            return

        elif path.startswith("/api/customers/"):
            cust_id = path.split("/")[3]
            name = body.get("name", "").strip()
            phone = body.get("phone", "").strip()
            email = body.get("email", "").strip()
            notes = body.get("notes", "").strip()
            
            if not name or not phone:
                self.send_json({"success": False, "error": "Name and phone required"}, 400)
                return
                
            conn = get_db()
            c = conn.cursor()
            c.execute("""
                UPDATE customers 
                SET name = ?, phone = ?, email = ?, notes = ?
                WHERE id = ? AND user_id = ?
            """, (name, phone, email, notes, cust_id, user_id))
            conn.commit()
            conn.close()
            
            self.send_json({"success": True, "message": "Customer updated successfully"})
            return

        self.send_json({"success": False, "error": "Not found"}, 404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        user_id = self.get_auth_user_id()
        
        if not user_id:
            self.send_json({"success": False, "error": "Unauthorized"}, 401)
            return
        
        if path.startswith("/api/products/"):
            prod_id = path.split("/")[3]
            conn = get_db()
            c = conn.cursor()
            c.execute("DELETE FROM products WHERE id = ? AND user_id = ?", (prod_id, user_id))
            conn.commit()
            conn.close()
            self.send_json({"success": True, "message": "Product deleted successfully"})
            return

        elif path.startswith("/api/customers/"):
            cust_id = path.split("/")[3]
            conn = get_db()
            c = conn.cursor()
            c.execute("DELETE FROM customers WHERE id = ? AND user_id = ?", (cust_id, user_id))
            conn.commit()
            conn.close()
            self.send_json({"success": True, "message": "Customer deleted successfully"})
            return

        elif path.startswith("/api/expenses/"):
            exp_id = path.split("/")[3]
            conn = get_db()
            c = conn.cursor()
            c.execute("DELETE FROM expenses WHERE id = ? AND user_id = ?", (exp_id, user_id))
            conn.commit()
            conn.close()
            self.send_json({"success": True, "message": "Expense deleted successfully"})
            return

        self.send_json({"success": False, "error": "Not found"}, 404)

def run():
    init_db()
    seed_demo_user()
    web_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(web_dir)
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, BusinessAPIHandler)
    print(f"==================================================", flush=True)
    print(f"🚀 AI LOCAL BUSINESS ASSISTANT SERVER STARTED", flush=True)
    print(f"🔗 Web URL: http://localhost:{PORT}", flush=True)
    print(f"🏢 Database: SQLite ({DB_PATH})", flush=True)
    print(f"==================================================", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...", flush=True)
        httpd.server_close()

if __name__ == "__main__":
    run()
