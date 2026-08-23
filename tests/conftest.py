import os

os.environ["BREACHKIT_LLM_PROVIDER"] = "stub"
os.environ.pop("BREACHKIT_DEFENSES_ENABLED", None)

from target.config import get_settings

get_settings.cache_clear()
