import os
from abc import ABC, abstractmethod
import re
from datetime import datetime
from pathlib import Path
from typing import List

from dotenv import load_dotenv

from benchmark.dataclasses.task_run import ModelInput, ModelResponse


class ModelProvider(ABC):
    @classmethod
    def _api_key(cls) -> str:
        if cls.__name__ == "AzureOpenAIModels":
            env_var = "AZURE_OPENAI_API_KEY"
        else:
            env_var = f"{cls.__name__.upper().replace('MODELS', '')}_API_KEY"
        current_dir = Path(__file__).resolve().parent.parent
        root_dir = current_dir.parent
        env_path = root_dir / ".env"
        if env_path.is_file():
            load_dotenv(dotenv_path=env_path)
        key = os.getenv(env_var)
        if not key:
            if env_path.is_file():
                raise ValueError(
                    f"{env_var} is not set in the .env file or environment variables"
                )
            else:
                raise ValueError(
                    f"{env_var} is not set in environment variables and .env file not found at {env_path}"
                )
        return key

    @abstractmethod
    def create_client(self):
        pass

    @abstractmethod
    def query_model_provider(
        self,
        model_name: str,
        input_message: str,
        temperature: float,
        max_tokens: int,
        stop_sequences: List[str],
    ):
        pass

    @abstractmethod
    def parse_model_response(
        self, response, input_message: str, time_taken_in_ms: float
    ) -> tuple[ModelInput, ModelResponse]:
        pass

    def query(
        self,
        model_name: str,
        input_message: str,
        temperature: float,
        max_tokens: int,
        stop_sequences: List[str],
    ) -> tuple[ModelInput, ModelResponse]:
        # Use requested value as-is, but auto-correct if provider returns a
        # context-length error (e.g., "max_tokens is too large").
        if max_tokens is None or max_tokens <= 0:
            max_tokens = 7000  # generous fallback when not provided

        # Optional proactive adjustment if the context limit is known via env
        try:
            ctx_limit_env = os.getenv("MODEL_CONTEXT_LIMIT")
            if ctx_limit_env:
                ctx_limit = int(ctx_limit_env)
                try:
                    prompt_tokens = self.get_num_tokens(model_name, input_message)
                except Exception:
                    prompt_tokens = 0
                allowed = max(1, ctx_limit - prompt_tokens - 1)
                if allowed < max_tokens:
                    max_tokens = allowed
        except Exception:
            pass

        def _attempt(_max_tokens: int):
            request_time_start = datetime.now()
            resp = self.query_model_provider(
                model_name=model_name,
                input_message=input_message,
                temperature=temperature,
                max_tokens=_max_tokens,
                stop_sequences=stop_sequences,
            )
            request_time_end = datetime.now()
            t_ms = (request_time_end - request_time_start).total_seconds() * 1000
            return resp, t_ms

        try:
            response, time_taken_in_ms = _attempt(max_tokens)
        except Exception as e:
            # Try to parse provider error for context cap and input tokens
            msg = str(e)
            # Matches e.g. "maximum context length is 32768 tokens" and
            # "your request has 952 input tokens"
            cap_match = re.search(r"maximum context length is\s+(\d+)\s+tokens", msg)
            in_match = re.search(r"request has\s+(\d+)\s+input tokens", msg)
            if cap_match and in_match:
                try:
                    cap = int(cap_match.group(1))
                    prompt_tokens = int(in_match.group(1))
                    allowed = max(1, cap - prompt_tokens - 1)
                except ValueError:
                    allowed = None
                if allowed and allowed < max_tokens:
                    # Retry once with the allowed completion window
                    response, time_taken_in_ms = _attempt(allowed)
                else:
                    raise
            else:
                # As a fallback, try computing tokens and reduce conservatively
                try:
                    prompt_tokens = self.get_num_tokens(model_name, input_message)
                    # Assume a conservative 8k context if unknown
                    cap = int(os.getenv("MODEL_CONTEXT_LIMIT", "8192"))
                    allowed = max(1, cap - prompt_tokens - 1)
                    if allowed < max_tokens:
                        response, time_taken_in_ms = _attempt(allowed)
                    else:
                        raise
                except Exception:
                    raise

        return self.parse_model_response(
            response=response,
            input_message=input_message,
            time_taken_in_ms=time_taken_in_ms,
        )

    @abstractmethod
    def tokenize(self, model_name: str, input: str):
        pass

    @abstractmethod
    def decode_tokens(self, model_name: str, input_tokens: List[int]) -> str:
        pass

    @abstractmethod
    def get_num_tokens(self, model_name: str, input: str) -> int:
        pass
