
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

    asset_status: str = Field(default=AssetStatusEnums.UPLOADED.value) 
    # el uploaded hyb2a howa el default l2n talma wslna lmr7lt en b2a fy asset model fy mongodb fa da m3nah eno etfr3 b 
    # naga7 3la el file system wb3eden 3mlnalo document fy mongo 
 

    asset_pushed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


    # Versioned Indexing Management 
    active_version_id : Optional[str] = Field(default=None) 
    # da el version ely el search byshofha delwa2ty (akher version et3mlaha index nage7 w activate) 
    staged_version_id  :  Optional[str] = Field(default=None)
    # dy version gdeda bt7sl y3ny 3mlyt indexing gdeda bas lesa shghala msh hn3tmdha nhay2n ela law ng7t f3ln b3d kol
    # 3mlyat el indexing 
    locked_by :  Optional[str] = Field(default=None) 
    # law hya locked  yb2a  m7dsh y2dr y3ml ay 3mlyt processing 3la elasset dy ela lma el processing ely 3leha ykhls

    @classmethod
    def get_indexes(cls):
        return [
            {
                "key": [("asset_project_id", 1), ("asset_name", 1)],
                "unique": True,
                "name": "asset_project_id_asset_name_uidx",
            }
        ]
 

