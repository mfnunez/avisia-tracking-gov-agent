"""Page 4: Validate and Apply Dataplex Rules"""
import streamlit as st
import pandas as pd
from datetime import datetime

from src.auth.oauth_handler import is_authenticated, get_current_user
from src.governance.dataplex_rules import DataplexRuleGenerator
from src.governance.bigquery_validator import BigQueryValidator
from src.utils.logger import setup_logger
from config.settings import settings

logger = setup_logger()

st.set_page_config(
    page_title="Validate & Apply Rules",
    page_icon="✅",
    layout="wide"
)


def check_authentication():
    """Check if user is authenticated"""
    if not is_authenticated():
        st.error("🔐 You must be authenticated to access this page")
        st.stop()


def check_plan_approved():
    """Check if plan is approved"""
    if not st.session_state.get("plan_approved"):
        st.warning("⚠️ Please review and approve the normalized plan first")
        st.info("Go to the **Review Normalized Plan** page")
        st.stop()


def show_validate_page():
    """Display validation and rules application page"""
    user = get_current_user()
    tagging_plan = st.session_state["normalized_tagging_plan"]

    st.title("✅ Validate & Apply Dataplex Rules")
    st.markdown(f"Welcome, **{user.get('name')}**!")

    st.markdown("---")

    # Generate Rules Preview
    st.markdown("## 🛡️ Generated Data Quality Rules")

    with st.spinner("🔄 Generating Dataplex rules..."):
        try:
            rule_generator = DataplexRuleGenerator()
            rules = rule_generator.generate_rules_from_tagging_plan(tagging_plan)
            rules_summary = rule_generator.generate_rules_summary(rules)

            st.session_state["dataplex_rules"] = rules
            st.session_state["rules_summary"] = rules_summary

            # Summary metrics
            st.markdown("### 📊 Rules Summary")

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Total Rules", rules_summary["total_rules"])
            with col2:
                completeness_count = rules_summary["by_dimension"].get("COMPLETENESS", 0)
                st.metric("Completeness", completeness_count)
            with col3:
                validity_count = rules_summary["by_dimension"].get("VALIDITY", 0)
                st.metric("Validity", validity_count)
            with col4:
                uniqueness_count = rules_summary["by_dimension"].get("UNIQUENESS", 0)
                st.metric("Uniqueness", uniqueness_count)

            # Rules by dimension
            st.markdown("### 📋 Rules by Dimension")

            for dimension, count in rules_summary["by_dimension"].items():
                st.write(f"**{dimension}**: {count} rules")

            # Detailed rules table
            st.markdown("### 📄 Detailed Rules")

            rules_df = pd.DataFrame([
                {
                    "Event": rule.get("event_name", "N/A"),
                    "Parameter": rule.get("parameter_name", "N/A"),
                    "Dimension": rule["dimension"],
                    "Rule Type": rule["rule_type"],
                    "Threshold": f"{rule.get('threshold', 1.0) * 100:.0f}%",
                    "Description": rule["description"]
                }
                for rule in rules
            ])

            st.dataframe(rules_df, use_container_width=True, height=400)

            # Download rules
            csv_rules = rules_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Rules (CSV)",
                data=csv_rules,
                file_name="dataplex_rules.csv",
                mime="text/csv",
                use_container_width=True
            )

        except Exception as e:
            st.error(f"❌ Failed to generate rules: {e}")
            logger.error(f"Rule generation error: {e}")
            st.stop()

    # BigQuery Target
    st.markdown("---")
    st.markdown("## 🎯 Target BigQuery Dataset")

    st.info(f"""
    **Project**: `{settings.google_cloud_project}`

    **Dataset**: `{settings.bq_dataset_id}`

    **Tables**: `{settings.bq_table_pattern}`

    These rules will be applied to validate GA4 event data in BigQuery.
    """)

    # Check current data quality
    st.markdown("---")
    st.markdown("## 🔍 Current Data Quality Check")

    if st.button("🔍 Run Quick Quality Check", use_container_width=True):
        with st.spinner("🔄 Checking BigQuery data quality..."):
            try:
                validator = BigQueryValidator()
                quality_report = validator.check_data_quality_issues()

                st.markdown("### 📊 Quality Report")

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("Total Events", f"{quality_report['total_events']:,}")
                with col2:
                    st.metric("Unique Events", quality_report['unique_events'])
                with col3:
                    st.metric("Quality Score", f"{quality_report['quality_score']:.1f}%")

                # Issues
                st.markdown("### ⚠️ Data Quality Issues")

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("Null Event Names", quality_report['null_event_names'])
                with col2:
                    st.metric("Null User IDs", quality_report['null_user_ids'])
                with col3:
                    st.metric("Null Timestamps", quality_report['null_timestamps'])

                if quality_report['quality_score'] >= 95:
                    st.success("✅ Data quality is excellent!")
                elif quality_report['quality_score'] >= 80:
                    st.warning("⚠️ Data quality needs improvement")
                else:
                    st.error("❌ Data quality is poor - rules will help!")

            except Exception as e:
                st.error(f"❌ Quality check failed: {e}")
                logger.error(f"Quality check error: {e}")

    # Apply Rules
    st.markdown("---")
    st.markdown("## 🚀 Apply Dataplex Rules")

    st.warning("""
    **⚠️ Important**: Applying rules will create a new Dataplex data quality scan
    that will monitor your BigQuery dataset. Make sure you have the necessary permissions:
    - `dataplex.datascans.create`
    - `dataplex.datascans.run`
    - `bigquery.tables.get`
    """)

    scan_name = st.text_input(
        "Scan Name",
        value=f"ga4_governance_{datetime.now().strftime('%Y%m%d')}",
        help="Name for the Dataplex scan"
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("📋 Preview Rules Only", type="secondary", use_container_width=True):
            st.info("Rules preview is shown above. No action taken.")

    with col2:
        apply_rules = st.button("🚀 Apply Rules to BigQuery", type="primary", use_container_width=True)

    if apply_rules:
        if not scan_name:
            st.error("Please provide a scan name")
            st.stop()

        with st.spinner("🔄 Creating Dataplex scan..."):
            try:
                rules = st.session_state["dataplex_rules"]
                rule_generator = DataplexRuleGenerator()

                # Create scan
                scan_resource_name = rule_generator.create_dataplex_scan(
                    scan_name=scan_name,
                    rules=rules
                )

                st.success(f"✅ Dataplex scan created successfully!")
                st.code(scan_resource_name)

                st.session_state["scan_resource_name"] = scan_resource_name

                logger.info(f"User {user.get('email')} created scan: {scan_resource_name}")

                # Run scan
                st.markdown("### 🏃 Running Initial Scan")

                with st.spinner("🔄 Running data quality scan... This may take a few minutes."):
                    try:
                        job_info = rule_generator.run_scan(scan_resource_name)

                        st.success(f"✅ Scan job started!")
                        st.json(job_info)

                        st.info("""
                        **Next Steps:**
                        - The scan is now running in the background
                        - You can monitor progress in the Dataplex console
                        - Results will be available once the scan completes (typically 5-10 minutes)
                        - View results in the [Dataplex Console](https://console.cloud.google.com/dataplex)
                        """)

                        st.balloons()

                    except Exception as e:
                        st.warning(f"Scan created but failed to run automatically: {e}")
                        st.info("You can manually run the scan from the Dataplex console")

            except Exception as e:
                st.error(f"❌ Failed to create Dataplex scan: {e}")
                logger.error(f"Scan creation error: {e}")

    # Completion
    if "scan_resource_name" in st.session_state:
        st.markdown("---")
        st.markdown("## 🎉 Process Complete!")

        st.success("""
        ✅ **Congratulations!** Your GA4 tracking governance is now active.

        **What happens now:**
        1. Dataplex will continuously monitor your BigQuery data
        2. Data quality scores will be calculated regularly
        3. Issues will be flagged for investigation
        4. You'll maintain high data quality standards automatically

        **Next Steps:**
        - Monitor your data quality in the [Dataplex Console](https://console.cloud.google.com/dataplex)
        - Set up alerting for quality threshold breaches
        - Review and iterate on your tagging plan as needed
        """)

        st.markdown("### 📊 Resources")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("""
            **Documentation:**
            - [Google Cloud Dataplex Docs](https://cloud.google.com/dataplex/docs)
            - [GA4 Best Practices](https://support.google.com/analytics/topic/9303475)
            """)

        with col2:
            st.markdown("""
            **Tools:**
            - [Dataplex Console](https://console.cloud.google.com/dataplex)
            - [BigQuery Console](https://console.cloud.google.com/bigquery)
            """)


def main():
    """Main entry point"""
    check_authentication()
    check_plan_approved()
    show_validate_page()


if __name__ == "__main__":
    main()
