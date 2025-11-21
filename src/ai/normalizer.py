"""GenAI-powered tagging plan normalizer using Gemini 2.5 Flash"""
import os
import io
import pandas as pd
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential

import google.generativeai as genai
from loguru import logger

from config.settings import settings
from config.schema import UniversalTaggingPlan, EventSchema, ParameterSchema


class TaggingPlanNormalizer:
    """Normalize tagging plans using Gemini 2.5 Flash with structured output"""

    def __init__(self):
        """Initialize GenAI client"""
        self.client = genai.Client(
            vertexai=True,
            project=settings.google_cloud_project,
            location=settings.genai_location
        )
        self.model = settings.genai_model
        logger.info(f"Initialized GenAI normalizer with model: {self.model}")

    def parse_excel_to_dataframe(self, excel_content: bytes) -> pd.DataFrame:
        """
        Parse Excel file to DataFrame

        Args:
            excel_content: Excel file content as bytes

        Returns:
            Parsed DataFrame
        """
        try:
            # Try to read all sheets and combine
            excel_file = io.BytesIO(excel_content)
            sheets = pd.read_excel(excel_file, sheet_name=None)

            # Combine all sheets
            dfs = []
            for sheet_name, df in sheets.items():
                df["source_sheet"] = sheet_name
                dfs.append(df)

            combined_df = pd.concat(dfs, ignore_index=True)
            logger.info(f"Parsed Excel with {len(combined_df)} rows from {len(sheets)} sheets")

            return combined_df

        except Exception as e:
            logger.error(f"Failed to parse Excel file: {e}")
            raise

    def create_normalization_prompt(self, excel_data: str) -> str:
        """
        Create prompt for GenAI to normalize tagging plan

        Args:
            excel_data: String representation of Excel data

        Returns:
            Formatted prompt
        """
        prompt = f"""You are a Google Analytics 4 (GA4) data governance expert. Your task is to analyze the provided tagging plan spreadsheet and normalize it into a structured universal format.

**Input Tagging Plan Data:**
{excel_data}

**Your Task:**
1. Identify all GA4 events in the spreadsheet
2. For each event, extract:
   - Event name (must be lowercase with underscores, e.g., 'purchase', 'page_view')
   - Event category (e.g., 'ecommerce', 'engagement', 'navigation')
   - Event description (what triggers this event)
   - All parameters for this event

3. For each parameter, extract:
   - Parameter name (lowercase with underscores)
   - Parameter type (string, number, boolean, array, or object)
   - Is required (true/false)
   - Validation rule (if any pattern, range, or constraint exists)
   - Description
   - Example value

4. Organize the output as a structured JSON following the UniversalTaggingPlan schema

**Important Guidelines:**
- Event names must follow GA4 naming conventions (lowercase, underscores, max 40 chars)
- Distinguish between standard GA4 events (page_view, purchase, etc.) and custom events
- Infer parameter types from examples or descriptions
- Mark parameters as required if they're indicated as mandatory/required
- Extract validation rules like regex patterns, value ranges, or enums
- If information is missing or unclear, use reasonable defaults
- Group events into logical categories (ecommerce, engagement, navigation, etc.)

**Output Format:**
Return a valid JSON object matching the UniversalTaggingPlan schema with:
- project_name: Name from the spreadsheet or "GA4 Tracking Plan"
- version: Version number if available, else "1.0"
- events: Array of EventSchema objects
- metadata: Any additional info (author, date, notes)

Ensure all event names and parameter names are properly formatted for GA4 (lowercase with underscores).
"""
        return prompt

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def generate_normalized_tagging_plan(
        self,
        excel_content: bytes,
        original_filename: str
    ) -> UniversalTaggingPlan:
        """
        Generate normalized tagging plan using Gemini with structured output

        Args:
            excel_content: Excel file content as bytes
            original_filename: Original filename for metadata

        Returns:
            UniversalTaggingPlan object
        """
        try:
            # Parse Excel to get data
            df = self.parse_excel_to_dataframe(excel_content)

            # Convert DataFrame to string representation for prompt
            excel_data_str = df.to_string(max_rows=100, max_cols=20)

            # Create prompt
            prompt = self.create_normalization_prompt(excel_data_str)

            # Configure generation with schema
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config={
                    "temperature": settings.genai_temperature,
                    "max_output_tokens": settings.genai_max_tokens,
                    "response_mime_type": "application/json",
                    "response_schema": {
                        "type": "object",
                        "properties": {
                            "project_name": {"type": "string"},
                            "version": {"type": "string"},
                            "events": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "event_name": {"type": "string"},
                                        "event_category": {"type": "string"},
                                        "description": {"type": "string"},
                                        "trigger_location": {"type": "string"},
                                        "frequency": {"type": "string"},
                                        "parameters": {
                                            "type": "array",
                                            "items": {
                                                "type": "object",
                                                "properties": {
                                                    "parameter_name": {"type": "string"},
                                                    "parameter_type": {"type": "string"},
                                                    "is_required": {"type": "boolean"},
                                                    "validation_rule": {"type": "string"},
                                                    "description": {"type": "string"},
                                                    "example_value": {"type": "string"}
                                                },
                                                "required": ["parameter_name", "parameter_type"]
                                            }
                                        }
                                    },
                                    "required": ["event_name", "event_category", "parameters"]
                                }
                            },
                            "metadata": {"type": "object"}
                        },
                        "required": ["project_name", "events"]
                    }
                }
            )

            # Parse response to Pydantic model
            import json
            response_data = json.loads(response.text)

            # Add metadata
            if "metadata" not in response_data:
                response_data["metadata"] = {}

            response_data["metadata"]["original_filename"] = original_filename
            response_data["metadata"]["normalized_by"] = "gemini-2.5-flash"

            # Validate and create UniversalTaggingPlan
            tagging_plan = UniversalTaggingPlan(**response_data)

            logger.info(
                f"Successfully normalized tagging plan: "
                f"{tagging_plan.total_events} events, "
                f"{tagging_plan.total_parameters} parameters"
            )

            return tagging_plan

        except Exception as e:
            logger.error(f"Failed to generate normalized tagging plan: {e}")
            raise

    def export_to_csv(self, tagging_plan: UniversalTaggingPlan) -> str:
        """
        Export UniversalTaggingPlan to CSV format

        Args:
            tagging_plan: Normalized tagging plan

        Returns:
            CSV content as string
        """
        try:
            rows = tagging_plan.to_csv_rows()
            df = pd.DataFrame(rows)

            # Generate CSV
            csv_content = df.to_csv(index=False)

            logger.info(f"Exported {len(rows)} rows to CSV")
            return csv_content

        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            raise

    def validate_tagging_plan(self, tagging_plan: UniversalTaggingPlan) -> dict:
        """
        Validate tagging plan for common issues

        Args:
            tagging_plan: Tagging plan to validate

        Returns:
            Validation report dict
        """
        issues = []
        warnings = []

        # Check for duplicate event names
        event_names = [event.event_name for event in tagging_plan.events]
        duplicates = set([name for name in event_names if event_names.count(name) > 1])
        if duplicates:
            warnings.append(f"Duplicate event names found: {', '.join(duplicates)}")

        # Check for events without parameters
        for event in tagging_plan.events:
            if not event.parameters:
                warnings.append(f"Event '{event.event_name}' has no parameters")

        # Check for missing validation rules on required parameters
        for event in tagging_plan.events:
            for param in event.parameters:
                if param.is_required and not param.validation_rule:
                    warnings.append(
                        f"Required parameter '{param.parameter_name}' in event "
                        f"'{event.event_name}' has no validation rule"
                    )

        # Check event name format
        for event in tagging_plan.events:
            if not event.event_name.islower() or ' ' in event.event_name:
                issues.append(
                    f"Event name '{event.event_name}' doesn't follow GA4 conventions "
                    "(should be lowercase with underscores)"
                )

        report = {
            "is_valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "summary": {
                "total_events": tagging_plan.total_events,
                "total_parameters": tagging_plan.total_parameters,
                "required_parameters": tagging_plan.required_parameters_count,
                "event_categories": list(set(e.event_category for e in tagging_plan.events))
            }
        }

        logger.info(
            f"Validation complete: {len(issues)} issues, {len(warnings)} warnings"
        )

        return report
