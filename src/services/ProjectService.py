
from .BaseService import BaseService
from ..stores.storage.StorageInterface import StorageInterface
from ..models.ProjectModel import ProjectModel


# this service will be responsible for the  management between saving a project foder in the storage 
# and  saving project document in mongodb


class ProjectService(BaseService):

    def __init__(
        self,
        project_model: ProjectModel,
        storage: StorageInterface
    ):
        super().__init__()

        self.project_model = project_model
        self.storage = storage

    # might set project name to be optional later  
    async def create_project(self,owner_id:str,project_name:str) :
        project = Project(
            project_id=str(uuid4()),
            owner_id=owner_id,
            project_name=project_name,
            project_type="regular"
        )

        # Step 1: Create project storage directory
        await self.storage.create_project_storage(
            owner_id=owner_id,
            project_id=project.project_id
        )
         # Step 2: Save project metadata in MongoDB
        try:
            project = await self.project_model.create_project(project)

        except Exception:
            # Compensate by deleting the created storage directory
            try:
                await self.storage.delete_project_storage(
                    owner_id=owner_id,
                    project_id=project.project_id
                )
            except Exception:
                # Preserve the original MongoDB exception
                pass

            raise

        return project


    # get all projects 
    async def get_all_projects(
    self,
    owner_id: str,
    page: int = 1,
    page_size: int = 10):
                        
        return await self.project_model.get_all_projects(
            owner_id=owner_id,
            page=page,
            page_size=page_size
        ) 


    # get or create the default project for the user if not existed 
    from uuid import uuid4
from pymongo.errors import DuplicateKeyError


async def get_or_create_default_project(
    self,
    owner_id: str
) -> Project:

    # 1. Check if the user already has a default project
    project = await self.project_model.get_default_project(
        owner_id=owner_id
    )

    if project:
        return project

    # 2. Create a new default project
    project = Project(
        project_id=str(uuid4()),
        owner_id=owner_id,
        project_name="Untitled",
        project_type="default"
    )

    # 3. Create storage directory
    await self.storage.create_project_storage(
        owner_id=owner_id,
        project_id=project.project_id
    )

    try:
        # 4. Save project in MongoDB
        project = await self.project_model.create_project(project)

    except DuplicateKeyError:
        # TODO: Handle concurrent creation

        pass

    except Exception:
        # TODO: Cleanup storage and re-raise error

        raise

    return project
    


  
         


