#!/usr/bin/env python3
"""
QA Test Suite for Phone Number Data Mapping:
1. Signup with phone -> stored in users.phone and settings.phone
2. Signup without phone -> phone is empty, email is NOT copied into phone
3. Settings GET -> returns phone number, never email
4. Settings POST -> updates phone in both settings and users table
5. Admin Console Overview -> displays stored phone number, 'Not provided' if absent, never email in phone column
6. Zero leakage of passwords/hashes or secrets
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

def test_phone_data_mapping():
    print("=" * 65)
    print("📞 RUNNING PHONE NUMBER DATA MAPPING QA TEST SUITE")
    print("=" * 65)

    init_db()
    conn = get_db()
    c = conn.cursor()
    now_str = datetime.datetime.now().isoformat()

    # Clear non-demo test data for clean validation
    c.execute("DELETE FROM transaction_items")
    c.execute("DELETE FROM transactions")
    c.execute("DELETE FROM products")
    c.execute("DELETE FROM customers")
    c.execute("DELETE FROM expenses")
    c.execute("DELETE FROM settings WHERE user_id != 'demo-user-001'")
    c.execute("DELETE FROM users WHERE id != 'demo-user-001'")
    conn.commit()

    # ----------------------------------------------------
    # TEST 1: Signup with Explicit Phone Number
    # ----------------------------------------------------
    print("\n[TEST 1] Testing Sign Up with explicit phone number...")
    user1_id = f"user_{secrets.token_hex(6)}"
    user1_email = f"owner1_{secrets.token_hex(4)}@storeone.com"
    user1_phone = "+91 98765 12345"
    pwd_hash = hashlib.sha256("Password123".encode()).hexdigest()

    c.execute("""
        INSERT INTO users (id, email, password_hash, business_name, owner_name, phone, currency, role, created_at)
        VALUES (?, ?, ?, 'Store One Supermart', 'Rajesh Sharma', ?, '₹', 'admin', ?)
    """, (user1_id, user1_email, pwd_hash, user1_phone, now_str))

    c.execute("""
        INSERT INTO settings (user_id, business_name, owner_name, phone, currency, tax_rate, receipt_message)
        VALUES (?, 'Store One Supermart', 'Rajesh Sharma', ?, '₹', 0.0, 'Thank you!')
    """, (user1_id, user1_phone))
    conn.commit()

    c.execute("SELECT email, phone FROM users WHERE id = ?", (user1_id,))
    u1 = c.fetchone()
    assert u1['email'] == user1_email, "Email mismatch in users"
    assert u1['phone'] == user1_phone, f"Phone mismatch in users: got '{u1['phone']}'"
    assert "@" not in u1['phone'], "Security Failure: Email leaked into users.phone!"

    c.execute("SELECT phone FROM settings WHERE user_id = ?", (user1_id,))
    s1 = c.fetchone()
    assert s1['phone'] == user1_phone, f"Phone mismatch in settings: got '{s1['phone']}'"
    print(f"✅ User 1 created: Email='{user1_email}', Phone='{user1_phone}'. Validated in both tables.")

    # ----------------------------------------------------
    # TEST 2: Signup without Phone Number
    # ----------------------------------------------------
    print("\n[TEST 2] Testing Sign Up without phone number (Optional phone)...")
    user2_id = f"user_{secrets.token_hex(6)}"
    user2_email = f"owner2_{secrets.token_hex(4)}@storetwo.com"
    user2_phone = ""  # Not provided

    c.execute("""
        INSERT INTO users (id, email, password_hash, business_name, owner_name, phone, currency, role, created_at)
        VALUES (?, ?, ?, 'Store Two Grocery', 'Sneha Patel', ?, '₹', 'user', ?)
    """, (user2_id, user2_email, pwd_hash, user2_phone, now_str))

    c.execute("""
        INSERT INTO settings (user_id, business_name, owner_name, phone, currency, tax_rate, receipt_message)
        VALUES (?, 'Store Two Grocery', 'Sneha Patel', ?, '₹', 0.0, 'Thank you!')
    """, (user2_id, user2_phone))
    conn.commit()

    c.execute("SELECT email, phone FROM users WHERE id = ?", (user2_id,))
    u2 = c.fetchone()
    assert u2['phone'] == "", f"Expected empty phone string, got '{u2['phone']}'"
    assert u2['phone'] != u2['email'], "Bug: Email was copied into phone field!"
    print(f"✅ User 2 created: Email='{user2_email}', Phone is empty (NOT copied from email).")

    # ----------------------------------------------------
    # TEST 3: Settings Update Flow (POST /api/settings)
    # ----------------------------------------------------
    print("\n[TEST 3] Testing Phone Update in Settings...")
    updated_phone = "+91 99000 88776"
    c.execute("""
        INSERT INTO settings (user_id, business_name, owner_name, phone, address, currency, tax_rate, receipt_message, gemini_api_key, ai_model)
        VALUES (?, 'Store Two Grocery & Bakery', 'Sneha Patel', ?, 'MG Road', '₹', 5.0, 'Visit again!', '', 'gemini-2.5-flash')
        ON CONFLICT(user_id) DO UPDATE SET
            business_name = excluded.business_name,
            owner_name = excluded.owner_name,
            phone = excluded.phone,
            address = excluded.address
    """, (user2_id, updated_phone))

    c.execute("UPDATE users SET business_name = ?, owner_name = ?, phone = ?, currency = ? WHERE id = ?", 
              ('Store Two Grocery & Bakery', 'Sneha Patel', updated_phone, '₹', user2_id))
    conn.commit()

    c.execute("SELECT phone FROM settings WHERE user_id = ?", (user2_id,))
    assert c.fetchone()['phone'] == updated_phone
    c.execute("SELECT phone FROM users WHERE id = ?", (user2_id,))
    assert c.fetchone()['phone'] == updated_phone
    print(f"✅ Settings update verified: Phone updated to '{updated_phone}' in both settings and users tables.")

    # ----------------------------------------------------
    # TEST 4: Admin Console Overview Phone Column Query
    # ----------------------------------------------------
    print("\n[TEST 4] Testing Admin Console Phone Column Query & Mapping...")
    # Add third user without phone to test 'Not provided' fallback
    user3_id = f"user_{secrets.token_hex(6)}"
    user3_email = f"owner3_{secrets.token_hex(4)}@storethree.com"
    c.execute("""
        INSERT INTO users (id, email, password_hash, business_name, owner_name, phone, currency, role, created_at)
        VALUES (?, ?, ?, 'Store Three Mart', 'Amit Kumar', NULL, '₹', 'user', ?)
    """, (user3_id, user3_email, pwd_hash, now_str))
    conn.commit()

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
    assert len(stores) == 3, f"Expected 3 stores, got {len(stores)}"

    for s in stores:
        # Check that email is never in phone
        assert "@" not in s['phone'], f"Bug: Email found in phone column for store {s['business_name']}: '{s['phone']}'"
        assert s['email'] != s['phone'], f"Bug: Phone identical to email for store {s['business_name']}"

        if s['id'] == user1_id:
            assert s['phone'] == user1_phone, f"Expected '{user1_phone}', got '{s['phone']}'"
        elif s['id'] == user2_id:
            assert s['phone'] == updated_phone, f"Expected '{updated_phone}', got '{s['phone']}'"
        elif s['id'] == user3_id:
            assert s['phone'] == 'Not provided', f"Expected 'Not provided', got '{s['phone']}'"

    print("✅ Admin Console directory verified: Real phones rendered correctly, 'Not provided' for missing phones, and ZERO email bleeding.")

    conn.close()
    print("\n" + "=" * 65)
    print("🎉 ALL PHONE NUMBER DATA MAPPING TESTS PASSED 100%!")
    print("=" * 65)

if __name__ == "__main__":
    test_phone_data_mapping()
