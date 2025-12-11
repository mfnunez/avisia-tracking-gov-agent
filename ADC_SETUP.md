# ADC Setup Guide (Simplified!) 🚀

**Application Default Credentials (ADC)** - The simple, standard way to authenticate with Google Cloud.

---

## ✅ One-Time Setup (5 Minutes)

### Step 1: Install gcloud CLI (if not installed)

**Check if installed:**
```bash
gcloud --version
```

**If not installed:**
- Visit: https://cloud.google.com/sdk/docs/install
- Download and install for your OS
- Restart your terminal

---

### Step 2: Authenticate with ADC

**Run this command:**
```bash
gcloud auth application-default login
```

**What happens:**
1. Opens your browser
2. Select your Gmail account
3. Grant permissions
4. Credentials saved locally ✅

**That's it!** All GCP tools now automatically use these credentials.

---

### Step 3: Set Default Project (Optional)

```bash
# Set your default GCP project
gcloud config set project avisia-analytics

# Verify
gcloud config get-value project
```

---

## 🎯 Run the Application

```bash
# Navigate to project
cd avisia-tracking-gov-agent

# Activate venv (if using one)
venv\Scripts\activate  # Windows
source venv/bin/activate  # macOS/Linux

# Run Streamlit
streamlit run app.py
```

Visit: http://localhost:8501

The app will automatically detect your ADC credentials! ✅

---

## 🔍 Verify Authentication

```bash
# Check current account
gcloud auth list

# Check ADC status
gcloud auth application-default print-access-token
```

---

## 🐛 Troubleshooting

### "gcloud command not found"
**Solution:** Install gcloud CLI from https://cloud.google.com/sdk/docs/install

### "App shows not authenticated"
**Solution:**
```bash
# Re-authenticate
gcloud auth application-default login

# Then refresh the Streamlit app (press R or reload)
```

### "Permission denied" errors
**Solution:**
```bash
# Make sure you have access to the project
gcloud projects list

# Set the correct project
gcloud config set project YOUR_PROJECT_ID
```

### "Quota exceeded" errors
**Solution:** Check your GCP project has:
- Vertex AI API enabled
- Cloud Storage API enabled
- BigQuery API enabled
- Dataplex API enabled

```bash
# Enable all required APIs
gcloud services enable aiplatform.googleapis.com
gcloud services enable storage.googleapis.com
gcloud services enable bigquery.googleapis.com
gcloud services enable dataplex.googleapis.com
```

---

## 🚀 Production Deployment

When deploying to Cloud Run, Compute Engine, or other GCP services:

**No ADC login needed!** The service account is used automatically.

Just make sure your service account has the necessary IAM roles:
- `roles/aiplatform.user`
- `roles/storage.objectAdmin`
- `roles/bigquery.dataViewer`
- `roles/dataplex.dataScanAdmin`

---

## 📊 Comparison: ADC vs OAuth

| Feature | ADC (Current) | OAuth (Old) |
|---------|---------------|-------------|
| Setup | ✅ One command | ❌ Complex (client ID, redirect, etc.) |
| Maintenance | ✅ None | ❌ Credential rotation |
| Production | ✅ Auto (service account) | ⚠️ Needs setup |
| Standard GCP | ✅ Yes | ❌ Custom |

---

## 💡 Key Benefits

1. **Simple**: One command setup
2. **Standard**: Official GCP auth method
3. **Secure**: Credentials never in code
4. **Production-ready**: Works locally and in cloud
5. **No OAuth complexity**: No client IDs, redirects, or callbacks

---

## 📚 Learn More

- [ADC Documentation](https://cloud.google.com/docs/authentication/application-default-credentials)
- [gcloud auth](https://cloud.google.com/sdk/gcloud/reference/auth)
- [Service Accounts](https://cloud.google.com/iam/docs/service-accounts)

---

**Ready!** You're all set to use the application with ADC! 🎉
