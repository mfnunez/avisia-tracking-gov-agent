"""Page 2: Upload Tagging Plan"""
import streamlit as st
from pathlib import Path

from src.auth.adc_handler import is_authenticated, get_current_user
from src.storage.gcs_handler import GCSHandler
from src.utils.logger import setup_logger
from config.settings import settings

logger = setup_logger()

st.set_page_config(
    page_title="Upload Tagging Plan",
    page_icon="📤",
    layout="wide"
)


def check_authentication():
    """Check if user is authenticated"""
    if not is_authenticated():
        st.error("🔐 You must be authenticated to access this page")
        st.info("Please go back to the home page and authenticate with Google Cloud")
        st.stop()


def show_upload_page():
    """Display upload page"""
    user = get_current_user()

    st.title("📤 Upload Your GA4 Tagging Plan")
    st.markdown(f"Welcome, **{user.get('name')}**!")

    st.markdown("---")

    # Instructions
    st.markdown("## 📋 Instructions")
    st.info("""
    Upload your GA4 tagging plan spreadsheet (Excel format). The file should contain:
    - Event names and their descriptions
    - Event parameters and data types
    - Validation rules or constraints
    - Example values (optional but helpful)

    **Supported formats**: `.xlsx`, `.xls`
    """)

    # File uploader
    st.markdown("## 📁 Select Your File")
    uploaded_file = st.file_uploader(
        "Choose a tagging plan file",
        type=["xlsx", "xls"],
        help="Upload your GA4 tagging plan spreadsheet"
    )

    if uploaded_file is not None:
        # Show file details
        st.success(f"✅ File uploaded: **{uploaded_file.name}**")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Filename", uploaded_file.name)
        with col2:
            st.metric("Size", f"{uploaded_file.size / 1024:.2f} KB")
        with col3:
            file_ext = Path(uploaded_file.name).suffix
            st.metric("Format", file_ext)

        # Preview option
        with st.expander("👀 Preview File Contents"):
            try:
                import pandas as pd
                import io

                # Read Excel file
                excel_file = io.BytesIO(uploaded_file.getvalue())
                sheets = pd.read_excel(excel_file, sheet_name=None)

                st.write(f"**📊 Found {len(sheets)} sheet(s):**")

                for sheet_name, df in sheets.items():
                    st.write(f"**Sheet: {sheet_name}** ({len(df)} rows, {len(df.columns)} columns)")
                    # Convert all columns to string for preview to avoid Arrow type errors
                    df_preview = df.head(10).astype(str)
                    st.dataframe(df_preview, width='stretch')

            except Exception as e:
                st.error(f"Failed to preview file: {e}")

        # Cost Estimation
        st.markdown("---")
        st.markdown("## 💰 Cost Estimation")
        
        from src.ai.normalizer import TaggingPlanNormalizer
        normalizer = TaggingPlanNormalizer()
        
        with st.spinner("Calculating estimated cost..."):
            uploaded_file.seek(0)
            estimates = normalizer.estimate_cost(uploaded_file.getvalue())
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Est. Input Tokens", f"{estimates['estimated_input_tokens']:,}")
            with col2:
                st.metric("Est. Output Tokens", f"{estimates['estimated_output_tokens']:,}")
            with col3:
                st.metric(
                    "Est. Total Cost", 
                    f"${estimates['estimated_total_cost']:.4f}",
                    help="Based on Gemini 1.5 Flash pricing"
                )
                
            if estimates.get("error"):
                st.warning(f"⚠️ Could not estimate cost: {estimates['error']}")
            else:
                st.caption("ℹ️ These are rough estimates based on character count. Actual usage may vary.")

        # Upload button
        st.markdown("---")
        st.markdown("## 🚀 Ready to Process?")

        if st.button("📤 Upload to Cloud Storage & Normalize", type="primary", use_container_width=True):
            with st.spinner("⏳ Uploading file to GCS..."):
                try:
                    # Upload to GCS
                    gcs_handler = GCSHandler()
                    uploaded_file.seek(0)  # Reset file pointer
                    gcs_uri = gcs_handler.upload_tagging_plan(
                        uploaded_file,
                        uploaded_file.name
                    )

                    # Store in session state
                    st.session_state["uploaded_file_uri"] = gcs_uri
                    st.session_state["uploaded_file_name"] = uploaded_file.name
                    st.session_state["uploaded_file_content"] = uploaded_file.getvalue()

                    st.success(f"✅ Successfully uploaded to: `{gcs_uri}`")
                    logger.info(f"User {user.get('email')} uploaded file: {gcs_uri}")

                    # Trigger normalization
                    st.info("🤖 Starting AI normalization...")
                    
                    # Normalizer already initialized above

                    with st.spinner("🧠 AI is analyzing your tagging plan... This may take 30-60 seconds."):
                        try:
                            # Generate normalized plan
                            uploaded_file.seek(0)
                            tagging_plan = normalizer.generate_normalized_tagging_plan(
                                uploaded_file.getvalue(),
                                uploaded_file.name
                            )

                            # Export to CSV
                            csv_content = normalizer.export_to_csv(tagging_plan)

                            # Save to GCS
                            csv_uri = gcs_handler.save_normalized_csv(
                                csv_content,
                                uploaded_file.name
                            )

                            # Store in session state
                            st.session_state["normalized_tagging_plan"] = tagging_plan
                            st.session_state["normalized_csv_content"] = csv_content
                            st.session_state["normalized_csv_uri"] = csv_uri

                            # Validate
                            validation_report = normalizer.validate_tagging_plan(tagging_plan)
                            st.session_state["validation_report"] = validation_report

                            st.success("✅ Normalization complete!")
                            st.balloons()

                            # Show summary
                            st.markdown("### 📊 Normalization Summary")
                            col1, col2, col3 = st.columns(3)

                            with col1:
                                st.metric("Total Events", tagging_plan.total_events)
                            with col2:
                                st.metric("Total Parameters", tagging_plan.total_parameters)
                            with col3:
                                st.metric("Required Parameters", tagging_plan.required_parameters_count)

                            st.info("👉 Go to the next page: **Review Normalized Plan**")

                        except Exception as e:
                            st.error(f"❌ Normalization failed: {e}")
                            logger.error(f"Normalization error: {e}")

                except Exception as e:
                    st.error(f"❌ Upload failed: {e}")
                    logger.error(f"Upload error: {e}")

    else:
        st.info("👆 Please upload a file to continue")

    # Show recent uploads
    st.markdown("---")
    st.markdown("## 📂 Recent Uploads")

    try:
        gcs_handler = GCSHandler()
        recent_files = gcs_handler.list_tagging_plans(limit=5)

        if recent_files:
            for file_info in recent_files:
                with st.expander(f"📄 {Path(file_info['name']).name}"):
                    st.write(f"**URI**: `{file_info['uri']}`")
                    st.write(f"**Size**: {file_info['size'] / 1024:.2f} KB")
                    st.write(f"**Updated**: {file_info['updated']}")
        else:
            st.info("No recent uploads found")

    except Exception as e:
        st.warning(f"Could not load recent uploads: {e}")


def main():
    """Main entry point"""
    check_authentication()
    show_upload_page()


if __name__ == "__main__":
    main()
