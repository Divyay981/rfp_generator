from openai import AzureOpenAI
import json

with open("config/azure_config.json") as f:
    config = json.load(f)

client = AzureOpenAI(
    api_key=config["api_key"],
    azure_endpoint=config["endpoint"],
    api_version=config["api_version"]
)

def chat_with_gpt(messages: list):
    if isinstance(messages[0], dict):  # Simple chat
        messages = [{"role": "system", "content": "You are a helpful RFP assistant."}] + messages
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages
    )
    return response.choices[0].message.content
