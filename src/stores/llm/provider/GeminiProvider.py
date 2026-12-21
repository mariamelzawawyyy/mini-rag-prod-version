import logging
import re
from typing import List, Optional

from google import genai
from google.genai import types

from ..LLMinterface import LLMInterface
from ..LLMEnums import GeminiEnums, DocumentTypeEnum
from ..LLMSchemas import LLMRequest, LLMResponse, LLMUsage
 


class GeminiProvider(LLMInterface):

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

        # Client for Generation, Embeddings, and Tokenization
        self.client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(
                base_url=self.api_url
            ) if self.api_url else None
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

    def process_text(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    # ----------------------------------
    # Text Generation
    # ----------------------------------

    def generate_text(self, request: LLMRequest) -> Optional[LLMResponse]:

        if not self.generation_model_id:
            self.logger.error("Generation model for Gemini was not set")
            return None

        max_output_tokens = (
            request.max_output_tokens
            if request.max_output_tokens is not None
            else self.default_generation_max_output_tokens
        )

        temperature = (
            request.temperature
            if request.temperature is not None
            else self.default_generation_temperature
        )

        try:
            sdk_contents = []

            # Add chat history
            for message in request.chat_history:

                role = (
                    GeminiEnums.MODEL.value
                    if message.role == "assistant"
                    else GeminiEnums.USER.value
                )

                sdk_contents.append(
                    types.Content(
                        role=role,
                        parts=[
                            types.Part.from_text(text=message.content)
                        ]
                    )
                )

            # Add retrieved documents to the user prompt
            #we did this because gemini doesnt have special documents parameter unlike 
            # cohere so we will combine the documents with the original user prompt 
            if request.documents:
                documents_text = "\n\n".join(
                    document.text for document in request.documents
                )

                final_user_prompt = (
                    f"Retrieved Documents:\n{documents_text}\n\n"
                    f"User Question:\n{request.user_prompt}"
                )
            else:
                final_user_prompt = request.user_prompt

            # Add current user prompt
            sdk_contents.append(
                types.Content(
                    role=GeminiEnums.USER.value,
                    parts=[
                        types.Part.from_text(text=final_user_prompt)
                    ]
                )
            )

            response = self.client.models.generate_content(
                model=self.generation_model_id,
                contents=sdk_contents,
                config=types.GenerateContentConfig(
                    system_instruction=request.system_prompt,
                    max_output_tokens=max_output_tokens,
                    temperature=temperature
                )
            )

            if not response or not response.text:
                self.logger.error("Error while generating text with Gemini")
                return None

            generated_text = response.text

            # Extract token usage
            if response.usage_metadata:
                input_tokens = response.usage_metadata.prompt_token_count
                output_tokens = response.usage_metadata.candidates_token_count
                total_tokens = response.usage_metadata.total_token_count

                usage = LLMUsage(
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    total_tokens=total_tokens
                )
            else:
                usage = None

            # Extract finish reason
            finish_reason = None

            if response.candidates and response.candidates[0].finish_reason:
                finish_reason = str(response.candidates[0].finish_reason)

            # Return standardized response
            return LLMResponse(
                text=generated_text,
                usage=usage,
                finish_reason=finish_reason
            )

        except Exception:
            self.logger.exception(
                "Exception during Gemini text generation"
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
            self.logger.error("Embedding model for Gemini was not set")
            return None

        if not self.embedding_size:
            self.logger.error("Embedding size for Gemini was not set")
            return None

        if document_type == DocumentTypeEnum.DOCUMENT:
            task_type = GeminiEnums.DOCUMENT.value

        elif document_type == DocumentTypeEnum.QUERY:
            task_type = GeminiEnums.QUERY.value

        else:
            self.logger.error("Invalid document type requested")
            return None

        try:
            config = types.EmbedContentConfig(
                task_type=task_type,
                output_dimensionality=self.embedding_size
            )

            response = self.client.models.embed_content(
                model=self.embedding_model_id,
                contents=[self.process_text(text)],
                config=config
            )

            if (
                not response
                or not response.embeddings
                or not response.embeddings[0].values
            ):
                self.logger.error("Error while embedding text with Gemini")
                return None

            vector = list(response.embeddings[0].values)

            if len(vector) != self.embedding_size:
                self.logger.error(
                    "Gemini returned an unexpected embedding dimension"
                )
                return None

            return vector

        except Exception:
            self.logger.exception(
                "Exception during Gemini embedding"
            )
            return None

    # ----------------------------------
    # Token Counting
    # ----------------------------------

    def count_tokens(self, request: LLMRequest) -> Optional[int]:

        if not self.generation_model_id:
            self.logger.error("Generation model for Gemini was not set")
            return None

        try:
            sdk_contents = []

            # Add chat history
            for message in request.chat_history:

                role = (
                    GeminiEnums.MODEL.value
                    if message.role == "assistant"
                    else GeminiEnums.USER.value
                )

                sdk_contents.append(
                    types.Content(
                        role=role,
                        parts=[
                            types.Part.from_text(text=message.content)
                        ]
                    )
                )

            # Add retrieved documents to the user prompt
            if request.documents:
                documents_text = "\n\n".join(
                    document.text for document in request.documents
                )

                final_user_prompt = (
                    f"Retrieved Documents:\n{documents_text}\n\n"
                    f"User Question:\n{request.user_prompt}"
                )
            else:
                final_user_prompt = request.user_prompt

            # Add current user prompt
            sdk_contents.append(
                types.Content(
                    role=GeminiEnums.USER.value,
                    parts=[
                        types.Part.from_text(text=final_user_prompt)
                    ]
                )
            )

            # Count tokens using Gemini Tokenizer
            response = self.client.models.count_tokens(
                model=self.generation_model_id,
                contents=sdk_contents,
                config=types.CountTokensConfig(
                    system_instruction=request.system_prompt
                )
            )

            if not response or response.total_tokens is None:
                self.logger.error("Failed to count Gemini tokens")
                return None

            return response.total_tokens

        except Exception:
            self.logger.exception(
                "Exception during Gemini token counting"
            )
            return None
 
 
 
 

     
 

 
         
  
       


