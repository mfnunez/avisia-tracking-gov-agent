"""Application Default Credentials (ADC) authentication handler"""
import subprocess
from typing import Optional, Tuple
from google.auth import default
from google.auth.exceptions import DefaultCredentialsError
from loguru import logger

import streamlit as st


def check_adc_available() -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Check if Application Default Credentials are available

    Returns:
        Tuple of (is_available, project_id, account_email)
    """
    try:
        # Try to get default credentials
        credentials, project = default()

        # Get current gcloud account
        try:
            result = subprocess.run(
                ["gcloud", "config", "get-value", "account"],
                capture_output=True,
                text=True,
                timeout=5
            )
            account = result.stdout.strip() if result.returncode == 0 else None
        except Exception as e:
            logger.warning(f"Could not get gcloud account: {e}")
            account = None

        logger.info(f"ADC available - Project: {project}, Account: {account}")
        return True, project, account

    except DefaultCredentialsError as e:
        logger.warning(f"ADC not available: {e}")
        return False, None, None
    except Exception as e:
        logger.error(f"Error checking ADC: {e}")
        return False, None, None


def is_authenticated() -> bool:
    """
    Check if user has valid ADC credentials

    Returns:
        True if authenticated via ADC
    """
    if "adc_available" not in st.session_state:
        # Check ADC on first access
        is_available, project, account = check_adc_available()
        st.session_state["adc_available"] = is_available
        st.session_state["gcp_project"] = project
        st.session_state["gcp_account"] = account

    return st.session_state.get("adc_available", False)


def get_current_user() -> Optional[dict]:
    """
    Get current authenticated user info from ADC

    Returns:
        Dict with account and project info, or None
    """
    if not is_authenticated():
        return None

    account = st.session_state.get("gcp_account") or "unknown"
    name = account.split("@")[0] if "@" in account else account

    return {
        "email": account,
        "name": name,
        "project": st.session_state.get("gcp_project", "unknown")
    }


def refresh_adc_status():
    """Refresh ADC status (check again)"""
    if "adc_available" in st.session_state:
        del st.session_state["adc_available"]
    if "gcp_project" in st.session_state:
        del st.session_state["gcp_project"]
    if "gcp_account" in st.session_state:
        del st.session_state["gcp_account"]

    # Re-check
    is_authenticated()


def get_setup_instructions() -> str:
    """
    Get instructions for setting up ADC

    Returns:
        Markdown-formatted setup instructions
    """
    return """
## 🔐 Authentication Required

To use this application, you need to authenticate with Google Cloud using **Application Default Credentials (ADC)**.

### Quick Setup (One Command):

```bash
gcloud auth application-default login
```

This will:
1. Open your browser
2. Ask you to authenticate with your Gmail account
3. Save credentials locally for all GCP tools to use

### What You Need:
- ✅ `gcloud` CLI installed ([Install here](https://cloud.google.com/sdk/docs/install))
- ✅ Gmail account with access to your GCP project
- ✅ Internet connection

### After Authentication:
- Refresh this page (Ctrl+R or F5)
- The app will automatically detect your credentials ✅

### Troubleshooting:

**"gcloud command not found"**
```bash
# Install gcloud CLI first
# Visit: https://cloud.google.com/sdk/docs/install
```

**"Login successful but app still shows not authenticated"**
```bash
# Refresh the Streamlit app (press 'R' or reload the page)
```

**"Permission denied" errors**
```bash
# Make sure your account has access to the GCP project
gcloud projects list
gcloud config set project YOUR_PROJECT_ID
```

### For Production:
When deploying to Cloud Run or other GCP services, ADC automatically uses the service account - no manual login needed! 🎉
"""


def show_adc_status_in_sidebar():
    """Display ADC status in sidebar"""
    with st.sidebar:
        if is_authenticated():
            user = get_current_user()
            st.success("✅ Authenticated")
            st.caption(f"👤 {user.get('email', 'unknown')}")
            st.caption(f"📦 {user.get('project', 'unknown')}")

            if st.button("🔄 Refresh Status", key="refresh_adc"):
                refresh_adc_status()
                st.rerun()
        else:
            st.error("🔐 Not Authenticated")
            st.caption("ADC not configured")

            with st.expander("📖 How to authenticate"):
                st.code("gcloud auth application-default login", language="bash")
                st.caption("Run this command in your terminal")
