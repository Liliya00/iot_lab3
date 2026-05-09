import logging
from typing import List

import requests

from app.entities.processed_agent_data import ProcessedAgentData
from app.interfaces.store_gateway import StoreGateway


class StoreApiAdapter(StoreGateway):
    def __init__(self, api_base_url: str):
        self.api_base_url = api_base_url

    def save_data(self, processed_agent_data_batch: List[ProcessedAgentData]) -> bool:
        try:
            url = f"{self.api_base_url}/processed_agent_data/"
            payload = [item.model_dump(mode="json") for item in processed_agent_data_batch]

            response = requests.post(url, json=payload)

            if response.status_code in (200, 201):
                logging.info(f"Batch saved to Store API: {len(payload)} records")
                return True

            logging.error(f"Store API error: {response.status_code} {response.text}")
            return False

        except Exception as e:
            logging.error(f"Error while sending data to Store API: {e}")
            return False
