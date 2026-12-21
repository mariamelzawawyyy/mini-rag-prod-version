from fastapi import APIRouter, Depends, HTTPException, status

from ..dependencies import get_current_user
from ..models.mini_rag_postgres.schemas.User import User
from ..models.Enums import ResponseSignal
from ..services.PipelineService import PipelineService
from ..schemas.pipeline import IndexRequest
from ..dependencies import get_pipeline_service


pipeline_router = APIRouter(
    prefix="/api/v1/pipeline",
    tags=["api_v1", "pipeline"]
)


@pipeline_router.post("/index/{project_id}")
async def index_assets(
    project_id: str,
    index_request: IndexRequest,
    pipeline_service: PipelineService = Depends(get_pipeline_service),
    current_user: User = Depends(get_current_user),
):
    owner_id = str(current_user.user_id)

    signal, data = await pipeline_service.index_assets(
        project_id=project_id,
        owner_id=owner_id,
        file_id=index_request.file_id,
        do_reset=index_request.do_reset,
        chunk_size=index_request.chunk_size,
        overlap_size=index_request.overlap_size,
    )

    if signal == ResponseSignal.PROJECT_NOT_FOUND.value:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=signal
        )

    if signal == ResponseSignal.NO_ASSETS_FOUND.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=signal
        )

    if signal == ResponseSignal.PROCESSING_FAILED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=signal
        )

    return {
        "signal": signal,
        **data
    }