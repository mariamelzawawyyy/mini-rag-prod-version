from enum import Enum

class ResponseSignal(Enum):
    FILE_TYPE_NOT_SUPPORTED = "File type not supported"
    FILE_SIZE_EXCEEDED = "File size exceeded"
    FILE_UPLOAD_SUCCESS = "File uploaded successfully" 
    FILE_UPLOAD_FAILED = "File upload failed"
    FILE_VALIDATION_SUCCESS = "File validation successful"
    PROCESSING_SUCCESS = "File processing successful"
    PROCESSING_FAILED = "File processing failed"
    PROJECT_NOT_FOUND = "Project not found"
    NO_ASSETS_FOUND = "No Files Found"  
    INSERT_INTO_VECTORDB_ERROR = "Error While Inserting Into Vector Database"
    INSERT_INTO_VECTORDB_SUCCESS = "Successfully inserted into vector database" 
    VECTORDB_COLLECTION_RETRIEVED = "Vector db collection retrieved"
    VECTOR_DB_SEARCH_ERROR = "vector database search error"
    VECTOR_DB_SEARCH_SUCCESS = "vector database search success"
    