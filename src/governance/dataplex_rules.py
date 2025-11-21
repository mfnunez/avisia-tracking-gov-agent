"""Dataplex data quality rules generator"""
from typing import List, Dict, Any
from datetime import datetime

from google.cloud import dataplex_v1
from google.api_core.exceptions import GoogleAPIError
from loguru import logger

from config.settings import settings
from config.schema import UniversalTaggingPlan, EventSchema, ParameterSchema


class DataplexRuleGenerator:
    """Generate and apply Dataplex data quality rules from tagging plans"""

    def __init__(self):
        """Initialize Dataplex client"""
        self.client = dataplex_v1.DataScanServiceClient()
        self.project_id = settings.google_cloud_project
        self.region = settings.google_cloud_region
        self.dataset_id = settings.bq_dataset_id
        logger.info("Initialized Dataplex rule generator")

    def generate_rules_from_tagging_plan(
        self,
        tagging_plan: UniversalTaggingPlan
    ) -> List[Dict[str, Any]]:
        """
        Generate Dataplex data quality rules from tagging plan

        Args:
            tagging_plan: Universal tagging plan

        Returns:
            List of rule specifications
        """
        rules = []

        for event in tagging_plan.events:
            for param in event.parameters:
                # Generate rules based on parameter configuration
                param_rules = self._generate_parameter_rules(event, param)
                rules.extend(param_rules)

        logger.info(f"Generated {len(rules)} data quality rules")
        return rules

    def _generate_parameter_rules(
        self,
        event: EventSchema,
        param: ParameterSchema
    ) -> List[Dict[str, Any]]:
        """
        Generate rules for a specific parameter

        Args:
            event: Event schema
            param: Parameter schema

        Returns:
            List of rule dicts
        """
        rules = []
        column_name = f"event_params.{param.parameter_name}"

        # 1. COMPLETENESS: Check for required parameters
        if param.is_required:
            rules.append({
                "dimension": "COMPLETENESS",
                "rule_type": "NOT_NULL",
                "column": column_name,
                "threshold": 1.0,
                "description": f"Required parameter '{param.parameter_name}' must not be null in event '{event.event_name}'",
                "event_name": event.event_name,
                "parameter_name": param.parameter_name
            })

        # 2. VALIDITY: Check data type
        type_rule = self._create_type_validation_rule(event, param, column_name)
        if type_rule:
            rules.append(type_rule)

        # 3. VALIDITY: Check validation rules (regex, range, enum)
        if param.validation_rule:
            validation_rule = self._create_custom_validation_rule(
                event, param, column_name
            )
            if validation_rule:
                rules.append(validation_rule)

        return rules

    def _create_type_validation_rule(
        self,
        event: EventSchema,
        param: ParameterSchema,
        column_name: str
    ) -> Dict[str, Any]:
        """Create type validation rule"""
        type_mapping = {
            "string": "STRING",
            "number": "NUMERIC",
            "boolean": "BOOL",
            "array": "ARRAY",
            "object": "STRUCT"
        }

        expected_type = type_mapping.get(param.parameter_type)
        if not expected_type:
            return None

        return {
            "dimension": "VALIDITY",
            "rule_type": "TYPE_MATCH",
            "column": column_name,
            "expected_type": expected_type,
            "threshold": 0.95,  # Allow 5% invalid
            "description": f"Parameter '{param.parameter_name}' must be of type {param.parameter_type}",
            "event_name": event.event_name,
            "parameter_name": param.parameter_name
        }

    def _create_custom_validation_rule(
        self,
        event: EventSchema,
        param: ParameterSchema,
        column_name: str
    ) -> Dict[str, Any]:
        """Create custom validation rule from validation_rule string"""
        validation_rule = param.validation_rule.strip()

        # Regex validation
        if validation_rule.startswith("regex:"):
            regex_pattern = validation_rule.replace("regex:", "").strip()
            return {
                "dimension": "VALIDITY",
                "rule_type": "REGEX",
                "column": column_name,
                "regex_pattern": regex_pattern,
                "threshold": 0.95,
                "description": f"Parameter '{param.parameter_name}' must match pattern: {regex_pattern}",
                "event_name": event.event_name,
                "parameter_name": param.parameter_name
            }

        # Range validation
        elif validation_rule.startswith("range:"):
            range_str = validation_rule.replace("range:", "").strip()
            try:
                min_val, max_val = range_str.split("-")
                return {
                    "dimension": "VALIDITY",
                    "rule_type": "RANGE",
                    "column": column_name,
                    "min_value": float(min_val),
                    "max_value": float(max_val),
                    "threshold": 0.95,
                    "description": f"Parameter '{param.parameter_name}' must be between {min_val} and {max_val}",
                    "event_name": event.event_name,
                    "parameter_name": param.parameter_name
                }
            except:
                logger.warning(f"Invalid range format: {range_str}")
                return None

        # Enum validation
        elif validation_rule.startswith("enum:"):
            enum_values = validation_rule.replace("enum:", "").strip()
            values = [v.strip() for v in enum_values.split(",")]
            return {
                "dimension": "VALIDITY",
                "rule_type": "SET_MEMBERSHIP",
                "column": column_name,
                "allowed_values": values,
                "threshold": 0.95,
                "description": f"Parameter '{param.parameter_name}' must be one of: {', '.join(values)}",
                "event_name": event.event_name,
                "parameter_name": param.parameter_name
            }

        # Not null validation
        elif validation_rule == "not_null":
            return {
                "dimension": "COMPLETENESS",
                "rule_type": "NOT_NULL",
                "column": column_name,
                "threshold": 1.0,
                "description": f"Parameter '{param.parameter_name}' must not be null",
                "event_name": event.event_name,
                "parameter_name": param.parameter_name
            }

        # Unique validation
        elif validation_rule == "unique":
            return {
                "dimension": "UNIQUENESS",
                "rule_type": "UNIQUE",
                "column": column_name,
                "threshold": 1.0,
                "description": f"Parameter '{param.parameter_name}' must be unique",
                "event_name": event.event_name,
                "parameter_name": param.parameter_name
            }

        return None

    def create_dataplex_scan(
        self,
        scan_name: str,
        rules: List[Dict[str, Any]],
        table_pattern: str = None
    ) -> str:
        """
        Create Dataplex data quality scan

        Args:
            scan_name: Name for the scan
            rules: List of rule specifications
            table_pattern: BigQuery table pattern (default from settings)

        Returns:
            Scan resource name
        """
        try:
            if not table_pattern:
                table_pattern = f"{self.project_id}.{self.dataset_id}.events_*"

            # Convert rules to Dataplex format
            dataplex_rules = self._convert_to_dataplex_rules(rules)

            # Create scan configuration
            parent = f"projects/{self.project_id}/locations/{self.region}"
            scan_id = f"{scan_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

            data_scan = dataplex_v1.DataScan(
                data=dataplex_v1.DataSource(
                    resource=f"//bigquery.googleapis.com/projects/{table_pattern}"
                ),
                data_quality_spec=dataplex_v1.DataQualitySpec(
                    rules=dataplex_rules
                ),
                execution_spec=dataplex_v1.DataScan.ExecutionSpec(
                    trigger=dataplex_v1.Trigger(
                        on_demand=dataplex_v1.Trigger.OnDemand()
                    )
                ),
                description=f"GA4 tracking governance scan - {scan_name}"
            )

            request = dataplex_v1.CreateDataScanRequest(
                parent=parent,
                data_scan=data_scan,
                data_scan_id=scan_id
            )

            operation = self.client.create_data_scan(request=request)
            response = operation.result()

            logger.info(f"Created Dataplex scan: {response.name}")
            return response.name

        except GoogleAPIError as e:
            logger.error(f"Failed to create Dataplex scan: {e}")
            raise

    def _convert_to_dataplex_rules(
        self,
        rules: List[Dict[str, Any]]
    ) -> List[dataplex_v1.DataQualityRule]:
        """Convert rule dicts to Dataplex rule objects"""
        dataplex_rules = []

        for rule in rules:
            rule_type = rule["rule_type"]

            # Build rule based on type
            if rule_type == "NOT_NULL":
                dataplex_rule = dataplex_v1.DataQualityRule(
                    column=rule["column"],
                    dimension=rule["dimension"],
                    threshold=rule.get("threshold", 1.0),
                    non_null_expectation=dataplex_v1.DataQualityRule.NonNullExpectation()
                )

            elif rule_type == "REGEX":
                dataplex_rule = dataplex_v1.DataQualityRule(
                    column=rule["column"],
                    dimension=rule["dimension"],
                    threshold=rule.get("threshold", 0.95),
                    regex_expectation=dataplex_v1.DataQualityRule.RegexExpectation(
                        regex=rule["regex_pattern"]
                    )
                )

            elif rule_type == "RANGE":
                dataplex_rule = dataplex_v1.DataQualityRule(
                    column=rule["column"],
                    dimension=rule["dimension"],
                    threshold=rule.get("threshold", 0.95),
                    range_expectation=dataplex_v1.DataQualityRule.RangeExpectation(
                        min_value=str(rule["min_value"]),
                        max_value=str(rule["max_value"])
                    )
                )

            elif rule_type == "SET_MEMBERSHIP":
                dataplex_rule = dataplex_v1.DataQualityRule(
                    column=rule["column"],
                    dimension=rule["dimension"],
                    threshold=rule.get("threshold", 0.95),
                    set_expectation=dataplex_v1.DataQualityRule.SetExpectation(
                        values=rule["allowed_values"]
                    )
                )

            elif rule_type == "UNIQUE":
                dataplex_rule = dataplex_v1.DataQualityRule(
                    column=rule["column"],
                    dimension=rule["dimension"],
                    threshold=rule.get("threshold", 1.0),
                    uniqueness_expectation=dataplex_v1.DataQualityRule.UniquenessExpectation()
                )

            else:
                logger.warning(f"Unsupported rule type: {rule_type}")
                continue

            dataplex_rules.append(dataplex_rule)

        return dataplex_rules

    def run_scan(self, scan_name: str) -> Dict[str, Any]:
        """
        Run a Dataplex data quality scan

        Args:
            scan_name: Full scan resource name

        Returns:
            Scan results
        """
        try:
            request = dataplex_v1.RunDataScanRequest(name=scan_name)
            response = self.client.run_data_scan(request=request)

            logger.info(f"Scan job started: {response.job.name}")

            return {
                "job_name": response.job.name,
                "state": response.job.state.name,
                "start_time": response.job.start_time
            }

        except GoogleAPIError as e:
            logger.error(f"Failed to run scan: {e}")
            raise

    def get_scan_results(self, job_name: str) -> Dict[str, Any]:
        """
        Get results from a completed scan

        Args:
            job_name: Data scan job name

        Returns:
            Scan results summary
        """
        try:
            request = dataplex_v1.GetDataScanJobRequest(name=job_name)
            response = self.client.get_data_scan_job(request=request)

            results = {
                "state": response.state.name,
                "start_time": response.start_time,
                "end_time": response.end_time,
                "data_quality_result": None
            }

            if response.data_quality_result:
                results["data_quality_result"] = {
                    "passed": response.data_quality_result.passed,
                    "score": response.data_quality_result.score,
                    "dimensions": [
                        {
                            "dimension": dim.dimension.name,
                            "passed": dim.passed,
                            "score": dim.score
                        }
                        for dim in response.data_quality_result.dimensions
                    ]
                }

            logger.info(f"Retrieved scan results: {results}")
            return results

        except GoogleAPIError as e:
            logger.error(f"Failed to get scan results: {e}")
            raise

    def generate_rules_summary(self, rules: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate summary of data quality rules

        Args:
            rules: List of rule specifications

        Returns:
            Summary dict
        """
        summary = {
            "total_rules": len(rules),
            "by_dimension": {},
            "by_event": {},
            "by_rule_type": {}
        }

        for rule in rules:
            # Count by dimension
            dimension = rule["dimension"]
            summary["by_dimension"][dimension] = summary["by_dimension"].get(dimension, 0) + 1

            # Count by event
            event_name = rule.get("event_name", "unknown")
            summary["by_event"][event_name] = summary["by_event"].get(event_name, 0) + 1

            # Count by rule type
            rule_type = rule["rule_type"]
            summary["by_rule_type"][rule_type] = summary["by_rule_type"].get(rule_type, 0) + 1

        return summary
