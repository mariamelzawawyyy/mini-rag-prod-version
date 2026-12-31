from typing import Optional , Literal 

from bson import ObjectId
# its a 12 byte bson data type used as the default unique identifier for 
# documents
from pydantic import BaseModel, ConfigDict, Field


class Project(BaseModel):
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        populate_by_name=True
    )

    id: Optional[ObjectId] = Field(default=None, alias="_id")
    project_id: str = Field(..., min_length=1)
    owner_id: str = Field(..., min_length=1)

    # the user will always have a default project , and any number of regular projects that he must create 
    # 
    project_type: Literal["default", "regular"] = "regular"


    # we will add an option that the user can choose project name if its not the default one
    # if not chosen we can set it to untitled 

    # we cant write _id directly as it is stored in mongodb
    # note => mongo stores with every document it makes with  
    # a unique id by default (_id)
    # this id is different than the one we set by hand

    # so if we write _id , pydantic will see that there is _
    # pydantic considers variables starting with _ as a private property
    # cant be accessed or modified as pydantic ignores them

    # the solution is to give it an alias by its real name _id
    # while naming it a fake name
    
    
    # here we are only initializing the index , creating it will be in 
    # the init function
    @classmethod
    def get_indexes(cls):
        return [
            {
                "key": [
                    ("project_id", 1)
                ],
                "unique": True,
                "name": "project_id_uidx"
            },
            {
                "key": [
                    ("owner_id", 1),
                    ("_id", -1)
                ],
                "unique": False,
                "name": "owner_id_pagination_idx"
            },
            {
                "key": [
                    ("owner_id", 1)
                ],
                "unique": True,
                "name": "one_default_project_per_user",

                # we added partial index here for the project type to ensure that the user will always 
                # have only one default project ( look it up later 3ashan msh fhma)  
                "partialFilterExpression": {
                    "project_type": "default"
                }
            }
        ]
 
 
      