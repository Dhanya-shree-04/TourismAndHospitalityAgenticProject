from pydantic import BaseModel
from typing import List, Dict, Any


class AgentTask(BaseModel):
    agent: str
    task: str
    details: Dict[str, Any] = {}


class CoordinatorResult(BaseModel):
    tasks: List[AgentTask]
    missing_information: List[str] = []