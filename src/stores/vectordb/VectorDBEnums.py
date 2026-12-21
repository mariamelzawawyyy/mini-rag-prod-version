from enum import Enum 

# we will follow here the same architecture as in the llm 
# first we will do enums which will have the first enum that is 
# the name of the dbs we want to use 
# just like we did in the llm providers names gemini and cohere

#qdrant is not an engine based db and not based on a service like mysql , postgresql and mongo
# its file or memory based that stores files on our disk   

class VectorDBEnums(Enum):
    QDRANT = "QDRANT"


class DistanceMethodEnums(Enum):
    COSINE = "cosine"
    DOT = "dot"
