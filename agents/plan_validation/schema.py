from typing import List
from pydantic import BaseModel


class ValidationCheck(BaseModel):
    check_name: str
    status: str
    message: str


class PlanValidationResult(BaseModel):
    plan_name: str
    valid: bool
    checks: List[ValidationCheck]
    errors: List[str]
    warnings: List[str]


class AllPlansValidationResult(BaseModel):
    validation_results: List[PlanValidationResult]