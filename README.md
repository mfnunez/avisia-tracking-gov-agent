# Avisia Tracking Governance Agent 🤖

> **An AI-powered agent for testing tracking spreadsheet documentation with Dataplex scans on BigQuery Data**

Transform your GA4 tagging plan spreadsheets into universal CSV-formatted documents and automatically generate data governance rules for Google Cloud Dataplex.

---

## 🎯 Overview

This project automates the translation of GA4 tagging plan spreadsheets into a universal format, which is then used to define and apply data quality rules for Google Cloud Dataplex. The system ensures data quality through automated **completeness**, **validity**, and **uniqueness** scans on BigQuery datasets.

### Key Features

- ✅ **OAuth 2.0 Authentication** - Secure Google Cloud login with GCP Secret Manager
- ✅ **Intelligent AI Normalization** - Powered by Gemini 2.5 Flash
- ✅ **Universal GA4 Schema** - Standardized tagging plan format
- ✅ **Cloud Storage Integration** - Automatic GCS upload/download
- ✅ **Dataplex Automation** - Auto-generated data quality rules
- ✅ **BigQuery Validation** - Real-time data governance scans
- ✅ **Interactive UI** - User-friendly Streamlit interface

---

## 🏗️ Architecture

### **Method 1: Direct GenAI Integration** (Implemented)

```
┌─────────────────────────────────────────────────────────────┐
│                  Streamlit Web Application                   │
│         (OAuth 2.0 + Multi-Page User Interface)             │
└──────────────────┬──────────────────────────────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
   ┌────▼────┐         ┌──────▼──────┐
   │   GCS   │         │  Secret     │
   │ Storage │         │  Manager    │
   └────┬────┘         └─────────────┘
        │
   ┌────▼────────────────────────────┐
   │  Gemini 2.5 Flash (GenAI)       │
   │  - Parse Excel                  │
   │  - Normalize to Universal CSV   │
   │  - Structured Output            │
   └────┬────────────────────────────┘
        │
   ┌────▼────────────────────────────┐
   │  Dataplex Rule Generator        │
   │  - Completeness Rules           │
   │  - Validity Rules               │
   │  - Uniqueness Rules             │
   └────┬────────────────────────────┘
        │
   ┌────▼────────────────────────────┐
   │  BigQuery Analytics Dataset     │
   │  analytics_271196011.events_*   │
   └─────────────────────────────────┘
```

### User Funnel

1. **🏠 Greeting Page** → Welcome and overview
2. **🔐 OAuth Connection** → Google Cloud authentication via Secret Manager
3. **📤 Upload Tagging Plan** → Upload Excel spreadsheet to GCS
4. **📋 Review Universal Plan** → AI-normalized CSV preview
5. **✅ Validate** → Accept or regenerate
6. **🛡️ Dataplex Rules** → Preview data quality rules
7. **🚀 Apply** → Deploy rules to BigQuery

---

## 📊 Universal Tagging Plan Schema

The normalized CSV contains these columns:

| Column | Description | Type | Example |
|--------|-------------|------|---------|
| `event_name` | GA4 event identifier | String | `purchase` |
| `event_category` | Event grouping | String | `ecommerce` |
| `event_description` | What triggers the event | String | `User completes checkout` |
| `parameter_name` | Event parameter | String | `transaction_id` |
| `parameter_type` | Data type | Enum | `string`, `number`, `boolean` |
| `is_required` | Mandatory field | Boolean | `true` |
| `validation_rule` | Data quality rule | String | `regex: ^TXN-[0-9]+$` |
| `parameter_description` | Parameter docs | String | `Unique transaction ID` |
| `example_value` | Sample data | String | `TXN-12345` |
| `trigger_location` | Where event fires | String | `Checkout page` |
| `frequency` | Expected frequency | Enum | `once`, `multiple`, `session` |

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Google Cloud Project** with:
  - Vertex AI API enabled
  - Cloud Storage API enabled
  - BigQuery API enabled
  - Dataplex API enabled
  - Secret Manager API enabled
- **Service Account** with appropriate IAM roles

### Installation

```bash
# Clone repository
git clone https://github.com/yourusername/avisia-tracking-gov-agent.git
cd avisia-tracking-gov-agent

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Configuration

#### 1. Set up OAuth 2.0 Credentials

1. Go to [Google Cloud Console → APIs & Services → Credentials](https://console.cloud.google.com/apis/credentials)
2. Click **Create Credentials** → **OAuth 2.0 Client ID**
3. Application type: **Web application**
4. Authorized redirect URIs: `http://localhost:8501`
5. Download the JSON configuration

