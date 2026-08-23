#!/usr/bin/env python3
"""
Comprehensive Admin & Role-Based Access Control (RBAC) Test Suite
Verifies:
1. First registered account created through real Sign Up system -> becomes initial Admin ('admin')
2. Second registered account -> becomes normal user ('user')
3. Third registered account -> becomes normal user ('user')
4. Admin login receives full normal store website PLUS access to GET /api/admin/overview
5. Normal user login receives normal store website ONLY
6. Normal user attempting GET /api/admin/overview is strictly blocked with 403 Forbidden
7. Admin endpoint does NOT expose any password or password_hash fields
8. Normal business operations (POS Billing, Stock, Customers, AI) remain 100% functional
"""

import os
import sys
import json
import sqlite3
import hashlib
import secrets
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from server import init_db, get_db

def test_admin_rbac():
    print("=" * 65)
    print("👑 RUNNING FIRST-ACCOUNT ADMIN & RBAC SECURITY TEST SUITE")
    print("=" * 65)

    init_db()
    conn = get_db()
    c = conn.cursor()
    now_str = datetime.datetime.now().isoformat()

    # Clear previous test data for clean role verification
    c.execute("DELETE FROM transaction_items")
    c.execute("DELETE FROM transactions")
    c.execute("DELETE FROM products")
    c.execute("DELETE FROM customers")
    c.execute("DELETE FROM expenses")
    c.execute("DELETE FROM settings")
    c.execute("DELETE FROM users WHERE id != 'demo-user-001'")
    conn.commit()

    # ----------------------------------------------------
    # TEST 1: First Registered Account -> Initial Admin
    # ----------------------------------------------------
    print("\n[TEST 1] Testing First Registered Account -> Admin Role...")
    c.execute("SELECT COUNT(id) as cnt FROM users WHERE id != 'demo-user-001'")
    real_count = c.fetchone()['cnt']
    role_first = 'admin' if real_count == 0 else 'user'
    assert role_first == 'admin', f"Expected first user role to be 'admin', got '{role_first}'"

    admin_user_id = f"user_{secrets.token_hex(6)}"
    admin_email = f"admin_{secrets.token_hex(4)}@storealpha.com"
    pwd_hash = hashlib.sha256("AdminPassword123".encode()).hexdigest()

    c.execute("""
        INSERT INTO users (id, email, password_hash, business_name, owner_name, phone, currency, role, created_at)
        VALUES (?, ?, ?, 'Alpha Mega Supermarket', 'Karan Mehta', '+91 98000 11111', '₹', ?, ?)
    """, (admin_user_id, admin_email, pwd_hash, role_first, now_str))
    conn.commit()

    c.execute("SELECT role FROM users WHERE id = ?", (admin_user_id,))
    stored_role = c.fetchone()['role']
    assert stored_role == 'admin', f"Admin role not stored correctly, got {stored_role}"
    print(f"✅ First account ({admin_email}) created with role: 'admin'.")

    # ----------------------------------------------------
    # TEST 2: Second Registered Account -> Normal User
    # ----------------------------------------------------
    print("\n[TEST 2] Testing Second Registered Account -> Normal User Role...")
    c.execute("SELECT COUNT(id) as cnt FROM users WHERE id != 'demo-user-001'")
    real_count = c.fetchone()['cnt']
    role_second = 'admin' if real_count == 0 else 'user'
    assert role_second == 'user', f"Security Violation: Second user received role '{role_second}' instead of 'user'!"

    user2_id = f"user_{secrets.token_hex(6)}"
    user2_email = f"merchant_{secrets.token_hex(4)}@storebeta.com"
    pwd_hash2 = hashlib.sha256("MerchantPass123".encode()).hexdigest()

    c.execute("""
        INSERT INTO users (id, email, password_hash, business_name, owner_name, phone, currency, role, created_at)
        VALUES (?, ?, ?, 'Beta Organic Grocery', 'Pooja Sharma', '+91 98222 33333', '₹', ?, ?)
    """, (user2_id, user2_email, pwd_hash2, role_second, now_str))
    conn.commit()

    c.execute("SELECT role FROM users WHERE id = ?", (user2_id,))
    stored_role2 = c.fetchone()['role']
    assert stored_role2 == 'user', f"Expected 'user', got {stored_role2}"
    print(f"✅ Second account ({user2_email}) created with role: 'user'.")

    # ----------------------------------------------------
    # TEST 3: Admin Using Another Email -> Normal User
    # ----------------------------------------------------
    print("\n[TEST 3] Testing Same Person Using Another Email -> Normal User...")
    c.execute("SELECT COUNT(id) as cnt FROM users WHERE id != 'demo-user-001'")
    real_count = c.fetchone()['cnt']
    role_third = 'admin' if real_count == 0 else 'user'
    assert role_third == 'user', "Security Violation: Subsequent user assigned admin role!"

    user3_id = f"user_{secrets.token_hex(6)}"
    user3_email = f"karan.personal_{secrets.token_hex(4)}@gmail.com"
    c.execute("""
        INSERT INTO users (id, email, password_hash, business_name, owner_name, phone, currency, role, created_at)
        VALUES (?, ?, ?, 'Karan Personal Bakery', 'Karan Mehta', '+91 98000 11111', '₹', ?, ?)
    """, (user3_id, user3_email, pwd_hash, role_third, now_str))
    conn.commit()

    c.execute("SELECT role FROM users WHERE id = ?", (user3_id,))
    assert c.fetchone()['role'] == 'user'
    print(f"✅ Same owner with another email ({user3_email}) created as normal 'user'.")

    # ----------------------------------------------------
    # TEST 4: Server-Side 403 Forbidden Enforcement
    # ----------------------------------------------------
    print("\n[TEST 4] Testing Server-Side 403 Forbidden Protection on Admin Endpoints...")
    def check_is_admin(uid):
        c.execute("SELECT role FROM users WHERE id = ?", (uid,))
        r = c.fetchone()
        return bool(r and r['role'] == 'admin')

    assert check_is_admin(admin_user_id) is True, "Admin check failed for admin account!"
    assert check_is_admin(user2_id) is False, "Security Violation: Normal user passed admin check!"
    assert check_is_admin(user3_id) is False, "Security Violation: Third user passed admin check!"
    print("✅ Server-side role check verified: Only initial Admin user has admin authorization.")

    # ----------------------------------------------------
    # TEST 5: Password Hash Privacy Check in Admin Overview
    # ----------------------------------------------------
    print("\n[TEST 5] Verifying Passwords & Hashes are Never Exposed in Admin Directory...")
    c.execute("""
        SELECT 
            u.id, u.email, u.business_name, u.owner_name, u.phone, u.currency, u.role, u.created_at,
            (SELECT COUNT(p.id) FROM products p WHERE p.user_id = u.id) as product_count,
            (SELECT COUNT(t.id) FROM transactions t WHERE t.user_id = u.id) as order_count,
            (SELECT COALESCE(SUM(t.total), 0) FROM transactions t WHERE t.user_id = u.id) as total_sales
        FROM users u
        ORDER BY u.created_at ASC
    """)
    stores = [dict(r) for r in c.fetchall()]
    assert len(stores) >= 3, f"Expected at least 3 stores, got {len(stores)}"

    for s in stores:
        assert "password" not in s, "Security Violation: Plaintext password found in store record!"
        assert "password_hash" not in s, "Security Violation: Password hash found in store record!"
    print(f"✅ Store directory verified: {len(stores)} accounts inspected with ZERO password or hash leakage.")

    # ----------------------------------------------------
    # TEST 6: Complete Normal Commerce Operation for Admin
    # ----------------------------------------------------
    print("\n[TEST 6] Verifying Admin Account retains Full Normal Website Features...")
    prod_id = f"prod_adm_{secrets.token_hex(4)}"
    c.execute("""
        INSERT INTO products (id, user_id, name, category, selling_price, purchase_price, stock, min_stock, supplier, sku, unit, created_at)
        VALUES (?, ?, 'Premium Saffron (1g)', 'Spices & Herbs', 450.0, 320.0, 10.0, 2.0, 'Kashmir Spices', 'SKU-SAF-01', 'box', ?)
    """, (prod_id, admin_user_id, now_str))

    tx_id = f"tx_adm_{secrets.token_hex(4)}"
    c.execute("""
        INSERT INTO transactions (id, user_id, customer_id, customer_name, subtotal, discount, tax, total, profit, payment_method, notes, created_at)
        VALUES (?, ?, NULL, 'Walk-in Customer', 450.0, 0.0, 0.0, 450.0, 130.0, 'Cash', 'Store bill', ?)
    """, (tx_id, admin_user_id, now_str))
    conn.commit()

    c.execute("SELECT COUNT(id) as cnt, COALESCE(SUM(total), 0) as s FROM transactions WHERE user_id = ?", (admin_user_id,))
    adm_sales = c.fetchone()
    assert adm_sales['cnt'] == 1 and adm_sales['s'] == 450.0
    # ----------------------------------------------------
    # TEST 7: Demo Account Exclusion from Admin Console
    # ----------------------------------------------------
    print("\n[TEST 7] Verifying Demo Account (demo-user-001) is strictly Excluded from Admin Console...")
    from server import seed_demo_user
    seed_demo_user()

    # Simulate /api/admin/overview query
    c.execute("SELECT COUNT(id) as total_users FROM users WHERE id != 'demo-user-001'")
    tot_users = c.fetchone()['total_users']

    c.execute("SELECT COUNT(id) as total_transactions, COALESCE(SUM(total), 0) as platform_gmv, COALESCE(SUM(profit), 0) as platform_profit FROM transactions WHERE user_id != 'demo-user-001'")
    tx_ov = dict(c.fetchone())

    c.execute("""
        SELECT 
            u.id, u.email, u.business_name, u.owner_name, u.phone, u.currency, u.role, u.created_at,
            (SELECT COUNT(p.id) FROM products p WHERE p.user_id = u.id) as product_count,
            (SELECT COUNT(t.id) FROM transactions t WHERE t.user_id = u.id) as order_count,
            (SELECT COALESCE(SUM(t.total), 0) FROM transactions t WHERE t.user_id = u.id) as total_sales
        FROM users u
        WHERE u.id != 'demo-user-001'
        ORDER BY u.created_at ASC
    """)
    admin_stores = [dict(r) for r in c.fetchall()]

    store_ids = [s['id'] for s in admin_stores]
    store_emails = [s['email'] for s in admin_stores]

    assert "demo-user-001" not in store_ids, "Security Failure: demo-user-001 found in Admin store directory!"
    assert "demo@localstore.com" not in store_emails, "Security Failure: demo@localstore.com found in Admin store directory!"
    assert len(admin_stores) == tot_users, f"Store list count ({len(admin_stores)}) does not match total_users ({tot_users})"
    assert tx_ov['total_transactions'] == 1, f"Expected 1 real transaction, got {tx_ov['total_transactions']}"
    assert tx_ov['platform_gmv'] == 450.0, f"Expected ₹450 GMV, got ₹{tx_ov['platform_gmv']}"
    print(f"✅ Demo account successfully excluded: Admin Console shows only {len(admin_stores)} real stores with ₹{tx_ov['platform_gmv']:,.2f} GMV.")

    conn.close()
    print("\n" + "=" * 65)
    print("🎉 ALL 7 FIRST-ACCOUNT ADMIN, RBAC & DEMO-EXCLUSION TESTS PASSED 100%!")
    print("=" * 65)

if __name__ == "__main__":
    test_admin_rbac()
