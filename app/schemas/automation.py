"""Pydantic schemas for request/response."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field


# --- Test Targets ---

class TestTargetCreate(BaseModel):
    name: str
    base_url: str
    description: Optional[str] = None
    auth_config: Optional[Dict[str, Any]] = None
    headers: Optional[Dict[str, str]] = None

class TestTargetUpdate(BaseModel):
    name: Optional[str] = None
    base_url: Optional[str] = None
    description: Optional[str] = None
    auth_config: Optional[Dict[str, Any]] = None
    headers: Optional[Dict[str, str]] = None
    is_active: Optional[bool] = None

class TestTargetResponse(BaseModel):
    id: UUID
    name: str
    base_url: str
    description: Optional[str]
    auth_config: Optional[Dict[str, Any]]
    headers: Optional[Dict[str, str]]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Test Cases ---

class TestCaseCreate(BaseModel):
    target_id: UUID
    title: str
    description: str  # NLP test description
    preconditions: Optional[str] = None
    expected_results: Optional[str] = None
    test_steps: Optional[List[Dict[str, Any]]] = None
    tags: Optional[List[str]] = None
    priority: str = "medium"

class TestCaseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    preconditions: Optional[str] = None
    expected_results: Optional[str] = None
    test_steps: Optional[List[Dict[str, Any]]] = None
    tags: Optional[List[str]] = None
    priority: Optional[str] = None
    target_id: Optional[UUID] = None

class TestCaseResponse(BaseModel):
    id: UUID
    target_id: UUID
    siq_test_case_id: Optional[int]
    title: str
    description: str
    preconditions: Optional[str]
    expected_results: Optional[str]
    test_steps: Optional[List[Dict[str, Any]]]
    tags: Optional[List[str]]
    priority: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    has_cached_script: Optional[bool] = False
    last_run_status: Optional[str] = None

    class Config:
        from_attributes = True


# --- Scripts ---

class ScriptResponse(BaseModel):
    id: UUID
    test_case_id: UUID
    script_content: str
    generation_method: str
    version: int
    is_active: bool
    success_count: int
    failure_count: int
    consecutive_failures: int
    llm_model: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# --- Runs ---

class RunTrigger(BaseModel):
    test_case_id: UUID
    force_regenerate: bool = False

class BatchRunTrigger(BaseModel):
    test_case_ids: List[UUID]
    force_regenerate: bool = False

class RunResponse(BaseModel):
    id: UUID
    test_case_id: UUID
    script_id: Optional[UUID]
    status: str
    execution_method: Optional[str]
    browser_session_id: Optional[str]
    browser_id: Optional[str]
    live_view_url: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_ms: Optional[float]
    triggered_by: str
    created_at: datetime

    class Config:
        from_attributes = True


# --- Results ---

class ResultResponse(BaseModel):
    id: UUID
    run_id: UUID
    passed: bool
    error_message: Optional[str]
    execution_log: Optional[str]
    agent_actions: Optional[List[Dict[str, Any]]]
    generated_script: Optional[str]
    screenshot_paths: Optional[List[str]]
    metadata: Optional[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


# --- Live View ---

class LiveViewResponse(BaseModel):
    run_id: UUID
    session_id: str
    presigned_url: Optional[str]
    auth_token: Optional[str]
    expires: int = 300
    mode: str = "dcv"  # dcv or screenshot
    screenshot_url: Optional[str] = None


# --- WebSocket Messages ---

class WSMessage(BaseModel):
    type: str  # status_change, log_line, completed, error
    run_id: UUID
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
