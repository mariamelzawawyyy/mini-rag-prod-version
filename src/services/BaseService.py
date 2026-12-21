from ..helpers.config import get_settings
import os
import random
import string

# Provides what services share: the application settings
# (the most important one), the files directory, and a helper
# for generating random strings.

class BaseService:
    def __init__(self):

        self.app_settings = get_settings()
        self.base_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        # this file lives in src/services/, so two dirname calls give src/

        self.file_dir = os.path.join(
            self.base_dir,
            "assets/files"
        )
        os.makedirs(self.file_dir, exist_ok=True)
        # file_dir = src/assets/files

        self.vectordb_dir = os.path.join(
            self.base_dir,
            "assets/databases"
        )  # save the stuff of the vector db here
           # vector_dir =  src/assets/database

    def generate_random_string(self, length: int = 12) -> str:
        return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

    def get_vectordb_path(self, db_name: str) -> str:
        vectordb_path = os.path.join(
            self.vectordb_dir, db_name
        )
        os.makedirs(vectordb_path, exist_ok=True)
        return vectordb_path 
