import logging
import uuid
from typing import List, Optional, Any

from bson import ObjectId

from .BaseService import BaseService

from ..models.mongo_db_schemas import Project, DataChunk
from ..models.DataChunkModel import DataChunkModel

from ..stores.llm.LLMEnums import DocumentTypeEnum
from ..stores.vectordb.VectorDBSchemas import RetrievedPoint
from ..routers.schemas.nlp  import RetrievedDocument     
 
class NLPService(BaseService):

    def __init__(
        self,
        vectordb_client,
        generation_client,
        embedding_client,
        template_parser,
        data_chunk_model: DataChunkModel,
        generation_context_window: int,
        default_generation_max_output_tokens: int
    ):
        super().__init__()

        self.logger = logging.getLogger(__name__)

        self.vectordb_client = vectordb_client
        self.generation_client = generation_client
        self.embedding_client = embedding_client
        self.template_parser = template_parser
        

        # MongoDB model responsible for retrieving chunks
        self.data_chunk_model = data_chunk_model

        self.generation_context_window = generation_context_window
        self.default_generation_max_output_tokens = default_generation_max_output_tokens
    
    # =========================================================
    # 1. Collection Management
    # =========================================================

    # get the shared collection name  
    def get_collection_name(self) -> str:
        return "all_projects_chunks" 


    # law el collection mash mawgood ha creato law mawgod return true 
    def ensure_collection_exists(self,embedding_size: int) -> bool:
     collection_name = self.get_collection_name()   
   
     if self.vectordb_client.does_collection_exist(collection_name):
             return True
     
     return self.vectordb_client.create_collection(
             collection_name=collection_name,
             embedding_size=embedding_size)


    def get_shared_collection_info(self) -> Optional[Any]:  

     # Step 1: Get the shared collection name.
     collection_name = self.get_collection_name() 

     # Step 2: Check if the collection exists.
     if not self.vectordb_client.does_collection_exist(collection_name):
        self.logger.warning(
            f"Collection '{collection_name}' does not exist"
        )
        return None

     # Step 3: Retrieve collection information.
     try:
        collection_info = self.vectordb_client.get_collection_info(
            collection_name
        )
        return collection_info

     except Exception as e:
        self.logger.exception(
            f"Failed to retrieve collection info: {e}"
        )
        return None

     
    # =========================================================
    # 2. INDEXING FLOW  
    # =========================================================
    # This function is only responsible for indexing.
    
    
    async def index_into_vector_db(   self,  project: Project,  asset_id: Optional[ObjectId] = None,run_id ) -> int:

    # Step 1: Get the shared collection name.
     collection_name = self.get_collection_name()

    # Step 2: Check if the collection exists.
     if not self.vectordb_client.does_collection_exist(collection_name):
        raise RuntimeError(
            f"Collection '{collection_name}' does not exist."
        )

     indexed_count = 0

    # Step 3: Retrieve project chunks in batches.
     async for chunks in self.data_chunk_model.get_project_chunks(
        project_id=project.id,
        asset_id=asset_id,
        batch_size=50,
    ):

        vectors = []
        metadata = []
        point_ids = []

        # Step 4: Generate embeddings and point IDs.
        for chunk in chunks:

            embedding = self.embedding_client.embed_text(
                text=chunk.chunk_text,
                document_type=DocumentTypeEnum.DOCUMENT,
            )

            if embedding is None:
                raise RuntimeError(
                    f"Failed to generate embedding for chunk {chunk.id}"
                )

            vectors.append(embedding)

            # Generate a deterministic point ID.
            point_id = str(
                uuid.uuid5(
                    uuid.NAMESPACE_DNS,
                    str(chunk.id),
                )
            )

            point_ids.append(point_id)

            # Step 5: Prepare metadata for each vector.
            metadata.append({
                "chunk_id": str(chunk.id),
                "project_id": str(project.id),
                "asset_id": str(chunk.chunk_asset_id),
            })

        # Step 6: Insert the batch into Qdrant.
        success = self.vectordb_client.insert_points(
            collection_name=collection_name,
            vectors=vectors,
            metadata=metadata,
            point_ids=point_ids,
        )

        if not success:
            raise RuntimeError(
                "Failed to insert vectors into Qdrant."
            )

        indexed_count += len(chunks)

    # Step 7: Return the total number of indexed chunks.
     return indexed_count

        
     
     
 
     
  
    
     
 
    # =========================================================
    # 3. Vector DB Search
    # =========================================================
    def search_vector_db_chunks(self, text: str,
                            project_ids: List[ObjectId],
                            limit: int = 10,
                            asset_ids: Optional[List[str]] = None
                            ) -> List[RetrievedDocument]:

    # step 1 : Collection Management
    # Get the shared collection name
     collection_name = self.create_collection_name()

    # Check if collection doest exist
     if not self.vectordb_client.does_collection_exist(collection_name):
        return None

    # Step 2 : Generate the embedding from the users's query
     query_vector = self.embedding_client.embed_text(
        text=text,
        document_type=DocumentTypeEnum.QUERY.value)

    # Step 3 : build the filters o filter chunk results from mongodb
    # very important : even if the user didnt send project ids , we will
    # create here a mandatory filter to add project_ids and if its none
    # we will deal with that in the router
     filters = {
        "project_id": [
            str(project_id) for project_id in project_ids
        ]}

    # then here add the optional asset filter
     if asset_ids is not None:
        if not asset_ids:
            return []

        filters["asset_id"] = asset_ids

    # Step 4 : perform semantic search in qdrant
     results = self.vectordb_client.search_by_vector(
        collection_name=collection_name,
        vector=query_vector,
        limit=limit,
        filters=filters)

    # step 5: Return the retrieved documents with their scores
     return results
 


       
 
  """
    # =========================================================
    # 4. RAG Request Building
    # =========================================================
    def build_rag_request(
    self,
    query: str,
    retrieved_documents: List[DataChunk],
    max_output_tokens: int) -> LLMRequest:
 

    # 1. Get system prompt
     system_prompt = self.template_parser.get(
        group="rag",
        key="system_prompt")
  
    # 2. Build documents prompt
     documents_prompt = []

     for index, document in enumerate(retrieved_documents, start=1):
        document_prompt = self.template_parser.get(
            group="rag",
            key="document_prompt",
            vars={
                "doc_num": index,
                "chunk_text": document.chunk_text
            }
        )
        documents_prompt.append(document_prompt)

    # 3. Get footer prompt
     footer_prompt = self.template_parser.get(
        group="rag",
        key="footer_prompt")
     

    # 4. Build user prompt
     user_prompt = "\n\n".join([
        f"## User Query:\n{query}",
        "\n\n".join(documents_prompt),
        footer_prompt])
     

    # 5. Construct LLM request
     return LLMRequest(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        documents=[],
        max_output_tokens=max_output_tokens) 
     
 
     
   

    # =========================================================
    # 5. RAG Answer Generation
    # =========================================================

    async def answer_rag_question(
    self,
    project: Project,
    query: str,
    limit: int = 10,
    max_output_tokens: Optional[int] = None) -> Optional[LLMResponse]:
  
    # 1. Determine maximum output tokens
     output_tokens = (
        max_output_tokens
        if max_output_tokens is not None
        else self.default_generation_max_output_tokens
    )

     if output_tokens <= 0:
        raise ValueError("Max output tokens must be positive")

     if output_tokens > self.generation_context_window:
        raise ValueError(
            "Max output tokens cannot exceed the generation context window"
        )

    # 2. Calculate available input token budget
     input_token_budget = (
        self.generation_context_window - output_tokens )
    

    # 3. Retrieve documents from Qdrant
     retrieved_documents = await self.search_vector_db_collection(
        project=project,
        text=query,
        limit=limit
    )

     if not retrieved_documents:
        self.logger.info("No relevant documents found")
        retrieved_documents = []

    # 4. Retrieve original chunks from MongoDB
     chunk_ids = [
        ObjectId(document.chunk_id)
        for document in retrieved_documents]
     

     chunks = await self.data_chunk_model.get_chunks_by_ids(
        chunk_ids=chunk_ids)
     

    # 5. Map chunks by their MongoDB IDs
     chunks_by_id = {
        str(chunk.id): chunk
        for chunk in chunks}
     

    # Keep only documents whose chunks still exist in MongoDB
     active_documents = [
        document
        for document in retrieved_documents
        if document.chunk_id in chunks_by_id]
     

    # 6. Start token management
     while True:

        # Preserve Qdrant similarity order
        active_chunks = [
            chunks_by_id[document.chunk_id]
            for document in active_documents
        ]

        # Build LLM request
        request = self.build_rag_request(
            query=query,
            retrieved_documents=active_chunks,
            max_output_tokens=output_tokens
        )

        # Keep retrieval metadata in the request
        request.documents = active_documents

        # 7. Count input tokens
        input_tokens = self.generation_client.count_tokens(
            request=request
        )

        # If provider does not support token counting
        if input_tokens is None:
            self.logger.warning(
                "Token counting is not supported by the generation provider"
            )
            break

        # 8. Check input budget
        if input_tokens <= input_token_budget:
            break

        # 9. Remove the least relevant document
        if not active_documents:
            self.logger.error(
                "Request exceeds the available input token budget"
            )
            return None

        lowest_score_document = min(
            active_documents,
            key=lambda document: document.score
        )

        active_documents.remove(lowest_score_document)

        self.logger.info(
            f"Removed document {lowest_score_document.chunk_id} "
            f"because the request exceeded the input token budget"
        )

    # 10. Generate answer
     response = self.generation_client.generate_text(
        request=request)
     

    # 11. Log actual token usage
     if response.usage:
        self.logger.info(
            "Generation usage: "
            f"input={response.usage.input_tokens}, "
            f"output={response.usage.output_tokens}, "
            f"total={response.usage.total_tokens}"
        )

     return response 
"""
  



 

    



