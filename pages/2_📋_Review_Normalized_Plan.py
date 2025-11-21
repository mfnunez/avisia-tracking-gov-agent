"""Page 3: Review Normalized Tagging Plan"""
import streamlit as st
import pandas as pd
from io import StringIO

from src.auth.oauth_handler import is_authenticated, get_current_user
from src.utils.logger import setup_logger

logger = setup_logger()

st.set_page_config(
    page_title="Review Normalized Plan",
    page_icon="📋",
    layout="wide"
)


def check_authentication():
    """Check if user is authenticated"""
    if not is_authenticated():
        st.error("🔐 You must be authenticated to access this page")
        st.stop()


def check_normalized_plan():
    """Check if normalized plan exists"""
    if "normalized_tagging_plan" not in st.session_state:
        st.warning("⚠️ No normalized tagging plan found")
        st.info("Please go to the **Upload Tagging Plan** page first")
        st.stop()


def show_review_page():
    """Display review page"""
    user = get_current_user()
    tagging_plan = st.session_state["normalized_tagging_plan"]
    csv_content = st.session_state["normalized_csv_content"]
    validation_report = st.session_state.get("validation_report", {})

    st.title("📋 Review Your Universal GA4 Tagging Plan")
    st.markdown(f"Welcome, **{user.get('name')}**!")

    st.markdown("---")

    # Summary
    st.markdown("## 📊 Summary")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Events", tagging_plan.total_events)
    with col2:
        st.metric("Total Parameters", tagging_plan.total_parameters)
    with col3:
        st.metric("Required Parameters", tagging_plan.required_parameters_count)
    with col4:
        is_valid = validation_report.get("is_valid", False)
        st.metric("Validation Status", "✅ Valid" if is_valid else "⚠️ Issues")

    # Validation Report
    if validation_report:
        st.markdown("---")
        st.markdown("## ✅ Validation Report")

        if validation_report["issues"]:
            st.error("**Issues Found:**")
            for issue in validation_report["issues"]:
                st.write(f"- ❌ {issue}")

        if validation_report["warnings"]:
            st.warning("**Warnings:**")
            for warning in validation_report["warnings"]:
                st.write(f"- ⚠️ {warning}")

        if not validation_report["issues"] and not validation_report["warnings"]:
            st.success("✅ No issues or warnings found!")

        # Summary stats
        with st.expander("📊 Detailed Summary"):
            summary = validation_report.get("summary", {})
            st.json(summary)

    # Preview CSV
    st.markdown("---")
    st.markdown("## 📄 Universal Tagging Plan (CSV Preview)")

    # Convert CSV to DataFrame
    df = pd.read_csv(StringIO(csv_content))

    st.dataframe(df, use_container_width=True, height=400)

    # Download CSV
    st.download_button(
        label="📥 Download CSV",
        data=csv_content,
        file_name="universal_tagging_plan.csv",
        mime="text/csv",
        use_container_width=True
    )

    # Event-by-Event Breakdown
    st.markdown("---")
    st.markdown("## 🔍 Event Breakdown")

    for event in tagging_plan.events:
        with st.expander(f"**{event.event_name}** ({event.event_category})"):
            st.markdown(f"**Description:** {event.description or 'N/A'}")
            st.markdown(f"**Trigger Location:** {event.trigger_location or 'N/A'}")
            st.markdown(f"**Frequency:** {event.frequency or 'N/A'}")

            st.markdown(f"**Parameters ({len(event.parameters)}):**")

            # Parameters table
            param_data = []
            for param in event.parameters:
                param_data.append({
                    "Parameter": param.parameter_name,
                    "Type": param.parameter_type,
                    "Required": "✅" if param.is_required else "❌",
                    "Validation": param.validation_rule or "N/A",
                    "Example": param.example_value or "N/A"
                })

            param_df = pd.DataFrame(param_data)
            st.table(param_df)

    # Event Categories
    st.markdown("---")
    st.markdown("## 📂 Event Categories")

    categories = {}
    for event in tagging_plan.events:
        if event.event_category not in categories:
            categories[event.event_category] = []
        categories[event.event_category].append(event.event_name)

    cols = st.columns(min(len(categories), 4))
    for idx, (category, events) in enumerate(categories.items()):
        with cols[idx % len(cols)]:
            st.markdown(f"**{category}**")
            st.write(f"{len(events)} events")
            with st.expander("View events"):
                for event_name in events:
                    st.write(f"- {event_name}")

    # Actions
    st.markdown("---")
    st.markdown("## 🎯 What's Next?")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔄 Re-normalize (Go Back)", type="secondary", use_container_width=True):
            # Clear session state
            if "normalized_tagging_plan" in st.session_state:
                del st.session_state["normalized_tagging_plan"]
            if "normalized_csv_content" in st.session_state:
                del st.session_state["normalized_csv_content"]
            if "validation_report" in st.session_state:
                del st.session_state["validation_report"]

            st.success("✅ Session cleared. Go back to Upload page to try again.")
            st.info("👈 Use the sidebar to navigate")

    with col2:
        if st.button("✅ Validate & Continue", type="primary", use_container_width=True):
            st.session_state["plan_approved"] = True
            st.success("✅ Plan approved!")
            st.info("👉 Go to the next page: **Validate & Apply Rules**")
            st.balloons()


def main():
    """Main entry point"""
    check_authentication()
    check_normalized_plan()
    show_review_page()


if __name__ == "__main__":
    main()
