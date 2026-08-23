# 🚀 Production Cloud Deployment Guide - AI LOCAL BUSINESS ASSISTANT

This guide walks you through deploying **AI Local Business Assistant** to a public cloud platform to get a live **HTTPS URL** accessible from Android phones, iPhones, tablets, MacBooks, and Windows PCs anywhere in the world.

---

## 🌟 Option 1: 1-Click Free Deployment on Render.com (Recommended)

Render provides free cloud hosting with **automatic HTTPS/SSL certificates** and free PostgreSQL databases.

### Steps to Deploy:
1. **Create a GitHub Repository**:
   - Create a new repository on [GitHub](https://github.com/new) (e.g. `ai-local-business-assistant`).
   - Push this codebase to your repository:
     ```bash
     git init
     git add .
     git commit -m "Deploy AI Local Business Assistant"
     git branch -M main
     git remote add origin https://github.com/YOUR_USERNAME/ai-local-business-assistant.git
     git push -u origin main
     ```

2. **Deploy on Render**:
   - Go to [dashboard.render.com](https://dashboard.render.com/) and sign in with GitHub.
   - Click **New + $\rightarrow$ Blueprint** (or **New + $\rightarrow$ Web Service**).
   - Select your repository. Render will automatically detect `render.yaml` and configure:
     - **Runtime:** Python 3
     - **Build Command:** `chmod +x server.py`
     - **Start Command:** `python3 server.py`
   - Click **Apply / Create Web Service**.

3. **Your Live HTTPS URL**:
   - Within 1–2 minutes, Render will provision your app and give you a global public HTTPS URL:
     ```
     https://ai-local-business-assistant.onrender.com
     ```
   - You can open this link from any smartphone, laptop, or tablet.

---

## 🚆 Option 2: Railway.app (Instant Docker Deploy)

1. Go to [railway.app](https://railway.app/) and click **Start a New Project**.
2. Select **Deploy from GitHub repo**.
3. Choose your repository. Railway will automatically build the `Dockerfile` and provision your public HTTPS domain:
   ```
   https://ai-local-biz-production.up.railway.app
   ```

---

## 🪽 Option 3: Fly.io CLI

If you use Fly.io:
```bash
fly launch --name ai-local-biz
fly deploy
```
Your app will be live at:
```
https://ai-local-biz.fly.dev
```

---

## 🛡️ Production Security & Multi-Tenancy Architecture

1. **Gemini API Key Security**:
   - Set `GEMINI_API_KEY` as a secret environment variable in your cloud dashboard (Render/Railway/Fly).
   - The key is **never sent to frontend JavaScript or exposed in browser network requests**. All AI grounding happens securely on the backend server.

2. **Multi-Tenancy & Data Isolation**:
   - Every store owner account is isolated by unique user IDs and encrypted token hashes.
   - Store owners cannot view or modify other businesses' products, customers, bills, or metrics.

3. **Database Persistence**:
   - Works seamlessly with both **SQLite** and **PostgreSQL** via `DATABASE_URL` environment variable.
