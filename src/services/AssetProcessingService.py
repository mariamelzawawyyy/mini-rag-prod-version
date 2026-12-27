
from .BaseService import BaseService
from .ProjectService import ProjectService

import os
import codecs

from ..models.ProjectModel import ProjectModel
from ..models.AssetModel import AssetModel
from ..models.DataChunkModel import DataChunkModel
from ..models.Enums import (
    ResponseSignal,
    AssetTypeEnums,
    ProcessingEnums
)

from langchain_community.document_loaders import (
    TextLoader,
    PyMuPDFLoader
)

from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import Optional
from ..models.DataChunkModel import DataChunk, DataChunkModel


class AssetProcessingService(BaseService):

    #pass the db models we will use using constructor injection 
    def __init__(
        self,
        project_model: ProjectModel,
        asset_model: AssetModel,
        chunk_model: DataChunkModel,
    ):
        super().__init__()

        self.project_model = project_model
        self.asset_model = asset_model
        self.chunk_model = chunk_model


    # async factory pattern 
    @classmethod
    async def create_instance(cls, db_client: object):

        project_model = await ProjectModel.create_instance(
            db_client=db_client
        )

        asset_model = await AssetModel.create_instance(
            db_client=db_client
        )

        chunk_model = await DataChunkModel.create_instance(
            db_client=db_client
        )

        return cls(
            project_model=project_model,
            asset_model=asset_model,
            chunk_model=chunk_model,
        )
 
    # Helper methods
    
    def get_file_path(self, project_path: str, file_id: str) -> str:

        project_dir = os.path.realpath(project_path)

        file_path = os.path.realpath(
            os.path.join(project_dir, file_id)
        )

        # Ensure the file stays inside the project directory
        # prevent path traversal 
        if os.path.commonpath([project_dir, file_path]) != project_dir:
            raise ValueError("Invalid file id")

        return file_path

    def detect_file_type(self, file_path: str) -> str:

        # Fallback used only when the file has no extension
        # Detect file type using the first bytes of content
        with open(file_path, "rb") as f:
            header = f.read(2048)

        if header.startswith(b"%PDF-"):
            return ".pdf"

        # Plain text: no null bytes and valid UTF-8
        if b"\x00" not in header:
            try:
                codecs.getincrementaldecoder("utf-8")().decode(
                    header,
                    final=False
                )
                return ".txt"

            except UnicodeDecodeError:
                pass

        return ""

    def get_file_extension(
        self,
        project_path: str,
        file_id: str
    ) -> str:

        file_path = self.get_file_path(
            project_path=project_path,
            file_id=file_id
        )

        extension = os.path.splitext(file_path)[-1].lower()

        if not extension:
            extension = self.detect_file_type(file_path)

        return extension

    def get_file_loader(
        self,
        project_path: str,
        file_id: str
    ):

        file_path = self.get_file_path(
            project_path=project_path,
            file_id=file_id
        )

        # First check if the file actually exists
        if not os.path.isfile(file_path):
            return None

        # Detect file extension after checking existence
        file_extension = self.get_file_extension(
            project_path=project_path,
            file_id=file_id
        )

        if file_extension == ProcessingEnums.TXT.value:
            return TextLoader(file_path, encoding="utf-8")

        elif file_extension == ProcessingEnums.PDF.value:
            return PyMuPDFLoader(file_path)

        else:
            raise ValueError(
                f"Unsupported file type: {file_extension or 'unknown'}"
            )

    def get_file_content(
        self,
        project_path: str,
        file_id: str
    ):

        loader = self.get_file_loader(
            project_path=project_path,
            file_id=file_id
        )

        if loader:
            return loader.load()

        return None

    def chunk_file_content(
        self,
        file_content: list,
        file_id: str,
        chunk_size: int = 100,
        overlap_size: int = 20
    ):

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap_size,
            length_function=len
        )

        file_content_texts = [
            record.page_content
            for record in file_content
        ]

        file_content_metadata = [
            record.metadata
            for record in file_content
        ]

        chunks = text_splitter.create_documents(
            file_content_texts,
            metadatas=file_content_metadata
        )

        return chunks


    # the orchestrator of all the above
    async def process_asset(
        self,
        project,
        asset,
        chunk_size: int = 100,
        overlap_size: int = 20,
        version_id :  Optional[str] = None
    ):
        """
        Read, extract, and chunk a single asset.
        Returns DataChunk objects without persisting them.
        """

        # 1. Get the project directory
        project_path = ProjectService().get_project_path(
            project_id=project.project_id,
            owner_id=project.owner_id
        )

        # 2. Read the asset content
        file_content = self.get_file_content(
            project_path=project_path,
            file_id=asset.asset_name
        )

        if not file_content:
            return ResponseSignal.PROCESSING_FAILED.value, None

        # 3. Split the extracted content into chunks
        file_chunks = self.chunk_file_content(
            file_content=file_content,
            file_id=asset.asset_name,
            chunk_size=chunk_size,
            overlap_size=overlap_size
        )

        if not file_chunks:
            return ResponseSignal.PROCESSING_FAILED.value, None

        # 4. Convert LangChain documents into DataChunk objects
        data_chunks = [
            DataChunk(
                chunk_text=chunk.page_content,
                chunk_metadata=chunk.metadata,
                chunk_order=chunk_index + 1,
                chunk_project_id=project.id,
                chunk_asset_id=asset.id
            )
            for chunk_index, chunk in enumerate(file_chunks)
        ]

        return ResponseSignal.SUCCESS.value, data_chunks

     
    
 
 

