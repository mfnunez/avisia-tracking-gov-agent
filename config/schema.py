"""Universal GA4 Tagging Plan Schema Definitions"""
from typing import Optional, Literal
from pydantic import BaseModel, Field, validator


class ParameterSchema(BaseModel):
    """Schema for a single event parameter"""

    parameter_name: str = Field(
        description="Name of the parameter (e.g., transaction_id, page_title)"
    )
    parameter_type: Literal["string", "number", "boolean", "array", "object"] = Field(
        description="Data type of the parameter"
    )
    is_required: bool = Field(
        default=False,
        description="Whether this parameter is mandatory"
    )
    validation_rule: Optional[str] = Field(
        default=None,
        description="Validation rule (e.g., 'regex: ^[A-Z0-9]+$', 'range: 0-100')"
    )
    description: Optional[str] = Field(
        default=None,
        description="Human-readable description of the parameter"
    )
    example_value: Optional[str] = Field(
        default=None,
        description="Example value for documentation"
    )

    @validator("validation_rule")
    def validate_rule_format(cls, v):
        """Ensure validation rule follows expected formats"""
        if v is None:
            return v

        valid_prefixes = ["regex:", "range:", "not_null", "unique", "enum:"]
        if not any(v.startswith(prefix) for prefix in valid_prefixes):
            raise ValueError(
                f"Validation rule must start with one of: {', '.join(valid_prefixes)}"
            )
        return v


class EventSchema(BaseModel):
    """Schema for a GA4 event with its parameters"""

    event_name: str = Field(
        description="GA4 event name (e.g., purchase, page_view)"
    )
    event_category: str = Field(
        description="Event category for grouping (e.g., ecommerce, engagement)"
    )
    description: Optional[str] = Field(
        default=None,
        description="Description of what triggers this event"
    )
    parameters: list[ParameterSchema] = Field(
        default_factory=list,
        description="List of parameters for this event"
    )
    trigger_location: Optional[str] = Field(
        default=None,
        description="Where in the app/site this event is triggered"
    )
    frequency: Optional[Literal["once", "multiple", "session"]] = Field(
        default="multiple",
        description="Expected frequency of the event"
    )

    @validator("event_name")
    def validate_event_name(cls, v):
        """Ensure event name follows GA4 conventions"""
        if not v:
            raise ValueError("Event name cannot be empty")
        if len(v) > 40:
            raise ValueError("Event name must be 40 characters or less")
        # GA4 event names should be lowercase with underscores
        if not v.islower() or " " in v:
            raise ValueError(
                "Event name should be lowercase with underscores (e.g., 'page_view')"
            )
        return v


class UniversalTaggingPlan(BaseModel):
    """Complete universal GA4 tagging plan"""

    project_name: str = Field(
        description="Name of the project/property"
    )
    version: str = Field(
        default="1.0",
        description="Version of the tagging plan"
    )
    events: list[EventSchema] = Field(
        description="List of all tracked events"
    )
    metadata: Optional[dict] = Field(
        default_factory=dict,
        description="Additional metadata (e.g., author, date, notes)"
    )

    def to_csv_rows(self) -> list[dict]:
        """Convert to flat CSV format for export"""
        rows = []
        for event in self.events:
            for param in event.parameters:
                rows.append({
                    "event_name": event.event_name,
                    "event_category": event.event_category,
                    "event_description": event.description or "",
                    "parameter_name": param.parameter_name,
                    "parameter_type": param.parameter_type,
                    "is_required": param.is_required,
                    "validation_rule": param.validation_rule or "",
                    "parameter_description": param.description or "",
                    "example_value": param.example_value or "",
                    "trigger_location": event.trigger_location or "",
                    "frequency": event.frequency or "multiple"
                })
        return rows

    @property
    def total_events(self) -> int:
        """Get total number of unique events"""
        return len(self.events)

    @property
    def total_parameters(self) -> int:
        """Get total number of parameters across all events"""
        return sum(len(event.parameters) for event in self.events)

    @property
    def required_parameters_count(self) -> int:
        """Get count of required parameters"""
        return sum(
            sum(1 for param in event.parameters if param.is_required)
            for event in self.events
        )
