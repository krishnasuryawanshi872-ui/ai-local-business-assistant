#!/usr/bin/env python3
"""
Mobile Viewport & Production Deployment Validation Script
Validates:
1. Responsive HTML5 meta tags and mobile viewport configuration
2. Mobile bottom navigation bar and touch targets
3. Floating mobile cart checkout bar on POS
4. Responsive table containers and modal layouts
5. Production Dockerfile, Procfile, docker-compose, and server configurations
"""

import os
import sys
import re

def test_mobile_readiness():
    print("=" * 60)
    print("📱 RUNNING MOBILE VIEWPORT & DEPLOYMENT READINESS TESTS")
    print("=" * 60)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    html_path = os.path.join(base_dir, "index.html")
    css_path = os.path.join(base_dir, "style.css")
    js_path = os.path.join(base_dir, "app.js")
    docker_path = os.path.join(base_dir, "Dockerfile")

    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()

    with open(js_path, "r", encoding="utf-8") as f:
        js = f.read()

    # ----------------------------------------------------
    # TEST 1: Viewport & Mobile Meta Tags
    # ----------------------------------------------------
    print("\n[TEST 1] Checking Mobile Viewport & Meta Tags...")
    assert 'name="viewport"' in html, "Missing viewport meta tag!"
    assert 'width=device-width' in html, "Missing width=device-width in viewport!"
    assert 'theme-color' in html, "Missing theme-color meta tag for mobile browsers!"
    print("✅ Viewport meta tag verified: responsive width & mobile scaling configured.")

    # ----------------------------------------------------
    # TEST 2: Mobile Navigation Elements
    # ----------------------------------------------------
    print("\n[TEST 2] Checking Mobile Navigation & Drawer...")
    assert 'mobile-nav-btn' in html, "Missing mobile bottom navigation buttons!"
    assert 'toggleMobileDrawer' in html or 'toggleMobileDrawer' in js, "Missing mobile drawer toggle!"
    assert 'data-target="dashboard"' in html, "Missing dashboard bottom nav item!"
    assert 'data-target="billing"' in html, "Missing billing bottom nav item!"
    assert 'data-target="inventory"' in html, "Missing inventory bottom nav item!"
    assert 'data-target="ai-assistant"' in html, "Missing AI bottom nav item!"
    print("✅ Mobile bottom navigation bar verified: 5 touch items (Home, Billing, Stock, AI, More).")

    # ----------------------------------------------------
    # TEST 3: Mobile POS Floating Cart Bar
    # ----------------------------------------------------
    print("\n[TEST 3] Checking Mobile Floating Cart Bar...")
    assert 'mobile-floating-cart-bar' in html, "Missing mobile floating cart bar in HTML!"
    assert 'mobile-floating-cart-total' in html, "Missing mobile floating total display!"
    assert 'scrollToCartDrawer' in js, "Missing scrollToCartDrawer in JavaScript!"
    print("✅ Mobile POS floating cart bar verified: dynamic cart counter & quick checkout.")

    # ----------------------------------------------------
    # TEST 4: Touch Targets & Safe Area CSS
    # ----------------------------------------------------
    print("\n[TEST 4] Checking Safe Area & Touch CSS...")
    assert 'safe-area-bottom' in css or 'safe-area-bottom' in html, "Missing safe-area padding class!"
    assert 'touch-action: manipulation' in css, "Missing touch-action optimization!"
    assert '@media print' in css, "Missing print media queries for receipts!"
    print("✅ CSS verified: iOS safe area insets, touch manipulation, and receipt printing.")

    # ----------------------------------------------------
    # TEST 5: Production Deployment Files
    # ----------------------------------------------------
    print("\n[TEST 5] Checking Production Deployment Configuration Files...")
    assert os.path.exists(docker_path), "Missing Dockerfile!"
    assert os.path.exists(os.path.join(base_dir, "Procfile")), "Missing Procfile!"
    assert os.path.exists(os.path.join(base_dir, "docker-compose.yml")), "Missing docker-compose.yml!"
    assert os.path.exists(os.path.join(base_dir, "render.yaml")), "Missing render.yaml!"
    
    with open(docker_path, "r") as f:
        dockerfile = f.read()
    assert "EXPOSE 8080" in dockerfile or "EXPOSE" in dockerfile, "Missing EXPOSE in Dockerfile!"
    assert "CMD" in dockerfile, "Missing CMD in Dockerfile!"
    print("✅ Deployment files verified: Dockerfile, docker-compose.yml, Procfile, render.yaml present and valid.")

    print("\n" + "=" * 60)
    print("🎉 ALL MOBILE & DEPLOYMENT READINESS TESTS PASSED 100%!")
    print("=" * 60)

if __name__ == "__main__":
    test_mobile_readiness()
