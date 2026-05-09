from abc import ABC, abstractmethod
from typing import List

from app.entities.processed_agent_data import ProcessedAgentData


class StoreGateway(ABC):
    """
    Abstract class representing the Store Gateway interface.
    All store gateway adapters must implement this method.
    """

    @abstractmethod
    def save_data(self, processed_agent_data_batch: List[ProcessedAgentData]) -> bool:
        """
        Saves the processed agent data batch in the Store API.
        """
        pass
