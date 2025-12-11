"""GenAI-powered tagging plan normalizer using Gemini 2.5 Flash"""
import os
import io
import pandas as pd
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential

from google import genai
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

    def parse_excel_sheets(self, excel_content: bytes) -> dict:
        """
        Parse Excel file and return sheets separately for chunked processing

        Args:
            excel_content: Excel file content as bytes

        Returns:
            Dictionary of sheet_name -> DataFrame
        """
        try:
            excel_file = io.BytesIO(excel_content)
            sheets = pd.read_excel(excel_file, sheet_name=None)
            logger.info(f"Parsed Excel with {len(sheets)} sheets")
            return sheets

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
    def _process_chunk(self, chunk_data: str, chunk_id: str) -> dict:
        """
        Process a single chunk of data with GenAI

        Args:
            chunk_data: String representation of chunk data
            chunk_id: Identifier for this chunk (for logging)

        Returns:
            Raw JSON response as dict
        """
        import json

        prompt = self.create_normalization_prompt(chunk_data)

        logger.info(f"Processing {chunk_id} (data size: {len(chunk_data)} chars)")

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

        try:
            response_data = json.loads(response.text)
            logger.info(f"Successfully processed {chunk_id}: {len(response_data.get('events', []))} events")
            return response_data
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON response from GenAI for {chunk_id}: {e}")
            logger.error(f"Response text (first 1000 chars): {response.text[:1000]}")
            raise ValueError(
                f"GenAI returned invalid JSON for {chunk_id}. Error: {e}"
            )

    def _prepare_dataframe(self, df: pd.DataFrame, max_cell_length: int = 200) -> pd.DataFrame:
        """
        Clean and prepare DataFrame for GenAI processing

        Args:
            df: Input DataFrame
            max_cell_length: Maximum characters per cell (truncate longer values)

        Returns:
            Cleaned DataFrame
        """
        # Drop completely empty columns and rows
        df_clean = df.dropna(axis=1, how='all').dropna(axis=0, how='all')
        # Replace NaN with empty string
        df_clean = df_clean.fillna("")

        # Truncate cell values to prevent massive text
        for col in df_clean.columns:
            if df_clean[col].dtype == 'object':  # String columns
                df_clean[col] = df_clean[col].astype(str).apply(
                    lambda x: x[:max_cell_length] + '...' if len(x) > max_cell_length else x
                )

        return df_clean

    def generate_normalized_tagging_plan(
        self,
        excel_content: bytes,
        original_filename: str
    ) -> UniversalTaggingPlan:
        """
        Generate normalized tagging plan using Gemini with chunked processing

        Args:
            excel_content: Excel file content as bytes
            original_filename: Original filename for metadata

        Returns:
            UniversalTaggingPlan object
        """
        try:
            # Parse Excel sheets separately
            sheets = self.parse_excel_sheets(excel_content)

            # Determine chunking strategy based on data size
            total_rows = sum(len(df) for df in sheets.values())
            logger.info(f"Total rows across all sheets: {total_rows}")

            all_events = []
            project_name = "GA4 Tracking Plan"
            version = "1.0"

            # Process small files (< 200 rows) in one go
            if total_rows < 200:
                logger.info("Small file detected - processing in single batch")
                df = self.parse_excel_to_dataframe(excel_content)
                
                # Clean DataFrame
                df_clean = self._prepare_dataframe(df)
                
                excel_data_str = df_clean.to_string(max_rows=200, max_cols=20, index=False)
                response_data = self._process_chunk(excel_data_str, "full_file")

                project_name = response_data.get("project_name", project_name)
                version = response_data.get("version", version)
                all_events = response_data.get("events", [])

            # Process large files sheet-by-sheet
            else:
                logger.info(f"Large file detected ({len(sheets)} sheets) - processing sheet-by-sheet")

                for idx, (sheet_name, df) in enumerate(sheets.items(), 1):
                    if df.empty:
                        logger.warning(f"Skipping empty sheet: {sheet_name}")
                        continue

                    # Clean DataFrame first
                    df_clean = self._prepare_dataframe(df)

                    # Start with small chunk and adjust if needed
                    max_rows_per_chunk = 10
                    max_chunk_size = 15000  # Target max 15KB per chunk

                    # Try to find optimal chunk size
                    chunk_data = df_clean.head(max_rows_per_chunk).to_string(max_cols=15, index=False)

                    # If still too large, reduce further
                    if len(chunk_data) > max_chunk_size:
                        max_rows_per_chunk = 5
                        chunk_data = df_clean.head(max_rows_per_chunk).to_string(max_cols=10, index=False)
                        logger.warning(
                            f"Sheet {sheet_name} has very wide data. "
                            f"Reduced to {max_rows_per_chunk} rows and 10 cols"
                        )

                    chunk_id = f"sheet_{idx}/{len(sheets)} ({sheet_name})"
                    logger.info(
                        f"Prepared {chunk_id}: {max_rows_per_chunk} rows, "
                        f"chunk size: {len(chunk_data)} chars"
                    )

                    try:
                        response_data = self._process_chunk(chunk_data, chunk_id)

                        # Use project name and version from first successful response
                        if idx == 1:
                            project_name = response_data.get("project_name", project_name)
                            version = response_data.get("version", version)

                        # Collect events from this chunk
                        chunk_events = response_data.get("events", [])
                        all_events.extend(chunk_events)

                        logger.info(f"Collected {len(chunk_events)} events from {chunk_id}")

                    except Exception as e:
                        logger.warning(f"Failed to process {chunk_id}: {e}. Skipping this sheet.")
                        continue

            # Deduplicate events by event_name (keep first occurrence)
            seen_events = set()
            unique_events = []
            for event in all_events:
                event_name = event.get("event_name", "")
                if event_name and event_name not in seen_events:
                    seen_events.add(event_name)
                    unique_events.append(event)

            logger.info(f"Total events after deduplication: {len(unique_events)} (from {len(all_events)} raw events)")

            # Build final response
            final_response = {
                "project_name": project_name,
                "version": version,
                "events": unique_events,
                "metadata": {
                    "original_filename": original_filename,
                    "normalized_by": "gemini-2.5-flash",
                    "total_sheets_processed": len(sheets),
                    "chunked_processing": total_rows >= 200
                }
            }

            # Validate and create UniversalTaggingPlan
            tagging_plan = UniversalTaggingPlan(**final_response)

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

    def estimate_cost(self, excel_content: bytes) -> dict:
        """
        Estimate token usage and cost for normalization

        Args:
            excel_content: Excel file content as bytes

        Returns:
            Dictionary with estimated metrics
        """
        try:
            sheets = self.parse_excel_sheets(excel_content)
            total_input_chars = 0
            
            # Calculate input size based on cleaned data
            for sheet_name, df in sheets.items():
                if df.empty:
                    continue
                    
                df_clean = self._prepare_dataframe(df)
                # Use the same to_string parameters as actual processing
                chunk_data = df_clean.to_string(max_cols=20, index=False)
                total_input_chars += len(chunk_data)
                
            # Add prompt template overhead (approx 1000 chars)
            total_input_chars += 1000 * len(sheets)

            # Heuristic: 1 token ~= 4 characters
            estimated_input_tokens = int(total_input_chars / 4)
            
            # Heuristic: Output is roughly proportional to input for this task
            # (structured JSON output is verbose)
            estimated_output_tokens = int(estimated_input_tokens * 1.5)
            
            # Calculate cost
            input_cost = (estimated_input_tokens / 1_000_000) * settings.genai_input_price_per_1m
            output_cost = (estimated_output_tokens / 1_000_000) * settings.genai_output_price_per_1m
            total_cost = input_cost + output_cost

            return {
                "estimated_input_tokens": estimated_input_tokens,
                "estimated_output_tokens": estimated_output_tokens,
                "estimated_total_cost": round(total_cost, 4),
                "currency": "USD"
            }

        except Exception as e:
            logger.error(f"Failed to estimate cost: {e}")
            return {
                "estimated_input_tokens": 0,
                "estimated_output_tokens": 0,
                "estimated_total_cost": 0.0,
                "currency": "USD",
                "error": str(e)
            }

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
