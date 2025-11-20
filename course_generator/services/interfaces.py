from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class LLMClient(ABC):
    @abstractmethod
    def generate_text(self, prompt: str) -> str:
        pass

    @abstractmethod
    def generate_json(self, prompt: str) -> Dict[str, Any]:
        pass

class ResearchProvider(ABC):
    @abstractmethod
    def search_papers(self, topic: str, limit: int = 5) -> List[Dict[str, str]]:
        pass

class ContentGenerator(ABC):
    @abstractmethod
    def generate(self, context: Dict[str, Any]) -> Any:
        pass
