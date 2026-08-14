"""Wraps the NVIDIA NIM chat endpoint so the rest of the app never touches
the HTTP details. The API key is read at call time rather than at import,
which is what lets the app start and the dashboard work when no key is
configured."""
import os

from openai import OpenAI


class NimClient:
    def __init__(self):
        self.base_url = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
        self.model = os.getenv("NVIDIA_MODEL")

    def is_configured(self):
        return bool(os.getenv("NVIDIA_API_KEY"))

    def chat(self, system, user, timeout=20):
        # A fresh client per call, not cached on self -- the key is read here,
        # live, so rotating .env's key never needs an app restart to take effect.
        client = OpenAI(base_url=self.base_url, api_key=os.getenv("NVIDIA_API_KEY"))
        resp = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
            temperature=0.1,
            response_format={"type": "json_object"},
            timeout=timeout,
        )
        return resp.choices[0].message.content
