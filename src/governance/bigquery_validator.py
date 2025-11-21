"""BigQuery data validator for GA4 events"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from google.cloud import bigquery
from google.api_core.exceptions import GoogleAPIError
from loguru import logger

from config.settings import settings


class BigQueryValidator:
    """Validate GA4 data in BigQuery against tagging plan"""

    def __init__(self):
        """Initialize BigQuery client"""
        self.client = bigquery.Client(project=settings.google_cloud_project)
        self.dataset_id = settings.bq_dataset_id
        self.project_id = settings.google_cloud_project
        logger.info("Initialized BigQuery validator")

    def get_available_event_tables(
        self,
        days_back: int = 7
    ) -> List[str]:
        """
        Get list of available event tables

        Args:
            days_back: Number of days to look back

        Returns:
            List of table IDs
        """
        try:
            dataset_ref = self.client.dataset(self.dataset_id)
            tables = list(self.client.list_tables(dataset_ref))

            # Filter for events_* tables
            event_tables = []
            for table in tables:
                if table.table_id.startswith("events_"):
                    event_tables.append(table.table_id)

            logger.info(f"Found {len(event_tables)} event tables")
            return sorted(event_tables, reverse=True)[:days_back]

        except GoogleAPIError as e:
            logger.error(f"Failed to list tables: {e}")
            raise

    def query_event_summary(
        self,
        event_name: Optional[str] = None,
        date_suffix: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Query event summary from BigQuery

        Args:
            event_name: Specific event name to filter (optional)
            date_suffix: Specific date suffix like "20240101" (optional)

        Returns:
            List of event summaries
        """
        try:
            # Build table reference
            if date_suffix:
                table_ref = f"{self.project_id}.{self.dataset_id}.events_{date_suffix}"
            else:
                # Use latest table
                tables = self.get_available_event_tables(days_back=1)
                if not tables:
                    raise ValueError("No event tables found")
                table_ref = f"{self.project_id}.{self.dataset_id}.{tables[0]}"

            # Build query
            query = f"""
            SELECT
                event_name,
                COUNT(*) as event_count,
                COUNT(DISTINCT user_pseudo_id) as unique_users,
                COUNTIF(event_params IS NULL) as missing_params_count
            FROM `{table_ref}`
            """

            if event_name:
                query += f"\nWHERE event_name = '{event_name}'"

            query += "\nGROUP BY event_name\nORDER BY event_count DESC"

            # Execute query
            results = self.client.query(query).result()

            summary = []
            for row in results:
                summary.append({
                    "event_name": row.event_name,
                    "event_count": row.event_count,
                    "unique_users": row.unique_users,
                    "missing_params_count": row.missing_params_count
                })

            logger.info(f"Retrieved summary for {len(summary)} events")
            return summary

        except GoogleAPIError as e:
            logger.error(f"Failed to query event summary: {e}")
            raise

    def validate_event_parameters(
        self,
        event_name: str,
        expected_parameters: List[str],
        date_suffix: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validate that event has expected parameters

        Args:
            event_name: Event name to validate
            expected_parameters: List of expected parameter names
            date_suffix: Date suffix for table (optional)

        Returns:
            Validation results
        """
        try:
            # Build table reference
            if date_suffix:
                table_ref = f"{self.project_id}.{self.dataset_id}.events_{date_suffix}"
            else:
                tables = self.get_available_event_tables(days_back=1)
                if not tables:
                    raise ValueError("No event tables found")
                table_ref = f"{self.project_id}.{self.dataset_id}.{tables[0]}"

            # Query for parameter presence
            query = f"""
            WITH event_params_unnested AS (
                SELECT
                    event_params.key as param_name,
                    event_params.value as param_value
                FROM `{table_ref}`,
                UNNEST(event_params) as event_params
                WHERE event_name = '{event_name}'
            )
            SELECT
                param_name,
                COUNT(*) as occurrence_count,
                COUNTIF(param_value.string_value IS NOT NULL) as has_string,
                COUNTIF(param_value.int_value IS NOT NULL) as has_int,
                COUNTIF(param_value.float_value IS NOT NULL) as has_float,
                COUNTIF(param_value.double_value IS NOT NULL) as has_double
            FROM event_params_unnested
            GROUP BY param_name
            """

            results = self.client.query(query).result()

            found_params = {}
            for row in results:
                found_params[row.param_name] = {
                    "occurrence_count": row.occurrence_count,
                    "has_string": row.has_string,
                    "has_int": row.has_int,
                    "has_float": row.has_float,
                    "has_double": row.has_double
                }

            # Check for missing parameters
            missing_params = [p for p in expected_parameters if p not in found_params]

            validation_result = {
                "event_name": event_name,
                "expected_parameters": expected_parameters,
                "found_parameters": list(found_params.keys()),
                "missing_parameters": missing_params,
                "parameter_details": found_params,
                "is_valid": len(missing_params) == 0
            }

            logger.info(
                f"Validated parameters for '{event_name}': "
                f"{len(found_params)} found, {len(missing_params)} missing"
            )

            return validation_result

        except GoogleAPIError as e:
            logger.error(f"Failed to validate parameters: {e}")
            raise

    def check_data_quality_issues(
        self,
        date_suffix: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Check for common data quality issues

        Args:
            date_suffix: Date suffix for table (optional)

        Returns:
            Data quality report
        """
        try:
            # Build table reference
            if date_suffix:
                table_ref = f"{self.project_id}.{self.dataset_id}.events_{date_suffix}"
            else:
                tables = self.get_available_event_tables(days_back=1)
                if not tables:
                    raise ValueError("No event tables found")
                table_ref = f"{self.project_id}.{self.dataset_id}.{tables[0]}"

            # Query for quality issues
            query = f"""
            SELECT
                COUNT(*) as total_events,
                COUNTIF(event_name IS NULL) as null_event_names,
                COUNTIF(user_pseudo_id IS NULL) as null_user_ids,
                COUNTIF(event_timestamp IS NULL) as null_timestamps,
                COUNT(DISTINCT event_name) as unique_events,
                COUNT(DISTINCT user_pseudo_id) as unique_users
            FROM `{table_ref}`
            """

            result = list(self.client.query(query).result())[0]

            report = {
                "table": table_ref,
                "total_events": result.total_events,
                "null_event_names": result.null_event_names,
                "null_user_ids": result.null_user_ids,
                "null_timestamps": result.null_timestamps,
                "unique_events": result.unique_events,
                "unique_users": result.unique_users,
                "quality_score": self._calculate_quality_score(result)
            }

            logger.info(f"Data quality check complete. Score: {report['quality_score']:.2f}")
            return report

        except GoogleAPIError as e:
            logger.error(f"Failed to check data quality: {e}")
            raise

    def _calculate_quality_score(self, result) -> float:
        """Calculate overall data quality score (0-100)"""
        if result.total_events == 0:
            return 0.0

        null_rate = (
            result.null_event_names +
            result.null_user_ids +
            result.null_timestamps
        ) / (result.total_events * 3)

        quality_score = (1 - null_rate) * 100
        return round(quality_score, 2)
