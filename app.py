"""Main Streamlit application - Avisia Tracking Governance Agent"""
import streamlit as st
from pathlib import Path

from src.utils.logger import setup_logger
from src.auth.oauth_handler import is_authenticated, get_current_user, get_auth_url, logout
from config.settings import settings

# Setup logger
logger = setup_logger()

# Page configuration
st.set_page_config(
    page_title=settings.app_title,
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 3rem;
    }
    .feature-box {
        padding: 1.5rem;
        border-radius: 10px;
        background-color: #f0f2f6;
        margin: 1rem 0;
    }
    .step-number {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
    }
</style>
""", unsafe_allow_html=True)


def show_greeting_page():
    """Display greeting/welcome page"""
    st.markdown('<div class="main-header">🤖 Avisia Tracking Governance Agent</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Automated GA4 Tagging Plan Validation & Data Quality Governance</div>',
        unsafe_allow_html=True
    )

    # Overview
    st.markdown("---")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 📊 What We Do")
        st.write("""
        Transform your GA4 tagging plan spreadsheets into universal CSV format
        and automatically generate data quality rules for BigQuery using Google Cloud Dataplex.
        """)

    with col2:
        st.markdown("### 🎯 Key Benefits")
        st.write("""
        - ✅ Automated normalization with AI
        - ✅ Data quality assurance
        - ✅ BigQuery governance rules
        - ✅ Completeness & validity checks
        """)

    with col3:
        st.markdown("### 🚀 Quick Process")
        st.write("""
        Upload → AI Normalize → Review → Validate → Apply Rules

        Takes just minutes!
        """)

    # User Funnel
    st.markdown("---")
    st.markdown("## 📋 How It Works")

    steps = [
        ("1", "🏠 Welcome", "You're here! Learn about the process"),
        ("2", "🔐 Connect", "Authenticate with Google Cloud"),
        ("3", "📤 Upload", "Upload your GA4 tagging plan spreadsheet"),
        ("4", "📋 Review", "AI normalizes to universal CSV format"),
        ("5", "✅ Validate", "Review and approve the normalized plan"),
        ("6", "📊 Rules", "Preview Dataplex data quality rules"),
        ("7", "🚀 Apply", "Deploy rules to your BigQuery dataset")
    ]

    for step_num, icon_title, description in steps:
        with st.container():
            col1, col2 = st.columns([1, 4])
            with col1:
                st.markdown(f'<div class="step-number">{step_num}</div>', unsafe_allow_html=True)
            with col2:
                st.markdown(f"**{icon_title}**")
                st.write(description)

    # Technical Details
    st.markdown("---")
    st.markdown("## 🔧 Technical Details")

    with st.expander("📦 Universal Tagging Plan Schema"):
        st.code("""
event_name         | GA4 event identifier (e.g., purchase, page_view)
event_category     | Event grouping (e.g., ecommerce, engagement)
parameter_name     | Event parameter (e.g., transaction_id, value)
parameter_type     | Data type (string, number, boolean, array, object)
is_required        | Mandatory field (true/false)
validation_rule    | Quality rule (regex, range, enum, not_null, unique)
description        | Human-readable documentation
example_value      | Sample data for reference
        """)

    with st.expander("🎯 Dataplex Dimensions"):
        st.markdown("""
        - **Completeness**: Check for NULL values in required fields
        - **Validity**: Validate data types, formats, and patterns
        - **Uniqueness**: Ensure unique identifiers are not duplicated
        - **Range**: Verify numeric values fall within expected ranges
        """)

    with st.expander("🏗️ Architecture"):
        st.markdown(f"""
        - **AI Model**: {settings.genai_model}
        - **Storage**: GCS bucket `{settings.gcs_bucket_name}`
        - **Dataset**: BigQuery `{settings.bq_dataset_id}`
        - **Region**: {settings.google_cloud_region}
        - **Project**: {settings.google_cloud_project}
        """)

    # Call to Action
    st.markdown("---")
    st.markdown("## 🚀 Ready to Get Started?")

    if not is_authenticated():
        st.info("👉 Click below to authenticate with Google Cloud and begin the process!")

        if st.button("🔐 Connect with Google Cloud", type="primary", use_container_width=True):
            auth_url, state = get_auth_url()
            st.session_state["oauth_state"] = state
            st.markdown(f"[Click here to authenticate]({auth_url})")
            st.info("After authentication, you'll be redirected back to this app.")
    else:
        user = get_current_user()
        st.success(f"✅ You're already authenticated as **{user.get('email')}**")
        st.info("👉 Use the sidebar to navigate to the next step: **Upload Tagging Plan**")

        if st.button("🚪 Logout", type="secondary"):
            logout()
            st.rerun()


def show_sidebar():
    """Display sidebar with navigation and user info"""
    with st.sidebar:
        st.markdown("## 🤖 Navigation")

        if is_authenticated():
            user = get_current_user()
            st.success(f"👤 **{user.get('name', 'User')}**")
            st.caption(user.get('email'))

            st.markdown("---")
            st.markdown("### 📍 Current Step")
            st.info("**Home / Greeting**")

            st.markdown("---")
            st.markdown("### 🗺️ Next Steps")
            st.markdown("""
            1. ✅ Greeting *(You are here)*
            2. 📤 Upload Tagging Plan
            3. 📋 Review Normalized Plan
            4. ✅ Validate & Apply Rules
            """)

            st.markdown("---")
            if st.button("🚪 Logout", use_container_width=True):
                logout()
                st.rerun()
        else:
            st.info("🔐 Please authenticate to continue")

        # Footer
        st.markdown("---")
        st.caption(f"v1.0.0 | {settings.app_env}")
        st.caption(f"Project: {settings.google_cloud_project}")


def main():
    """Main application entry point"""
    # Show sidebar
    show_sidebar()

    # Handle OAuth callback
    query_params = st.query_params
    if "code" in query_params and "state" in query_params:
        code = query_params["code"]
        state = query_params["state"]

        # Validate state
        if state == st.session_state.get("oauth_state"):
            from src.auth.oauth_handler import handle_oauth_callback
            user_info = handle_oauth_callback(code, state)

            if user_info:
                st.success(f"✅ Successfully authenticated as {user_info.get('email')}")
                st.balloons()
                # Clear query params
                st.query_params.clear()
                st.rerun()
            else:
                st.error("❌ Authentication failed. Please try again.")
        else:
            st.error("❌ Invalid state parameter. Possible CSRF attack.")

    # Show main content
    show_greeting_page()


if __name__ == "__main__":
    main()
