
import logging
import re
from typing import List, Optional

import cohere

from ..LLMinterface import LLMInterface
from ..LLMEnums import CohereEnums, DocumentTypeEnum
from ..LLMSchemas import LLMRequest, LLMResponse, LLMUsage


class CohereProvider(LLMInterface):

    def __init__(
        self,
        api_key: str,
        api_url: Optional[str] = None,
        default_generation_max_output_tokens: int = 1000,
        default_generation_temperature: float = 0.1
    ):
        self.api_key = api_key
        self.api_url = api_url

        self.default_generation_max_output_tokens = default_generation_max_output_tokens
        self.default_generation_temperature = default_generation_temperature

        self.logger = logging.getLogger(__name__)

        # Client for Chat and Embeddings
        self.client = cohere.ClientV2(
            api_key=self.api_key,
            **({"base_url": self.api_url} if self.api_url else {})
        )

        # Client for Tokenization
        self.tokenizer_client = cohere.Client(
            api_key=self.api_key
        )

        self.generation_model_id: Optional[str] = None
        self.embedding_model_id: Optional[str] = None
        self.embedding_size: Optional[int] = None

    # ----------------------------------
    # Model Configuration
    # ----------------------------------

    def set_generation_model(self, model_id: str) -> None:
        self.generation_model_id = model_id

    def set_embedding_model(
        self,
        model_id: str,
        embedding_size: int
    ) -> None:

        if embedding_size <= 0:
            raise ValueError("Embedding size must be greater than zero")

        self.embedding_model_id = model_id
        self.embedding_size = embedding_size

    # ----------------------------------
    # Helper Methods
    # ----------------------------------

    # this is for cleaning the input from unecessary  white spaces and tabs
    def process_text(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    # ----------------------------------
    # Text Generation
    # ----------------------------------

    
    def generate_text(self, request: LLMRequest) -> Optional[LLMResponse]:

     if not self.generation_model_id:
        self.logger.error("Generation model for Cohere was not set")
        return None

     max_output_tokens = (
        request.max_output_tokens
        if request.max_output_tokens is not None
        else self.default_generation_max_output_tokens)
     

     temperature = (
        request.temperature
        if request.temperature is not None
        else self.default_generation_temperature)
     

     try:
        sdk_messages = []

        # Add system prompt
        if request.system_prompt:
            sdk_messages.append({
                "role": CohereEnums.SYSTEM.value,
                "content": request.system_prompt
            })

        # Convert chat history into Cohere SDK format
        for message in request.chat_history:
            sdk_messages.append({
                "role": (
                    CohereEnums.ASSISTANT.value
                    if message.role == "assistant"
                    else CohereEnums.USER.value
                ),
                "content": message.content
            })

        # Add current user prompt
        sdk_messages.append({
            "role": CohereEnums.USER.value,
            "content": request.user_prompt
        })

        # Convert retrieved documents to Cohere format
        sdk_documents = []

        for document in request.documents:
            sdk_documents.append({
                "id": document.chunk_id,
                "data": {
                    "text": document.text
                }
            })

        # Send request to Cohere
        response = self.client.chat(
            model=self.generation_model_id,
            messages=sdk_messages,
            documents=sdk_documents,
            max_tokens=max_output_tokens,
            temperature=temperature
        )

        # Validate response
        if (
            not response
            or not response.message
            or not response.message.content
        ):
            self.logger.error("Error while generating text with Cohere")
            return None

        # Extract generated text
        generated_text = "".join(
            part.text
            for part in response.message.content
            if getattr(part, "text", None)
        )

        if not generated_text:
            self.logger.error("Cohere returned an empty response")
            return None

        # Extract token usage
        if response.usage and response.usage.tokens:
            input_tokens = response.usage.tokens.input_tokens
            output_tokens = response.usage.tokens.output_tokens

            if input_tokens is not None and output_tokens is not None:
                total_tokens = input_tokens + output_tokens
            else:
                total_tokens = None

            usage = LLMUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens
            )
        else:
            usage = None

        # Extract finish reason
        finish_reason = (
            str(response.finish_reason)
            if response.finish_reason
            else None
        )

        # Return standardized response
        return LLMResponse(
            text=generated_text,
            usage=usage,
            finish_reason=finish_reason
        )

     except Exception:
        self.logger.exception(
            "Exception during Cohere text generation"
        )
        return None

    # ----------------------------------
    # Text Embeddings
    # ----------------------------------

    def embed_text(
        self,
        text: str,
        document_type: DocumentTypeEnum
    ) -> Optional[List[float]]:

        if not self.embedding_model_id:
            self.logger.error("Embedding model for Cohere was not set")
            return None

        if not self.embedding_size:
            self.logger.error("Embedding size for Cohere was not set")
            return None

        if document_type == DocumentTypeEnum.DOCUMENT:
            input_type = CohereEnums.DOCUMENT.value

        elif document_type == DocumentTypeEnum.QUERY:
            input_type = CohereEnums.QUERY.value

        else:
            self.logger.error("Invalid document type requested")
            return None

        try:
            response = self.client.embed(
                model=self.embedding_model_id,
                texts=[self.process_text(text)],
                input_type=input_type,
                output_dimension=self.embedding_size,
                embedding_types=["float"]
            )

            if (
                not response
                or not response.embeddings
                or not response.embeddings.float
            ):
                self.logger.error("Error while embedding text with Cohere")
                return None

            vector = list(response.embeddings.float[0])

            if len(vector) != self.embedding_size:
                self.logger.error(
                    "Cohere returned an unexpected embedding dimension"
                )
                return None

            return vector

        except Exception:
            self.logger.exception(
                "Exception during Cohere embedding"
            )
            return None

    # ----------------------------------
    # Token Counting
    # ----------------------------------

    def count_tokens(self, request: LLMRequest) -> Optional[int]:

     if not self.generation_model_id:
        self.logger.error("Generation model for Cohere was not set")
        return None

    # The whole prompt sent to the LLM consists of:
    # system_prompt + chat_history + user_prompt + documents
    # These are all the parts we need to count tokens for.

     try:

        prompt_parts = []

        # Add system prompt
        if request.system_prompt:
            prompt_parts.append(
                f"{CohereEnums.SYSTEM.value}\n{request.system_prompt}"
            )

        # Add chat history
        for message in request.chat_history:
            prompt_parts.append(
                f"{message.role}\n{message.content}"
            )

        # Add current user prompt
        prompt_parts.append(
            f"{CohereEnums.USER.value}\n{request.user_prompt}"
        )

        # Add retrieved documents
        for document in request.documents:
            prompt_parts.append(document.text)

        # Combine all prompt parts into one string
        whole_prompt = "\n\n".join(prompt_parts)

        if not whole_prompt.strip():
            self.logger.error("Cannot count tokens for an empty prompt")
            return None

        # Count tokens using Cohere tokenizer
        response = self.tokenizer_client.tokenize(
            text=whole_prompt,
            model=self.generation_model_id
        )

        if not response or response.tokens is None:
            self.logger.error("Failed to count Cohere tokens")
            return None

        return len(response.tokens)

     except Exception:
        self.logger.exception(
            "Exception during Cohere token counting"
        )
        return None
 
 
 
 