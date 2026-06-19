import os
from openai import OpenAI
import dotenv

dotenv.load_dotenv()
api_key = os.environ.get("GEMINI_API_KEY")

client = OpenAI(
    api_key=api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

models = client.models.list()
for model in models.data:
    print(model.id)
