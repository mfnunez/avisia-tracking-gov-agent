# Setup Guide 🚀

Complete setup guide for the Avisia Tracking Governance Agent.

---

## Prerequisites Checklist

Before starting, ensure you have:

- [ ] Python 3.10 or higher installed
- [ ] Google Cloud Project with billing enabled
- [ ] `gcloud` CLI installed and authenticated
- [ ] Git installed
- [ ] Text editor (VS Code recommended)

---

## Step 1: Google Cloud Project Setup

### 1.1 Create or Select Project

```bash
# List existing projects
gcloud projects list

# Create new project (optional)
gcloud projects create avisia-analytics --name="Avisia Analytics"

# Set default project
gcloud config set project avisia-analytics
```

### 1.2 Enable Required APIs

```bash
# Enable all required APIs at once
gcloud services enable \
  aiplatform.googleapis.com \
  storage.googleapis.com \
  bigquery.googleapis.com \
  dataplex.googleapis.com \
  secretmanager.googleapis.com \
  --project=avisia-analytics
```

### 1.3 Create Service Account

```bash
# Create service account
gcloud iam service-accounts create tracking-gov-agent \
  --display-name="Tracking Governance Agent" \
  --project=avisia-analytics

# Grant necessary roles
gcloud projects add-iam-policy-binding avisia-analytics \
  --member="serviceAccount:tracking-gov-agent@avisia-analytics.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding avisia-analytics \
  --member="serviceAccount:tracking-gov-agent@avisia-analytics.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"

gcloud projects add-iam-policy-binding avisia-analytics \
  --member="serviceAccount:tracking-gov-agent@avisia-analytics.iam.gserviceaccount.com" \
  --role="roles/bigquery.dataViewer"

gcloud projects add-iam-policy-binding avisia-analytics \
  --member="serviceAccount:tracking-gov-agent@avisia-analytics.iam.gserviceaccount.com" \
  --role="roles/dataplex.dataScanAdmin"

gcloud projects add-iam-policy-binding avisia-analytics \
  --member="serviceAccount:tracking-gov-agent@avisia-analytics.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

---

## Step 2: OAuth 2.0 Configuration

### 2.1 Create OAuth Client

1. Go to [Google Cloud Console → APIs & Services → Credentials](https://console.cloud.google.com/apis/credentials)
2. Click **Create Credentials** → **OAuth 2.0 Client ID**
3. Configure OAuth consent screen if prompted:
   - User Type: **Internal** (for organization) or **External**
   - App name: **Avisia Tracking Gov Agent**
   - User support email: Your email
   - Developer contact: Your email
4. Create OAuth Client ID:
   - Application type: **Web application**
   - Name: **Tracking Gov Agent Web**
   - Authorized JavaScript origins: `http://localhost:8501`
   - Authorized redirect URIs: `http://localhost:8501`
5. Download the JSON file (it will be named `client_secret_XXXXX.json`)

### 2.2 Store OAuth Credentials in Secret Manager

```bash
# Store the OAuth client configuration
gcloud secrets create oauth-client-credentials \
  --data-file=/path/to/client_secret_XXXXX.json \
  --replication-policy="automatic" \
  --project=avisia-analytics

# Verify secret was created
gcloud secrets list --project=avisia-analytics
```

---

## Step 3: GCS Bucket Setup

### 3.1 Create Bucket

```bash
# Create bucket
gsutil mb -p avisia-analytics -l europe-west1 gs://avisia-tracking-gov-agent

# Verify bucket was created
gsutil ls -p avisia-analytics
```

### 3.2 Create Folder Structure

```bash
# Create folders (these are just prefixes in GCS)
gsutil ls gs://avisia-tracking-gov-agent/tagging-plan/ 2>/dev/null || echo "Folder will be created on first upload"
gsutil ls gs://avisia-tracking-gov-agent/normalized-tagging-plan/ 2>/dev/null || echo "Folder will be created on first upload"
```

### 3.3 Set Bucket Permissions

```bash
# Grant service account access to bucket
gsutil iam ch \
  serviceAccount:tracking-gov-agent@avisia-analytics.iam.gserviceaccount.com:objectAdmin \
  gs://avisia-tracking-gov-agent
```

---

## Step 4: BigQuery Dataset Setup

### 4.1 Verify Dataset Exists

```bash
# List datasets
bq ls --project_id=avisia-analytics

# Check if analytics_271196011 exists
bq show --project_id=avisia-analytics analytics_271196011
```

### 4.2 Grant Service Account Access

```bash
# Grant BigQuery access to service account
bq show --format=prettyjson avisia-analytics:analytics_271196011 | \
  jq '.access += [{"role": "READER", "userByEmail": "tracking-gov-agent@avisia-analytics.iam.gserviceaccount.com"}]' | \
  bq update --source /dev/stdin avisia-analytics:analytics_271196011
```

---

## Step 5: Application Setup

### 5.1 Clone Repository

