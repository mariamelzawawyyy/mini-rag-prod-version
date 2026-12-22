from enum import Enum

class AssetStatusEnums(Enum): 
    UPLOADED = "uploaded"   # howa bas et3mlo upload lesa mt3mloosh ay no3 mn el processing aw indexing 

    PROCESSING = "processing"  # fy mr7lt el chunking and extraction

    PROCESSED = "processed"  # et3mlo extraction and chunking w etkhzn fy mongodb b naga7

    INDEXING = "indexing"  # byt3ml mno vector embeddings 3shan ytkhzn gowa el vector db

    INDEXED = "indexed" # el vectors et3mlt w etkhznt gowa elvectordb b naga7
                        # el indexing el kamel 7asal 
                        # filesystem -> mongodb -> qdrant
                        # uploading -> extracting -> chunking -> mongodb ->  embedding -> vectordb

    FAILED = "failed"   # yo3br 3n elfail f ay mar7la mn elt7t 
                        # uploading -> extracting -> chunking -> mongodb ->  embedding -> vectordb
                         