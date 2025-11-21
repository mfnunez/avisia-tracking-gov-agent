"""Google Cloud Storage handler for file operations"""
import io
from pathlib import Path
from typing import Optional, BinaryIO
from datetime import datetime

from google.cloud import storage
from google.api_core.exceptions import GoogleAPIError
from loguru import logger

from config.settings import settings


class GCSHandler:
    """Handle file upload/download operations with GCS"""

    def __init__(self):
        """Initialize GCS client"""
        self.client = storage.Client(project=settings.google_cloud_project)
        self.bucket = self.client.bucket(settings.gcs_bucket_name)
        logger.info(f"GCS Handler initialized for bucket: {settings.gcs_bucket_name}")

    def upload_tagging_plan(
        self,
        file_content: BinaryIO,
        filename: str,
        content_type: str = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    ) -> str:
        """
        Upload tagging plan spreadsheet to GCS

        Args:
            file_content: File content as binary stream
            filename: Original filename
            content_type: MIME type of the file

        Returns:
            GCS URI of uploaded file
        """
        try:
            # Create timestamped filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            gcs_filename = f"{settings.gcs_tagging_plan_prefix}{timestamp}_{filename}"

            # Upload to GCS
            blob = self.bucket.blob(gcs_filename)
            blob.upload_from_file(file_content, content_type=content_type)

            gcs_uri = f"gs://{settings.gcs_bucket_name}/{gcs_filename}"
            logger.info(f"Uploaded tagging plan to: {gcs_uri}")

            return gcs_uri

        except GoogleAPIError as e:
            logger.error(f"Failed to upload file to GCS: {e}")
            raise

    def download_tagging_plan(self, gcs_uri: str) -> bytes:
        """
        Download tagging plan from GCS

        Args:
            gcs_uri: Full GCS URI (gs://bucket/path/file.xlsx)

        Returns:
            File content as bytes
        """
        try:
            # Extract blob name from URI
            blob_name = gcs_uri.replace(f"gs://{settings.gcs_bucket_name}/", "")
            blob = self.bucket.blob(blob_name)

            # Download to memory
            content = blob.download_as_bytes()
            logger.info(f"Downloaded {len(content)} bytes from: {gcs_uri}")

            return content

        except GoogleAPIError as e:
            logger.error(f"Failed to download file from GCS: {e}")
            raise

    def save_normalized_csv(
        self,
        csv_content: str,
        original_filename: str
    ) -> str:
        """
        Save normalized tagging plan CSV to GCS

        Args:
            csv_content: CSV content as string
            original_filename: Original Excel filename for reference

        Returns:
            GCS URI of saved CSV
        """
        try:
            # Create CSV filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_name = Path(original_filename).stem
            gcs_filename = f"{settings.gcs_normalized_prefix}{timestamp}_{base_name}_normalized.csv"

            # Upload to GCS
            blob = self.bucket.blob(gcs_filename)
            blob.upload_from_string(csv_content, content_type="text/csv")

            gcs_uri = f"gs://{settings.gcs_bucket_name}/{gcs_filename}"
            logger.info(f"Saved normalized CSV to: {gcs_uri}")

            return gcs_uri

        except GoogleAPIError as e:
            logger.error(f"Failed to save CSV to GCS: {e}")
            raise

    def download_normalized_csv(self, gcs_uri: str) -> str:
        """
        Download normalized CSV from GCS

        Args:
            gcs_uri: Full GCS URI

        Returns:
            CSV content as string
        """
        try:
            blob_name = gcs_uri.replace(f"gs://{settings.gcs_bucket_name}/", "")
            blob = self.bucket.blob(blob_name)

            content = blob.download_as_text()
            logger.info(f"Downloaded normalized CSV from: {gcs_uri}")

            return content

        except GoogleAPIError as e:
            logger.error(f"Failed to download CSV from GCS: {e}")
            raise

    def list_tagging_plans(self, limit: int = 10) -> list[dict]:
        """
        List recent tagging plan uploads

        Args:
            limit: Maximum number of files to return

        Returns:
            List of file metadata dicts
        """
        try:
            blobs = self.client.list_blobs(
                self.bucket,
                prefix=settings.gcs_tagging_plan_prefix,
                max_results=limit
            )

            files = []
            for blob in blobs:
                files.append({
                    "name": blob.name,
                    "uri": f"gs://{settings.gcs_bucket_name}/{blob.name}",
                    "size": blob.size,
                    "updated": blob.updated,
                    "content_type": blob.content_type
                })

            logger.info(f"Listed {len(files)} tagging plan files")
            return files

        except GoogleAPIError as e:
            logger.error(f"Failed to list files: {e}")
            raise

    def delete_file(self, gcs_uri: str) -> bool:
        """
        Delete a file from GCS

        Args:
            gcs_uri: Full GCS URI

        Returns:
            True if deleted successfully
        """
        try:
            blob_name = gcs_uri.replace(f"gs://{settings.gcs_bucket_name}/", "")
            blob = self.bucket.blob(blob_name)
            blob.delete()

            logger.info(f"Deleted file: {gcs_uri}")
            return True

        except GoogleAPIError as e:
            logger.error(f"Failed to delete file: {e}")
            return False