```bash
# Clone the repository
git clone https://github.com/yourusername/avisia-tracking-gov-agent.git
cd avisia-tracking-gov-agent

# Verify files
ls -la
```

### 5.2 Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Verify activation
which python  # Should point to venv/bin/python
```

### 5.3 Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install requirements
pip install -r requirements.txt

# Verify installation
pip list
```

### 5.4 Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your values
# On Windows:
notepad .env
# On macOS/Linux:
nano .env
```

**Required `.env` configuration:**

```env
# Google Cloud Configuration
GOOGLE_CLOUD_PROJECT=avisia-analytics
GOOGLE_CLOUD_REGION=europe-west1
GCS_BUCKET_NAME=avisia-tracking-gov-agent

# BigQuery Configuration
BQ_DATASET_ID=analytics_271196011
BQ_TABLE_PATTERN=events_*

# OAuth 2.0 Configuration
OAUTH_CLIENT_SECRET_NAME=oauth-client-credentials
OAUTH_REDIRECT_URI=http://localhost:8501

# GenAI Configuration
GENAI_MODEL=gemini-2.5-flash
GENAI_LOCATION=europe-west1

# Application Settings
APP_TITLE=Avisia Tracking Governance Agent
APP_ENV=development
LOG_LEVEL=INFO
```

---

## Step 6: Test Setup

### 6.1 Test GCloud Authentication

```bash
# Login to gcloud
gcloud auth login

# Set application default credentials
gcloud auth application-default login

# Verify authentication
gcloud auth list
```

### 6.2 Test OAuth Secret Access

```bash
# Test reading OAuth secret
gcloud secrets versions access latest \
  --secret=oauth-client-credentials \
  --project=avisia-analytics
```

### 6.3 Test GCS Access

```bash
# Test listing bucket
gsutil ls gs://avisia-tracking-gov-agent

# Test upload (optional)
echo "test" > test.txt
gsutil cp test.txt gs://avisia-tracking-gov-agent/test.txt
gsutil rm gs://avisia-tracking-gov-agent/test.txt
rm test.txt
```

### 6.4 Test BigQuery Access

```bash
# Test query
bq query --use_legacy_sql=false \
  "SELECT COUNT(*) as count FROM \`avisia-analytics.analytics_271196011.events_*\` LIMIT 1"
```

---

## Step 7: Run Application

### 7.1 Start Streamlit

```bash
# Make sure virtual environment is activated
# Run Streamlit
streamlit run app.py
```

### 7.2 Open Browser

Open [http://localhost:8501](http://localhost:8501)

### 7.3 Test Authentication

1. Click **Connect with Google Cloud**
2. Authenticate with your Gmail account
3. Grant requested permissions
4. Verify you're redirected back to the app

---

## Step 8: Verify Complete Setup

### Checklist

- [ ] All GCP APIs enabled
- [ ] Service account created with correct roles
- [ ] OAuth client created and stored in Secret Manager
- [ ] GCS bucket created and accessible
- [ ] BigQuery dataset accessible
- [ ] Virtual environment created and activated
- [ ] Dependencies installed
- [ ] `.env` file configured
- [ ] Application starts without errors
- [ ] OAuth authentication works
- [ ] Can access all pages in the app

---

## Troubleshooting

### Issue: "Permission denied" errors

**Solution:**
```bash
# Re-authenticate with gcloud
gcloud auth application-default login

# Verify service account roles
gcloud projects get-iam-policy avisia-analytics
```

### Issue: "Secret not found"

**Solution:**
```bash
# List secrets
gcloud secrets list --project=avisia-analytics

# Recreate secret if needed
gcloud secrets create oauth-client-credentials \
  --data-file=/path/to/client_secret.json \
  --project=avisia-analytics
```

### Issue: "Bucket not found"

**Solution:**
```bash
# Verify bucket exists
gsutil ls -p avisia-analytics

# Recreate if needed
gsutil mb -p avisia-analytics -l europe-west1 gs://avisia-tracking-gov-agent
```

### Issue: "Module not found" errors

**Solution:**
```bash
# Verify virtual environment is activated
which python

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Issue: OAuth redirect URI mismatch

**Solution:**
1. Go to [Google Cloud Console → Credentials](https://console.cloud.google.com/apis/credentials)
2. Edit your OAuth 2.0 Client ID
3. Ensure redirect URI is exactly: `http://localhost:8501`
4. Save and wait a few minutes for changes to propagate

---

## Next Steps

Once setup is complete:

1. ✅ Upload a sample tagging plan
2. ✅ Review the normalized output
3. ✅ Apply Dataplex rules to BigQuery
4. ✅ Monitor data quality in Dataplex Console

---

## Support

If you encounter issues:

1. Check the troubleshooting section above
2. Review application logs in the terminal
3. Check GCP console for API errors
4. Open an issue on GitHub

---

**Setup Complete!** 🎉

You're now ready to use the Avisia Tracking Governance Agent.
