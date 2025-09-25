from openai import AzureOpenAI
import json

with open("config/azure_config.json") as f:
    config = json.load(f)

client = AzureOpenAI(
    api_key=config["api_key"],
    azure_endpoint=config["endpoint"],
    api_version=config["api_version"]
)

def chat_with_rfp_assistant(messages):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.5
    )
    return response.choices[0].message.content
