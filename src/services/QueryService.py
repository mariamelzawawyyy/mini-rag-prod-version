
from bson import ObjectId
from typing import Optional, List
import logging

from .BaseService import BaseService
from routers.schemas.nlp import SearchRequest, LLMResponse


logger = logging.getLogger(__name__)


class QueryService(BaseService):

    def __init__(
        self,
        project_model,
        asset_model,
        data_chunk_model,
        nlp_service
    ):
        super().__init__()

        self.project_model = project_model
        self.asset_model = asset_model
        self.data_chunk_model = data_chunk_model
        self.nlp_service = nlp_service

    # 1. Determine Search Scope
    def determine_search_scope(
        self,
        search_request: SearchRequest
    ):

        if (
            search_request.project_ids is None
            and search_request.asset_ids is None
        ):
            return "all_projects"

        elif (
            search_request.project_ids is not None
            and search_request.asset_ids is None
        ):
            return "selected_projects"

        elif (
            search_request.project_ids is not None
            and search_request.asset_ids is not None
        ):
            return "selected_assets"

        else:
            raise ValueError(
                "project_ids are required when asset_ids are provided."
            )

    async def answer_query(
        self,
        owner_id: ObjectId,
        search_request: SearchRequest
    ) -> LLMResponse:

        # 1. Determine Search Scope
        scope = self.determine_search_scope(
            search_request=search_request
        )

        # 2. Get Projects Based on Scope
        if scope == "all_projects":

            projects = await self.project_model.get_all_projects(
                owner_id=owner_id
            )

        elif scope in ["selected_projects", "selected_assets"]:

            project_ids = [
                ObjectId(project_id)
                for project_id in search_request.project_ids
            ]

            projects = await self.project_model.get_projects_by_ids(
                project_ids=project_ids,
                owner_id=owner_id
            )

            # Validate Project Existence
            if len(projects) != len(project_ids):
                raise ValueError(
                    "One or more projects were not found."
                )

        # Get IDs of validated projects
        project_ids = [
            project.id for project in projects
        ]

        # 3. Get and Validate Selected Assets
        if scope == "selected_assets":

            asset_ids = [
                ObjectId(asset_id)
                for asset_id in search_request.asset_ids
            ]

            assets = await self.asset_model.get_assets_by_ids(
                project_ids=project_ids,
                asset_ids=asset_ids
            )

            # Validate Asset Existence and Project Membership
            if len(assets) != len(asset_ids):
                raise ValueError(
                    "One or more assets were not found "
                    "or do not belong to the selected projects."
                )

        # 4. Get Active Assets
        if scope == "selected_assets":

            active_assets = self.asset_model.get_active_assets(
                project_ids=project_ids,
                asset_ids=asset_ids
            )

        else:

            active_assets = self.asset_model.get_active_assets(
                project_ids=project_ids
            )

        # 5. Build Asset Versions
        asset_versions = {}

        async for asset in active_assets:

            asset_versions[str(asset.id)] = str(
                asset.active_version_id
            )

        # 6. Search in Qdrant
        retrieved_points = self.nlp_service.search_vector_db_chunks(
            text=search_request.text,
            project_ids=project_ids,
            active_assets=active_assets,
            limit=search_request.limit)
         

        # 7. Retrieve Chunks from MongoDB
        retrieved_documents = []
        for point in retrieved_points:
            chunk = chunks_by_id.get(str(point.chunk_id))
        
        if chunk is None:
            continue
        
        retrieved_documents.append(
                RetrievedDocument(
                    chunk_id=str(chunk.id),
                    asset_id=str(chunk.chunk_asset_id),
                    text=chunk.chunk_text,
                    score=point.score
                )
            )

        # 8. Generate Answer
        response = await self.nlp_service.generate_answer(
        query=search_request.text,
        retrieved_documents=retrieved_documents,
        max_output_tokens=1000)
 

        # 9. Return Response
        return response  
     
     
         
      
      
