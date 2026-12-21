from enum import Enum
 
class LLMEnums(Enum):
    GEMINI = "GEMINI"
    COHERE = "COHERE"


class GeminiEnums(Enum):
    USER = "user"
    MODEL = "model"

    DOCUMENT = "RETRIEVAL_DOCUMENT"
    QUERY = "RETRIEVAL_QUERY"


class CohereEnums(Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"

    DOCUMENT = "search_document"
    QUERY = "search_query"


class DocumentTypeEnum(Enum):
    DOCUMENT = "document"
    QUERY = "query"    