#### 2. Store OAuth Credentials

**Option A: Local Development (Simpler)**

```bash
# Just place the downloaded file in project root as client_secret.json
mv ~/Downloads/client_secret_*.json ./client_secret.json

# The app will automatically use it!
# No Secret Manager needed for local development
```

**Option B: Production/Team (Secret Manager)**

```bash
# Store OAuth client configuration in Secret Manager
gcloud secrets create oauth-client-credentials \
  --data-file=path/to/client_secret.json \
  --project=avisia-analytics

# Required for Cloud Run deployment or team collaboration
```

**💡 Recommendation**:
- Use **Option A** for local development
- Use **Option B** when deploying to production or sharing with team

See [LOCAL_DEVELOPMENT.md](LOCAL_DEVELOPMENT.md) for detailed local setup guide.

#### 3. Create GCS Bucket

```bash
# Create bucket for tagging plans
gsutil mb -p avisia-analytics -l europe-west1 gs://avisia-tracking-gov-agent

# Create subdirectories
gsutil mkdir gs://avisia-tracking-gov-agent/tagging-plan/
gsutil mkdir gs://avisia-tracking-gov-agent/normalized-tagging-plan/
```

#### 4. Enable Required APIs

```bash
gcloud services enable aiplatform.googleapis.com --project=avisia-analytics
gcloud services enable storage.googleapis.com --project=avisia-analytics
gcloud services enable bigquery.googleapis.com --project=avisia-analytics
gcloud services enable dataplex.googleapis.com --project=avisia-analytics
gcloud services enable secretmanager.googleapis.com --project=avisia-analytics
```

#### 5. Configure Environment Variables

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your configuration
nano .env
```

**Required `.env` values:**

```env
GOOGLE_CLOUD_PROJECT=avisia-analytics
GOOGLE_CLOUD_REGION=europe-west1
GCS_BUCKET_NAME=avisia-tracking-gov-agent
BQ_DATASET_ID=analytics_271196011
BQ_TABLE_PATTERN=events_*
OAUTH_CLIENT_SECRET_NAME=oauth-client-credentials
GENAI_MODEL=gemini-2.5-flash
```

### Run Application

```bash
# Start Streamlit app
streamlit run app.py
```

Visit: [http://localhost:8501](http://localhost:8501)

---

## 📁 Project Structure

```
avisia-tracking-gov-agent/
├── app.py                              # Main Streamlit application
├── requirements.txt                    # Python dependencies
├── .env.example                        # Environment template
├── .gitignore                          # Git ignore rules
├── README.md                           # This file
│
├── config/
│   ├── __init__.py
│   ├── settings.py                     # Configuration management
│   └── schema.py                       # Universal tagging plan schema
│
├── src/
│   ├── __init__.py
│   │
│   ├── auth/
│   │   ├── __init__.py
│   │   └── oauth_handler.py            # OAuth 2.0 with Secret Manager
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   └── gcs_handler.py              # GCS upload/download
│   │
│   ├── ai/
│   │   ├── __init__.py
│   │   └── normalizer.py               # Gemini 2.5 Flash normalizer
│   │
│   ├── governance/
│   │   ├── __init__.py
│   │   ├── dataplex_rules.py           # Dataplex rule generator
│   │   └── bigquery_validator.py       # BQ data validation
│   │
│   └── utils/
│       ├── __init__.py
│       └── logger.py                   # Logging configuration
│
├── pages/
│   ├── 1_📤_Upload_Tagging_Plan.py
│   ├── 2_📋_Review_Normalized_Plan.py
│   └── 3_✅_Validate_And_Apply_Rules.py
│
└── tests/
    ├── __init__.py
    ├── test_normalizer.py
    ├── test_dataplex_rules.py
    └── test_gcs_handler.py
