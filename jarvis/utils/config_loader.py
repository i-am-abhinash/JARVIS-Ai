import os
import tomllib
from dotenv import load_dotenv

def load_config():
    load_dotenv()
    try:
        with open("config.toml", "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        return {}
