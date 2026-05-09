import logging
from typing import List

import paho.mqtt.client as mqtt
from fastapi import FastAPI
from redis import Redis

from app.adapters.store_api_adapter import StoreApiAdapter
from app.entities.processed_agent_data import ProcessedAgentData
from config import (
    STORE_API_BASE_URL,
    REDIS_HOST,
    REDIS_PORT,
    BATCH_SIZE,
    MQTT_TOPIC,
    MQTT_BROKER_HOST,
    MQTT_BROKER_PORT,
)


logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] [%(module)s] %(message)s",
)


redis_client = Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
store_adapter = StoreApiAdapter(api_base_url=STORE_API_BASE_URL)

app = FastAPI(title="Road Vision Hub")


def process_and_save(processed_agent_data: ProcessedAgentData):
    redis_client.lpush(
        "processed_agent_data",
        processed_agent_data.model_dump_json()
    )

    current_size = redis_client.llen("processed_agent_data")
    logging.info(f"Current batch size in Redis: {current_size}/{BATCH_SIZE}")

    if current_size >= BATCH_SIZE:
        processed_agent_data_batch: List[ProcessedAgentData] = []

        for _ in range(BATCH_SIZE):
            raw_data = redis_client.rpop("processed_agent_data")
            if raw_data:
                item = ProcessedAgentData.model_validate_json(raw_data)
                processed_agent_data_batch.append(item)

        if processed_agent_data_batch:
            store_adapter.save_data(processed_agent_data_batch)


@app.post("/processed_agent_data/")
async def save_processed_agent_data(processed_agent_data: ProcessedAgentData):
    process_and_save(processed_agent_data)
    return {"status": "ok"}


client = mqtt.Client()


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logging.info("Connected to MQTT broker")
        client.subscribe(MQTT_TOPIC)
        logging.info(f"Subscribed to MQTT topic: {MQTT_TOPIC}")
    else:
        logging.error(f"Failed to connect to MQTT broker with code: {rc}")


def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode("utf-8")
        logging.info(f"Received MQTT message: {payload}")

        processed_agent_data = ProcessedAgentData.model_validate_json(payload)
        process_and_save(processed_agent_data)

    except Exception as e:
        logging.error(f"Error processing MQTT message: {e}")


@app.on_event("startup")
def startup_event():
    try:
        client.on_connect = on_connect
        client.on_message = on_message
        client.connect(MQTT_BROKER_HOST, MQTT_BROKER_PORT)
        client.loop_start()
        logging.info("MQTT client started")
    except Exception as e:
        logging.error(f"MQTT startup error: {e}")


@app.get("/")
def root():
    return {"message": "Road Vision Hub is running"}
