# Local Development Setup (Without Secret Manager) 🚀

For **local development only**, you can skip Secret Manager and use a local `client_secret.json` file.

---

## 🎯 Quick Start (Local Development)

### Step 1: Get OAuth Credentials

1. Go to [Google Cloud Console → Credentials](https://console.cloud.google.com/apis/credentials)
2. Click **Create Credentials** → **OAuth 2.0 Client ID**
3. Configure OAuth consent screen (if needed)
4. Create OAuth Client:
   - Application type: **Web application**
   - Authorized redirect URIs: `http://localhost:8501`
5. **Download** the JSON file (named `client_secret_XXXXX.json`)

### Step 2: Place Credentials in Project

```bash
# Rename and move the downloaded file to project root
mv ~/Downloads/client_secret_*.json ./client_secret.json

# Verify it's there
ls -la client_secret.json
```

**Important**: The file MUST be named `client_secret.json` and placed in the project root directory.

### Step 3: Configure Environment

```bash
# Copy example env
cp .env.example .env

# Edit .env (minimal config for local dev)
nano .env
```

**Minimal `.env` for local development:**

```env
# Google Cloud Configuration
GOOGLE_CLOUD_PROJECT=avisia-analytics
GOOGLE_CLOUD_REGION=europe-west1
GCS_BUCKET_NAME=avisia-tracking-gov-agent

# BigQuery Configuration
BQ_DATASET_ID=analytics_271196011
BQ_TABLE_PATTERN=events_*

# OAuth 2.0 Configuration (local file will be used automatically)
OAUTH_REDIRECT_URI=http://localhost:8501

# GenAI Configuration
GENAI_MODEL=gemini-2.5-flash
GENAI_LOCATION=europe-west1

# Application Settings
APP_ENV=development
LOG_LEVEL=INFO
```

**Note**: You don't need `OAUTH_CLIENT_SECRET_NAME` for local development!

### Step 4: Install Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (macOS/Linux)
source venv/bin/activate

# Install
pip install -r requirements.txt
```

### Step 5: Run Application

```bash
streamlit run app.py
```

Visit: [http://localhost:8501](http://localhost:8501)

---

## 🔄 How It Works (Automatic Fallback)

The application **automatically** tries credentials in this order:

```
1. ⚙️  Check if use_local_file=True is set
   └─> YES: Use client_secret.json

2. ☁️  Try Secret Manager (production)
   └─> SUCCESS: Use Secret Manager credentials
   └─> FAIL: ⬇️ Fallback to step 3

3. 📁 Try local client_secret.json (development)
   └─> SUCCESS: Use local file
   └─> FAIL: ❌ Show error with instructions
```

**Result**: You don't need Secret Manager for local development! Just place `client_secret.json` in the project root.

---

## 📁 Project Structure (Local Dev)

```
avisia-tracking-gov-agent/
├── client_secret.json          ← Your OAuth credentials (gitignored)
├── .env                        ← Your configuration (gitignored)
├── app.py                      ← Run this
├── requirements.txt
└── ...
```

---

## ✅ Verification Checklist

Before running the app:

- [ ] `client_secret.json` exists in project root
- [ ] `.env` file is configured
- [ ] Virtual environment is activated
- [ ] Dependencies are installed (`pip list` shows google-* packages)
- [ ] GCP APIs are enabled (at minimum: Vertex AI, Storage, BigQuery)

---

## 🚫 What You DON'T Need for Local Dev

- ❌ Secret Manager API
- ❌ Secret Manager setup
- ❌ `gcloud secrets create` command
- ❌ Production deployment configuration

---

## 🔐 Security Notes

### For Local Development:
- ✅ `client_secret.json` is in `.gitignore` (won't be committed)
- ✅ Only you have access to it
- ✅ Perfect for testing and development

### ⚠️ Important Warnings:
- ❌ **Never** commit `client_secret.json` to git
- ❌ **Never** share this file publicly
- ❌ **Never** deploy to production with local file

---

## 🚀 Moving to Production

When you're ready to deploy to Cloud Run or share with team:

### Option 1: Use Secret Manager (Recommended)

```bash
# Store credentials in Secret Manager
gcloud secrets create oauth-client-credentials \
  --data-file=client_secret.json \
  --project=avisia-analytics

# Deploy to Cloud Run (credentials come from Secret Manager)
gcloud run deploy tracking-gov-agent \
  --image gcr.io/avisia-analytics/tracking-gov-agent \
  --region europe-west1
```

### Option 2: Environment Variables (Alternative)

```bash
# Set OAuth config as environment variables in Cloud Run
gcloud run deploy tracking-gov-agent \
  --set-env-vars OAUTH_CLIENT_ID=xxx,OAUTH_CLIENT_SECRET=yyy
```

---

## 🐛 Troubleshooting

### "client_secret.json not found"

```bash
# Check if file exists
ls -la client_secret.json

# If not, download from GCP Console and place in root
mv ~/Downloads/client_secret_*.json ./client_secret.json
```

### "Invalid redirect URI"

Make sure your OAuth client has this exact redirect URI:
```
http://localhost:8501
```

Go to [GCP Console](https://console.cloud.google.com/apis/credentials) to verify.

### "Permission denied" errors

```bash
# Authenticate with gcloud
gcloud auth application-default login

# Verify you have access to the project
gcloud config get-value project
```

### "Secret Manager access denied" (you can ignore this!)

If you see warnings about Secret Manager in the logs, that's fine! The app will automatically fallback to the local file.

---

## 💡 Tips

### Tip 1: Use Development Mode Explicitly

If you want to force local file usage (skip Secret Manager check):

```python
# In your code (not needed normally)
from src.auth.oauth_handler import OAuthHandler

handler = OAuthHandler(use_local_file=True)
```

### Tip 2: Multiple Environments

```bash
# Development
cp .env.example .env.dev
# Edit for local settings

# Production (when ready)
cp .env.example .env.prod
# Edit for production settings

# Switch between them
cp .env.dev .env  # Use dev
cp .env.prod .env # Use prod
```

### Tip 3: Check What's Being Used

Look at the logs when you start the app:

```
# Using local file:
✅ "Loaded OAuth credentials from: /path/to/client_secret.json"

# Using Secret Manager:
✅ "Successfully retrieved OAuth credentials from Secret Manager"

# Fallback happened:
⚠️  "Failed to retrieve from Secret Manager"
✅ "Falling back to local client_secret.json file"
```

---

## 📖 Related Documentation

- [README.md](README.md) - Full project documentation
- [SETUP_GUIDE.md](SETUP_GUIDE.md) - Production setup (with Secret Manager)
- [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - Project overview

---

## ❓ FAQ

**Q: Do I need Secret Manager for local development?**
A: No! Just use `client_secret.json` in the project root.

**Q: Will this work in production?**
A: For production, use Secret Manager. Local file approach is for development only.

**Q: Can I share `client_secret.json` with my team?**
A: You can, but it's better to use Secret Manager for team environments.

**Q: What if I accidentally commit `client_secret.json`?**
A: It's in `.gitignore`, so git will ignore it. But if you force-add it, remove it immediately and rotate credentials in GCP Console.

**Q: Can I use both Secret Manager and local file?**
A: Yes! The app will try Secret Manager first, then fallback to local file automatically.

---

**Ready to start?** Just place `client_secret.json` in the project root and run `streamlit run app.py`! 🚀
