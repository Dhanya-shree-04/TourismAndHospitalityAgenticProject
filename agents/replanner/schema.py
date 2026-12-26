from pydantic import BaseModel, Field
from typing import List, Optional


class UserChange(BaseModel):
    category: str
    request: str
    priority: str = "normal"


class ReplanRequest(BaseModel):
    current_plan: dict
    user_changes: List[UserChange]
    trip_details: dict


class ReplanResult(BaseModel):
    status: str
    message: str
    changes_detected: List[UserChange] = Field(
        default_factory=list
    )
    unchanged_items: List[str] = Field(
        default_factory=list
    )
    updated_requirements: dict = Field(
        default_factory=dict
    )
    coordinator_tasks: List[dict] = Field(
        default_factory=list
    )