```

---

## 🔧 Implementation Details

### Method 1: Direct GenAI Integration

**Why we chose this approach:**

| Feature | Direct GenAI | Vertex AI Agent Builder |
|---------|--------------|------------------------|
| Setup Time | ⚡ Fast (1-2 days) | 🐌 Slow (3-4 days) |
| Cost | 💰 Low | 💸 High |
| Complexity | ✅ Simple | ❌ Complex |
| Use Case Fit | ✅ Perfect for single-turn | ⚠️ Overkill |
| Debugging | ✅ Easy | ⚠️ Harder |

**Key Components:**

1. **GenAI Normalizer** ([src/ai/normalizer.py](src/ai/normalizer.py))
   - Uses `google-genai` library with `gemini-2.5-flash`
   - Structured output with Pydantic schemas
   - Automatic retry logic with tenacity
   - Excel parsing with pandas

2. **Dataplex Rules Generator** ([src/governance/dataplex_rules.py](src/governance/dataplex_rules.py))
   - Generates rules from UniversalTaggingPlan
   - Supports dimensions: COMPLETENESS, VALIDITY, UNIQUENESS
   - Rule types: NOT_NULL, REGEX, RANGE, SET_MEMBERSHIP, UNIQUE
   - Direct API integration via `google-cloud-dataplex`

3. **OAuth Handler** ([src/auth/oauth_handler.py](src/auth/oauth_handler.py))
   - Native GCP OAuth 2.0 flow
   - Credentials stored in Secret Manager
   - Streamlit session integration
   - CSRF protection with state parameter

---

## 📖 Usage Guide

### Step 1: Authenticate

1. Open the app
2. Click **Connect with Google Cloud**
3. Authenticate with your Gmail account (must be associated with GCP project)
4. Grant required permissions

### Step 2: Upload Tagging Plan

1. Navigate to **Upload Tagging Plan** page
2. Upload your Excel file (`.xlsx` or `.xls`)
3. Preview the file contents
4. Click **Upload to Cloud Storage & Normalize**
5. Wait for AI normalization (30-60 seconds)

### Step 3: Review Normalized Plan

1. Review the universal CSV format
2. Check validation report for issues/warnings
3. Expand events to see parameter details
4. Download CSV if needed
5. Click **Validate & Continue** to proceed

### Step 4: Apply Dataplex Rules

1. Review generated data quality rules
2. Check rules summary by dimension
3. Optionally run a quick BigQuery quality check
4. Provide a scan name
5. Click **Apply Rules to BigQuery**
6. Wait for scan creation and initial run

### Step 5: Monitor

1. View scan results in [Dataplex Console](https://console.cloud.google.com/dataplex)
2. Set up alerting for quality thresholds
3. Iterate on your tagging plan as needed

---

## 🧪 Testing

### Run Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=src --cov-report=html

# Run specific test file
pytest tests/test_normalizer.py -v
```

### Manual Testing

```bash
# Test OAuth flow
python -c "from src.auth.oauth_handler import OAuthHandler; h = OAuthHandler(); print(h.get_authorization_url())"

# Test GCS upload
python -c "from src.storage.gcs_handler import GCSHandler; h = GCSHandler(); print(h.list_tagging_plans())"

# Test GenAI (requires sample file)
python -c "from src.ai.normalizer import TaggingPlanNormalizer; n = TaggingPlanNormalizer()"
```

---

## 🚢 Deployment

### Deploy to Cloud Run

```bash
# Build container
gcloud builds submit --tag gcr.io/avisia-analytics/tracking-gov-agent

# Deploy
gcloud run deploy tracking-gov-agent \
  --image gcr.io/avisia-analytics/tracking-gov-agent \
  --platform managed \
  --region europe-west1 \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_CLOUD_PROJECT=avisia-analytics
```

### Deploy to Compute Engine

```bash
# SSH into VM
gcloud compute ssh your-vm-name

# Clone repo
git clone https://github.com/yourusername/avisia-tracking-gov-agent.git
cd avisia-tracking-gov-agent

# Install dependencies
pip install -r requirements.txt

# Run with nohup
nohup streamlit run app.py --server.port 8501 --server.address 0.0.0.0 &
```

---

## 🔒 Security

- 🔐 OAuth 2.0 with Google Cloud Identity
- 🔐 Credentials stored in Secret Manager (not in code/env files)
- 🔐 Service account least-privilege IAM roles
- 🔐 GCS server-side encryption (automatic)
- 🔐 Audit logging via Cloud Logging
- 🔐 CSRF protection in OAuth flow

### Required IAM Roles

```bash
# For the service account
roles/aiplatform.user
roles/storage.objectAdmin
roles/bigquery.dataViewer
roles/dataplex.dataScanAdmin
roles/secretmanager.secretAccessor

# For the user
roles/iam.serviceAccountTokenCreator
```

