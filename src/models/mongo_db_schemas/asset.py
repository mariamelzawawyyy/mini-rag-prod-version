
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field

from ..Enums import AssetStatusEnums 


class Asset(BaseModel):
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        populate_by_name=True,
    )

    id: Optional[ObjectId] = Field(None, alias="_id")
    asset_project_id: ObjectId

    asset_type: str = Field(..., min_length=1)
    asset_name: str = Field(..., min_length=1)

    asset_size: Optional[int] = Field(default=None, ge=0)
    asset_config: Optional[dict] = Field(default=None)

    asset_status: AssetStatusEnums = Field(
    default=AssetStatusEnums.UPLOADED) 
 

    asset_pushed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


    # Indexing run management
    active_run_id: Optional[str] = Field(default=None)
    pending_run_id: Optional[str] = Field(default=None)
    processing_run_id: Optional[str] = Field(default=None) 

    @classmethod
    def get_indexes(cls):
        return [
            {
                "key": [("asset_project_id", 1), ("asset_name", 1)],
                "unique": True,
                "name": "asset_project_id_asset_name_uidx",
            }
        ]
 

