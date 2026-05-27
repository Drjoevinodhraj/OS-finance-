from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import os
from pydantic import BaseModel, Field

class AgentState(BaseModel):
    agent_id: str
    agent_type: str
    last_run: Optional[datetime] = None
    status: str = "idle"
    messages: List[Dict[str, Any]] = Field(default_factory=list)
    memory: Dict[str, Any] = Field(default_factory=dict)

    def add_message(self, role: str, content: Any):
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })

    def get_messages(self, limit: int = None) -> List[Dict[str, Any]]:
        if limit:
            return self.messages[-limit:]
        return self.messages

    def clear_messages(self):
        self.messages = []

class BaseAgent(ABC):
    def __init__(self, agent_id: str, agent_type: str):
        self.state = AgentState(agent_id=agent_id, agent_type=agent_type)

    @abstractmethod
    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def process(self, query: str) -> Dict[str, Any]:
        pass

    def update_status(self, status: str):
        self.state.status = status
        self.state.last_run = datetime.now()

    def get_status(self) -> Dict[str, Any]:
        return {
            "agent_id": self.state.agent_id,
            "agent_type": self.state.agent_type,
            "status": self.state.status,
            "last_run": self.state.last_run.isoformat() if self.state.last_run else None
        }