---

## 🐛 Troubleshooting

### Common Issues

**1. OAuth authentication fails**

```bash
# Verify OAuth client secret exists
gcloud secrets versions access latest --secret=oauth-client-credentials

# Check redirect URI matches
# Should be: http://localhost:8501
```

**2. GenAI normalization fails**

```bash
# Check Vertex AI API is enabled
gcloud services list --enabled | grep aiplatform

# Verify model access
gcloud ai models list --region=europe-west1
```

**3. Dataplex scan creation fails**

```bash
# Check Dataplex API is enabled
gcloud services list --enabled | grep dataplex

# Verify IAM permissions
gcloud projects get-iam-policy avisia-analytics
```

**4. GCS upload fails**

```bash
# Check bucket exists
gsutil ls gs://avisia-tracking-gov-agent

# Verify permissions
gsutil iam get gs://avisia-tracking-gov-agent
```

---

## 📚 Resources

### Documentation

- [Google Cloud Dataplex](https://cloud.google.com/dataplex/docs)
- [BigQuery Data Quality](https://cloud.google.com/bigquery/docs/data-governance)
- [Vertex AI Generative AI](https://cloud.google.com/vertex-ai/docs/generative-ai/learn/overview)
- [GA4 Best Practices](https://support.google.com/analytics/topic/9303475)

### Tools

- [Dataplex Console](https://console.cloud.google.com/dataplex)
- [BigQuery Console](https://console.cloud.google.com/bigquery)
- [Secret Manager Console](https://console.cloud.google.com/security/secret-manager)

---

# Règles de Scan Dataplex pour GA4 BigQuery

Ce document présente les règles de qualité de données Dataplex recommandées pour les tables GA4 BigQuery au format `analytics_271196011.events_*`.

## Table des matières

- [Types de règles disponibles](#types-de-règles-disponibles)
- [Règles recommandées pour GA4](#règles-recommandées-pour-ga4)
- [Dimensions de qualité](#dimensions-de-qualité)
- [Exemples de configuration](#exemples-de-configuration)

---

## Types de règles disponibles

### Règles de niveau ligne (Row-level Rules)

Ces règles évaluent chaque ligne de données individuellement et nécessitent un seuil de passage (threshold).

| Type de règle | Description | Usage |
|--------------|-------------|-------|
| **RangeExpectation** | Vérifie si une valeur se situe dans une plage spécifiée | Valeurs numériques (timestamp, revenue) |
| **NonNullExpectation** | Vérifie qu'une valeur n'est pas nulle | Colonnes obligatoires |
| **SetExpectation** | Vérifie si une valeur appartient à un ensemble défini | Valeurs énumérées (platform, device) |
| **RegexExpectation** | Vérifie si une valeur correspond à une expression régulière | Formats spécifiques (dates, IDs) |
| **UniquenessExpectation** | Vérifie l'unicité des valeurs | Identifiants uniques |
| **RowConditionExpectation** | Évalue une condition SQL personnalisée par ligne | Logique métier complexe |

### Règles agrégées (Aggregate Rules)

Ces règles s'appliquent à une valeur agrégée sur l'ensemble des données.

| Type de règle | Description | Usage |
|--------------|-------------|-------|
| **StatisticRangeExpectation** | Vérifie si une statistique (MIN, MAX, MEAN) se situe dans une plage | Contrôle de tendances |
| **TableConditionExpectation** | Évalue une expression SQL booléenne pour la table | Conditions globales |
| **SqlAssertion** | Échoue si des lignes sont retournées | Détection d'anomalies |

---

## Règles recommandées pour GA4

### 1. Règles de complétude (Completeness)

#### NonNullExpectation sur les colonnes essentielles

Ces colonnes ne doivent jamais être nulles dans les données GA4 :

```yaml
rules:
  - column: event_date
    rule_type: nonNullExpectation
    dimension: COMPLETENESS
    threshold: 1.0
    name: "event_date_not_null"
    description: "La date de l'événement doit toujours être présente"

  - column: event_timestamp
    rule_type: nonNullExpectation
    dimension: COMPLETENESS
    threshold: 1.0
    name: "event_timestamp_not_null"
    description: "Le timestamp de l'événement doit toujours être présent"

  - column: event_name
    rule_type: nonNullExpectation
    dimension: COMPLETENESS
    threshold: 1.0
    name: "event_name_not_null"
    description: "Le nom de l'événement doit toujours être présent"

  - column: user_pseudo_id
    rule_type: nonNullExpectation
    dimension: COMPLETENESS
    threshold: 1.0
    name: "user_pseudo_id_not_null"
    description: "L'identifiant utilisateur doit toujours être présent"

  - column: stream_id
    rule_type: nonNullExpectation
    dimension: COMPLETENESS
    threshold: 1.0
    name: "stream_id_not_null"
    description: "L'ID du flux de données doit toujours être présent"

  - column: platform
    rule_type: nonNullExpectation
    dimension: COMPLETENESS
    threshold: 1.0
    name: "platform_not_null"
    description: "La plateforme doit toujours être présente"
```

### 2. Règles de volume (Volume)

#### Contrôle du nombre de lignes

```yaml
rules:
  - rule_type: tableConditionExpectation
    dimension: VOLUME
    name: "row_count_in_range"
    description: "Vérifier que le volume de données est dans la plage attendue"
    sqlExpression: "SELECT COUNT(*) BETWEEN 20000 AND 30000 FROM ${data()}"
```

### 3. Règles de validité (Validity)

#### SetExpectation pour les valeurs énumérées

```yaml
rules:
  - column: platform
    rule_type: setExpectation
    dimension: VALIDITY
    threshold: 1.0
    name: "platform_valid_values"
    description: "La plateforme doit être WEB, IOS ou ANDROID"
    values:
      - "WEB"
      - "IOS"
      - "ANDROID"

  - column: device.category
    rule_type: setExpectation
    dimension: VALIDITY
    threshold: 0.95
    name: "device_category_valid"
    description: "La catégorie d'appareil doit être valide"
    values:
      - "mobile"
      - "desktop"
      - "tablet"
```

#### RangeExpectation pour les valeurs numériques

```yaml
rules:
  - column: event_timestamp
    rule_type: rangeExpectation
    dimension: VALIDITY
    threshold: 1.0
    name: "event_timestamp_positive"
    description: "Le timestamp doit être positif"
    minValue: "0"
    strictMinEnabled: true

  - column: ecommerce.purchase_revenue
    rule_type: rangeExpectation
    dimension: VALIDITY
    threshold: 0.99
    name: "revenue_non_negative"
    description: "Les revenus ne peuvent pas être négatifs"
    minValue: "0"
    ignoreNull: true
```

#### RegexExpectation pour les formats

```yaml
rules:
  - column: event_date
    rule_type: regexExpectation
    dimension: VALIDITY
    threshold: 1.0
    name: "event_date_format"
    description: "La date doit être au format YYYYMMDD"
    regex: "^[0-9]{8}$"

  - column: user_pseudo_id
    rule_type: regexExpectation
    dimension: VALIDITY
    threshold: 0.99
    name: "user_id_format"
    description: "L'ID utilisateur doit respecter le format GA4"
    regex: "^[0-9]{10}\\.[0-9]{10}$"
```

### 4. Règles de fraîcheur (Freshness)

#### Vérification de la récence des données

```yaml
rules:
  - rule_type: tableConditionExpectation
    dimension: FRESHNESS
    name: "data_freshness_check"
    description: "Les données ne doivent pas dater de plus de 24 heures"
    sqlExpression: |
      SELECT MAX(TIMESTAMP_MICROS(event_timestamp)) >= 
      TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 24 HOUR)
      FROM ${data()}
```

### 5. Règles de cohérence (Consistency)

#### Cohérence des données e-commerce

```yaml
rules:
  - rule_type: rowConditionExpectation
    dimension: CONSISTENCY
    threshold: 0.95
    name: "ecommerce_consistency"
    description: "Si purchase_revenue existe, transaction_id doit aussi exister"
    sqlExpression: |
      ecommerce.purchase_revenue IS NULL OR 
      ecommerce.transaction_id IS NOT NULL
```

### 6. Règles personnalisées SQL

#### Vérification des utilisateurs uniques

```yaml
rules:
  - rule_type: tableConditionExpectation
    dimension: VOLUME
    name: "minimum_unique_users"
    description: "Le nombre d'utilisateurs uniques doit dépasser un seuil minimum"
    sqlExpression: |
      SELECT COUNT(DISTINCT user_pseudo_id) >= 1000 FROM ${data()}
```

#### Détection d'anomalies dans les revenus

```yaml
rules:
  - rule_type: sqlAssertion
    dimension: VALIDITY
    name: "no_extreme_revenue_outliers"
    description: "Détecter les revenus anormalement élevés"
    sqlStatement: |
      SELECT * FROM ${data()}
      WHERE ecommerce.purchase_revenue > 10000
```

#### Vérification de la distribution des événements

```yaml
rules:
  - rule_type: tableConditionExpectation
    dimension: CONSISTENCY
    name: "event_distribution_check"
    description: "Les événements page_view doivent représenter au moins 30% du total"
    sqlExpression: |
      SELECT (
        COUNTIF(event_name = 'page_view') * 100.0 / COUNT(*)
      ) >= 30
      FROM ${data()}
```

---

## Dimensions de qualité

Chaque règle doit être associée à une dimension. Voici les dimensions disponibles dans Dataplex :

| Dimension | Description | Usage recommandé |
|-----------|-------------|------------------|
| **FRESHNESS** | Fraîcheur des données | Vérifications de timestamp, délais de chargement |
| **VOLUME** | Volume de données présent | Comptage de lignes, utilisateurs uniques |
| **COMPLETENESS** | Complétude des données | Vérifications de valeurs NULL |
| **VALIDITY** | Conformité aux standards | Formats, plages de valeurs, regex |
| **CONSISTENCY** | Cohérence des données | Relations entre colonnes, logique métier |
| **ACCURACY** | Précision des données | Validation contre sources de référence |
| **UNIQUENESS** | Unicité des valeurs | Détection de doublons |

Vous pouvez aussi créer des dimensions personnalisées en majuscules (max 30 caractères).

---

## Exemples de configuration

### Configuration complète pour une table GA4

```yaml
# Configuration Dataplex Data Quality pour analytics_271196011.events_*

metadata_registry_defaults:
  dataplex:
    projects: YOUR_PROJECT_ID
    locations: YOUR_REGION
    lakes: YOUR_LAKE_ID
    zones: YOUR_ZONE_ID

row_filters:
  NONE:
    filter_sql_expr: "True"
  
  RECENT_DATA:
    filter_sql_expr: |
      event_date >= FORMAT_DATE('%Y%m%d', DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY))

rule_dimensions:
  - FRESHNESS
  - VOLUME
  - COMPLETENESS
  - VALIDITY
  - CONSISTENCY
  - ACCURACY

rules:
  # Complétude
  EVENT_DATE_NOT_NULL:
    rule_type: NOT_NULL
    dimension: COMPLETENESS
  
  EVENT_NAME_NOT_NULL:
    rule_type: NOT_NULL
    dimension: COMPLETENESS
  
  USER_PSEUDO_ID_NOT_NULL:
    rule_type: NOT_NULL
    dimension: COMPLETENESS
  
  # Validité
  PLATFORM_VALID:
    rule_type: CUSTOM_SQL_EXPR
    dimension: VALIDITY
    params:
      custom_sql_expr: "$column IN ('WEB', 'IOS', 'ANDROID')"
  
  EVENT_DATE_FORMAT:
    rule_type: REGEX
    dimension: VALIDITY
    params:
      pattern: "^[0-9]{8}$"
  
  TIMESTAMP_POSITIVE:
    rule_type: CUSTOM_SQL_EXPR
    dimension: VALIDITY
    params:
      custom_sql_expr: "$column > 0"
  
  # Volume
  ROW_COUNT_CHECK:
    rule_type: CUSTOM_SQL_STATEMENT
    dimension: VOLUME
    params:
      custom_sql_statement: |
        SELECT COUNT(*) as row_count
        FROM data
        HAVING COUNT(*) BETWEEN 10000 AND 50000

rule_bindings:
  GA4_EVENTS_QUALITY_CHECK:
    entity_uri: dataplex://projects/YOUR_PROJECT/locations/YOUR_REGION/lakes/YOUR_LAKE/zones/YOUR_ZONE/entities/events_*
    column_id: event_date
    row_filter_id: RECENT_DATA
    rule_ids:
      - EVENT_DATE_NOT_NULL
      - EVENT_DATE_FORMAT
      - ROW_COUNT_CHECK
  
  GA4_EVENT_NAME_CHECK:
    entity_uri: dataplex://projects/YOUR_PROJECT/locations/YOUR_REGION/lakes/YOUR_LAKE/zones/YOUR_ZONE/entities/events_*
    column_id: event_name
    row_filter_id: NONE
    rule_ids:
      - EVENT_NAME_NOT_NULL
  
  GA4_USER_CHECK:
    entity_uri: dataplex://projects/YOUR_PROJECT/locations/YOUR_REGION/lakes/YOUR_LAKE/zones/YOUR_ZONE/entities/events_*
    column_id: user_pseudo_id
    row_filter_id: NONE
    rule_ids:
      - USER_PSEUDO_ID_NOT_NULL
  
  GA4_PLATFORM_CHECK:
    entity_uri: dataplex://projects/YOUR_PROJECT/locations/YOUR_REGION/lakes/YOUR_LAKE/zones/YOUR_ZONE/entities/events_*
    column_id: platform
    row_filter_id: NONE
    rule_ids:
      - PLATFORM_VALID
  
  GA4_TIMESTAMP_CHECK:
    entity_uri: dataplex://projects/YOUR_PROJECT/locations/YOUR_REGION/lakes/YOUR_LAKE/zones/YOUR_ZONE/entities/events_*
    column_id: event_timestamp
    row_filter_id: NONE
    rule_ids:
      - TIMESTAMP_POSITIVE
```

### Configuration Auto Data Quality (Interface Dataplex)

Pour créer ces règles via l'interface Dataplex :

1. **Accéder à Dataplex** → Govern → Data Quality
2. **Créer un scan** → Sélectionner votre table `analytics_271196011.events_*`
3. **Scope** : Choisir "Incremental" avec `event_date` comme colonne de partition
4. **Ajouter des règles** :
   - Utiliser les recommandations basées sur un Profile Scan (si disponible)
   - Ajouter des règles intégrées (Built-in rules)
   - Créer des règles SQL personnalisées

### Planification recommandée

```yaml
schedule:
  # Scan quotidien à 2h du matin
  cron: "0 2 * * *"
  
  # Ou scan après chaque chargement de données
  trigger: "on_data_load"
```

---

## Bonnes pratiques

### 1. Commencer simple
- Démarrez avec les règles de complétude sur les colonnes essentielles
- Ajoutez progressivement des règles de validité et de cohérence

### 2. Définir des seuils appropriés
- **100% (1.0)** : Pour les données critiques (event_date, user_pseudo_id)
- **95-99% (0.95-0.99)** : Pour les données importantes mais tolérantes
- **90% (0.90)** : Pour les données avec qualité variable attendue

### 3. Utiliser le sampling pour réduire les coûts
```yaml
sampling_percent: 10  # Scanne seulement 10% des données
```

### 4. Filtrer sur les données récentes
```yaml
row_filter:
  filter_sql_expr: |
    event_date >= FORMAT_DATE('%Y%m%d', DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY))
```

### 5. Publier les résultats dans BigQuery
- Exporter les résultats vers une table BigQuery pour analyse
- Créer des dashboards Looker pour le monitoring
- Configurer des alertes Cloud Logging

### 6. Tester les règles avant production
- Exécuter les règles en mode "on-demand" d'abord
- Vérifier que les seuils sont appropriés
- Ajuster selon les résultats

---

## Ressources

- [Documentation Dataplex Auto Data Quality](https://cloud.google.com/dataplex/docs/auto-data-quality-overview)
- [Référence des types de règles](https://cloud.google.com/dataplex/docs/reference/rest/v1/DataQualityRule)
- [Schéma d'export GA4 BigQuery](https://support.google.com/analytics/answer/7029846)
- [Guide de démarrage Dataplex](https://cloud.google.com/dataplex/docs/use-auto-data-quality)

---

## Support

Pour toute question ou problème concernant ces règles :
1. Vérifiez la documentation officielle Google Cloud Dataplex
2. Consultez les logs d'exécution dans Cloud Logging
3. Analysez les résultats des scans dans BigQuery


## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

---

## 📝 License

MIT License - see [LICENSE](LICENSE) file for details

---

## 👥 Authors

**Avisia Data Engineering Team**

For support:
- 📧 Email: support-data@avisia.com
- 🐛 Issues: [GitHub Issues](https://github.com/avisia-tracking-gov-agent/issues)

---

Made with ❤️ for better data governance

**Version**: 1.0.0
**Last Updated**: November 2024
