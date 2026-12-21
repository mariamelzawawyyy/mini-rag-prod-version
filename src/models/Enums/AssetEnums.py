from enum import Enum

class AssetStatusEnums(Enum): 
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    INDEXING = "indexing"
    INDEXED = "indexed"
    FAILED = "failed" 