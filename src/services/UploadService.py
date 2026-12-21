from .BaseService import BaseService
from .ProjectService import ProjectService
from fastapi import UploadFile
from ..models.Enums import ResponseSignal, AssetTypeEnums   # عدّلي المسار حسب مشروعك
from ..models.mongo_db_schemes import Asset                       # عدّلي المسار حسب مشروعك
from ..models.ProjectModel import ProjectModel
from ..models.AssetModel import AssetModel
import aiofiles
import logging
import os
import re

logger = logging.getLogger(__name__)


# This service is responsible for the complete upload workflow:
# saving the file in the file system and registering the asset in MongoDB.
# It needs ProjectModel and AssetModel, injected through the async factory.


class UploadService(BaseService):

    def __init__(self, project_model: ProjectModel, asset_model: AssetModel):
        super().__init__()
        self.size_scale = 1024 * 1024  # 1 MB in bytes

        self.project_model = project_model
        self.asset_model = asset_model

    @classmethod
    async def create_instance(cls, db_client: object):
        project_model = await ProjectModel.create_instance(db_client=db_client)
        asset_model = await AssetModel.create_instance(db_client=db_client)
        return cls(project_model=project_model, asset_model=asset_model)

    def validate_uploaded_file(self, file: UploadFile):
        """Validate the uploaded file type and size."""

        if file.content_type not in self.app_settings.file_allowed_types:
            return False, ResponseSignal.FILE_TYPE_NOT_SUPPORTED.value

        # file.size can be None if the size is unknown
        if (
            file.size is not None
            and file.size > self.app_settings.file_max_size * self.size_scale
        ):
            return False, ResponseSignal.FILE_SIZE_EXCEEDED.value

        return True, ResponseSignal.FILE_VALIDATION_SUCCESS.value

    def generate_unique_filepath(
        self,
        original_filename: str,
        project_id: str,
        owner_id: str
    ):
        """
        Generate a unique filename and its full path.

        The generated filename includes the original file extension.
        This filename will be used as the file_id throughout the application.
        """

        project_path = ProjectService().get_project_path(
            project_id=project_id,
            owner_id=owner_id
        )

        cleaned_filename = self.get_clean_filename(
            original_filename=original_filename
        )

        # Extract the original file extension
        file_extension = os.path.splitext(cleaned_filename)[1].lower()

        # Generate a unique filename
        random_key = self.generate_random_string()
        file_id = random_key + file_extension
        new_file_path = os.path.join(project_path, file_id)

        # Make sure the generated filename does not already exist
        while os.path.exists(new_file_path):
            random_key = self.generate_random_string()
            file_id = random_key + file_extension
            new_file_path = os.path.join(project_path, file_id)

        return new_file_path, file_id

    def get_clean_filename(self, original_filename: str):
        """Remove unsafe characters from the original filename."""

        # Normalize Windows path separators before extracting the filename
        original_filename = original_filename.replace("\\", "/")

        # Keep only the filename, not any directory path
        original_filename = os.path.basename(original_filename.strip())

        cleaned_filename = re.sub(r"[^\w.-]", "_", original_filename)

        return cleaned_filename

    async def _save_file_to_filesystem(self, file: UploadFile, file_path: str) -> bool:
        """
        Write the uploaded file to disk in chunks.

        Returns:
            True  -> file written successfully
            False -> writing failed (a partial file may remain on disk,
                     the caller is responsible for cleanup)
        """
        try:
            async with aiofiles.open(file_path, "wb") as f:
                while chunk := await file.read(self.app_settings.file_default_chunk_size):
                    await f.write(chunk)
        except Exception as e:
            logger.error(f"Error while saving file to filesystem: {e}")
            return False

        return True

    async def _create_asset_record(self, project, file_id: str, file_path: str):
        """
        Build the Asset object and store it in MongoDB.

        Returns:
            the created asset record -> on success
            None                     -> on failure
            (does NOT delete the file, cleanup is upload_file's job)
        """
        try:
            asset_resource = Asset(
                asset_project_id=project.id,
                asset_type=AssetTypeEnums.FILE.value,
                asset_name=file_id,
                asset_size=os.path.getsize(file_path),
            )
            return await self.asset_model.create_asset(asset=asset_resource)
        except Exception as e:
            logger.error(f"Error while saving asset record: {e}")
            return None

    def _remove_file_quietly(self, file_path: str):
        """Delete a file if it exists. Never raises: cleanup must not hide the real error."""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError as e:
            logger.error(f"Failed to clean up file {file_path}: {e}")

    # the orchestrator for all the functions above
    async def upload_file(self, file: UploadFile, project_id: str, owner_id: str):
        """Complete upload workflow: validate, save to disk, register the asset."""

        # Step 1: project check
        project = await self.project_model.get_project(
            project_id=project_id,
            owner_id=owner_id
        )
        if project is None:
            return ResponseSignal.PROJECT_NOT_FOUND.value, None

        # Step 2: file validation
        is_valid, validation_signal = self.validate_uploaded_file(file=file)
        if not is_valid:
            return validation_signal, None

        # Step 3: generate unique file path and file_id
        file_path, file_id = self.generate_unique_filepath(
            original_filename=file.filename,
            project_id=project_id,
            owner_id=owner_id,
        )

        # Step 4: save to filesystem
        is_saved = await self._save_file_to_filesystem(file=file, file_path=file_path)
        if not is_saved:
            # Step 6: cleanup (a partial file may remain)
            self._remove_file_quietly(file_path)
            return ResponseSignal.FILE_UPLOAD_FAILED.value, None

        # Step 5: create asset record
        asset_record = await self._create_asset_record(
            project=project,
            file_id=file_id,
            file_path=file_path,
        )
        if asset_record is None:
            # Step 6: cleanup (the file has no asset record pointing to it)
            self._remove_file_quietly(file_path)
            return ResponseSignal.FILE_UPLOAD_FAILED.value, None

        # Step 7: success
        return ResponseSignal.FILE_UPLOAD_SUCCESS.value, {
            "file_id": asset_record.asset_name
        } 

     
 
            



   