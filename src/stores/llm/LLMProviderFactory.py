
from .LLMinterface import LLMInterface
from .LLMEnums import LLMEnums
from .provider import CohereProvider, GeminiProvider


class LLMProviderFactory:

    def __init__(self, config):
        self.config = config

    def create(self, provider: str) -> LLMInterface:

        if provider == LLMEnums.GEMINI.value:
            return GeminiProvider(
                api_key=self.config.gemini_api_key,
                api_url=self.config.gemini_api_url,
                default_generation_max_output_tokens=self.config.generation_default_max_tokens,
                default_generation_temperature=self.config.generation_default_temperature
            )

        elif provider == LLMEnums.COHERE.value:
            return CohereProvider(
                api_key=self.config.cohere_api_key,
                api_url=self.config.cohere_api_url,
                default_generation_max_output_tokens=self.config.generation_default_max_tokens,
                default_generation_temperature=self.config.generation_default_temperature
            )

        raise ValueError(f"Unsupported LLM provider: {provider}")
 
 
  