from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from .database.postgres import engine
# Fixed: Combined duplicate mongo imports into a single line
from .database.mongo import mongo_client, mongo_db

from .routers import auth_router, base_router, data_router, project_router , nlp_router
from .stores.llm.LLMProviderFactory import LLMProviderFactory
from .stores.vectordb.VectorDBProviderFactory import VectorDBProviderFactory
from .helpers.config import get_settings
from stores.llm.templates.template_parser import TemplateParser

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        # Startup: Check PostgreSQL connection
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

        # Startup: Check MongoDB connection
        await mongo_client.admin.command("ping")

        app.db_client = mongo_db
 
        settings = get_settings()
        
        # Instantiate your factories
        llm_provider_factory = LLMProviderFactory(settings)
        vector_db_provider_factory = VectorDBProviderFactory(settings) 

        # Generate-client initialization
        app.generation_client = llm_provider_factory.create(
            provider=settings.generation_backend
        )
        app.generation_client.set_generation_model(
            model_id=settings.generation_model_id
        )

        # Embedding model initialization
        app.embedding_client = llm_provider_factory.create(
            provider=settings.embedding_backend
        ) 
        app.embedding_client.set_embedding_model(
            model_id=settings.embedding_model_id,
            embedding_size=settings.embedding_model_size
        )

        # VectorDB client initialization
        app.vectordb_client = vector_db_provider_factory.create(
           provider=settings.vector_db_backend
        )
        app.vectordb_client.connect() 


        # Template parser object initialization
        app.template_parser = TemplateParser(
            language = settings.default_lang) 

        
        yield

    finally:
        # Shutdown: Close database connections
        await engine.dispose()
        await mongo_client.close()

        # FIXED: Corrected spelling typo here (vectodb -> vectordb)
        if hasattr(app, "vectordb_client"):
            app.vectordb_client.disconnect()  


app = FastAPI(
    title="Mini RAG API",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(auth_router)  
app.include_router(base_router)  
app.include_router(project_router)  
app.include_router(data_router) 
app.include_router(nlp_router)
 


  
  