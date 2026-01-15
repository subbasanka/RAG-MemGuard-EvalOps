"""Upload and index routes for RAG Assistant API."""

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Header, HTTPException, Request, UploadFile
from pydantic import BaseModel

from src.build_index import build_and_save_index
from src.config import get_config, get_project_root
from src.dependencies import set_assistant
from src.logging_config import get_logger
from src.rag_chat import RAGAssistant
from src.auth import get_optional_user, get_current_user, ClerkUser
from src.memory import ConversationMemory

logger = get_logger(__name__)

router = APIRouter(tags=["Documents"])

# Lazy initialization of memory (ensures .env is loaded first)
_memory: Optional[ConversationMemory] = None


def get_memory() -> ConversationMemory:
    """Get or create ConversationMemory instance (lazy initialization)."""
    global _memory
    if _memory is None:
        _memory = ConversationMemory()
    return _memory


# --- Constants ---

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


# --- Pydantic Models ---

class UploadResponse(BaseModel):
    status: str
    filename: str
    message: str
    index_triggered: bool = False


# --- Background Tasks ---



def run_rebuild_task():
    """Background task to rebuild index."""
    try:
        logger.info("Starting background index rebuild")
        build_and_save_index()
        # Reinitialize assistant to pick up new index
        set_assistant(RAGAssistant())
        logger.info("Index rebuild complete and assistant reloaded")
    except Exception as e:
        logger.exception("Background index rebuild failed")


def run_incremental_index(file_path: Path):
    """Background task to add a single file to the index."""
    try:
        logger.info(f"Starting incremental index for {file_path.name}")
        from src.build_index import add_document_to_index
        
        # Add to existing index
        add_document_to_index(file_path)
        
        # NOTE: We might not strictly need to reload the entire assistant 
        # if the vector_store is managing connections efficiently, 
        # but reinitializing ensures it sees the latest state.
        # Alternatively, we could just let the next request pick it up 
        # if Qdrant handles concurrent reads/writes well (it does).
        # For safety/consistency, we'll reload.
        set_assistant(RAGAssistant())
        
        logger.info(f"Incremental index complete for {file_path.name}")
    except Exception as e:
        logger.exception(f"Incremental indexing failed for {file_path.name}")


# --- Routes ---

@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    auto_index: bool = True,
    background_tasks: BackgroundTasks = None,
    authorization: Optional[str] = Header(None),
):
    """Upload a document to Supabase Storage (or local disk as fallback)."""
    # Get user from authorization header
    user = None
    if authorization:
        try:
            user = await get_current_user(authorization)
            logger.info(f"User authenticated: {user.user_id}")
        except HTTPException:
            logger.warning("Auth header present but validation failed")
        except Exception as e:
            logger.error(f"Auth check error: {e}")
    else:
        logger.debug("No authorization header - anonymous upload")
    
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_ext}. Supported: {', '.join(SUPPORTED_EXTENSIONS)}"
        )
    
    # Read file content
    try:
        content = await file.read()
        file_size = len(content)
    except Exception as e:
        logger.exception("Failed to read uploaded file")
        raise HTTPException(status_code=500, detail=f"Failed to read file: {e}")
    
    # Create safe filename
    safe_name = "".join(c if c.isalnum() or c in "._- " else "_" for c in file.filename)
    
    # Determine content type
    content_types = {
        ".pdf": "application/pdf",
        ".txt": "text/plain",
        ".md": "text/markdown",
    }
    content_type = content_types.get(file_ext, "application/octet-stream")
    
    storage_path = None
    local_path = None
    
    # Debug logging to trace upload behavior
    logger.info(
        "Upload request received",
        user_authenticated=user is not None,
        user_id=user.user_id if user else None,
        memory_enabled=get_memory().enabled,
        filename=file.filename,
    )
    
    # If user is authenticated and Supabase is enabled, upload to Supabase Storage
    if user and get_memory().enabled:
        # Generate unique filename to avoid conflicts
        import uuid as uuid_module
        unique_name = f"{uuid_module.uuid4().hex[:8]}_{safe_name}"
        
        storage_path = get_memory().upload_file(
            user_id=user.user_id,
            filename=unique_name,
            file_content=content,
            content_type=content_type,
        )
        
        if storage_path:
            # Store document record in Supabase
            get_memory().add_document(
                user_id=user.user_id,
                filename=unique_name,
                original_filename=file.filename,
                file_size=file_size,
                file_type=file_ext,
                storage_path=storage_path,
            )
            logger.info(f"Document uploaded to Supabase Storage: {storage_path}")
        else:
            raise HTTPException(status_code=500, detail="Failed to upload to storage")
    else:
        # Fallback: Save to local disk for anonymous users or when Supabase not configured
        config = get_config()
        project_root = get_project_root()
        docs_dir = project_root / config.paths.documents_dir
        docs_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = docs_dir / safe_name
        
        # Handle duplicate names
        counter = 1
        original_stem = file_path.stem
        while file_path.exists():
            file_path = docs_dir / f"{original_stem}_{counter}{file_path.suffix}"
            counter += 1
        
        try:
            with open(file_path, "wb") as f:
                f.write(content)
            local_path = str(file_path)
            safe_name = file_path.name
            logger.info(f"Document uploaded to local disk: {file_path.name}")
        except Exception as e:
            logger.exception("File upload to disk failed")
            raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
    
    # Trigger index rebuild if requested
    # Trigger incremental index if requested
    index_triggered = False
    if auto_index and background_tasks:
        # Determine which file path to index
        # For Supabase uploads, we need to ensure the file is present locally for ingestion
        target_path = None
        
        if local_path:
            # Anonymous/Local upload - file is already here
            target_path = Path(local_path)
            
        elif storage_path and user and get_memory().enabled:
            # Supabase upload - we need to download/mirror it locally for ingestion
            # Logic similar to build_index.py sync
            config = get_config()
            project_root = get_project_root()
            docs_dir = project_root / config.paths.documents_dir
            docs_dir.mkdir(parents=True, exist_ok=True)
            
            # The 'unique_name' variable holds the filename we used
            target_path = docs_dir / unique_name
            
            # Save the content we already have in memory to this path
            # This avoids re-downloading it immediately
            try:
                with open(target_path, "wb") as f:
                    f.write(content)
                logger.debug(f"Mirrored Supabase file to {target_path} for indexing")
            except Exception as e:
                logger.error(f"Failed to mirror file locally for indexing: {e}")
                target_path = None

        if target_path:
            background_tasks.add_task(run_incremental_index, target_path)
            index_triggered = True
            logger.info(f"Incremental indexing triggered for {target_path.name}")
        else:
            logger.warning("Could not determine local path for indexing, skipping")
    
    final_filename = storage_path.split("/")[-1] if storage_path else safe_name
    
    return UploadResponse(
        status="success",
        filename=final_filename,
        message=f"File uploaded successfully" + (" - indexing started" if index_triggered else ""),
        index_triggered=index_triggered,
    )


@router.post("/index/rebuild")
async def rebuild_index(background_tasks: BackgroundTasks):
    """Trigger index rebuild in background."""
    background_tasks.add_task(run_rebuild_task)
    return {"status": "accepted", "message": "Index rebuild started in background"}


class DocumentInfo(BaseModel):
    filename: str
    size_bytes: int
    size_display: str
    extension: str
    uploaded_at: str


class DocumentListResponse(BaseModel):
    documents: list[DocumentInfo]
    total: int


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(authorization: Optional[str] = Header(None)):
    """List all uploaded documents. If authenticated, shows only user's documents from Supabase."""
    
    # Get user from authorization header
    user = None
    if authorization:
        try:
            user = await get_current_user(authorization)
            logger.info(f"Listing documents for user: {user.user_id}")
        except HTTPException:
            pass  # Invalid token, continue as anonymous
        except Exception as e:
            logger.error(f"Auth check error: {e}")
    
    # If user is authenticated and Supabase is configured, get from Supabase
    if user and get_memory().enabled:
        user_docs = get_memory().list_documents(user.user_id)
        documents = []
        for doc in user_docs:
            size_bytes = doc.file_size or 0
            if size_bytes < 1024:
                size_display = f"{size_bytes} B"
            elif size_bytes < 1024 * 1024:
                size_display = f"{size_bytes / 1024:.1f} KB"
            else:
                size_display = f"{size_bytes / (1024 * 1024):.1f} MB"
            
            documents.append(DocumentInfo(
                filename=doc.filename,
                size_bytes=size_bytes,
                size_display=size_display,
                extension=doc.file_type or "",
                uploaded_at=doc.created_at.isoformat(),
            ))
        return DocumentListResponse(documents=documents, total=len(documents))
    
    # Fallback: list all files from disk (for anonymous users or when Supabase not configured)
    config = get_config()
    project_root = get_project_root()
    docs_dir = project_root / config.paths.documents_dir
    
    documents = []
    
    if docs_dir.exists():
        for file_path in docs_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
                stat = file_path.stat()
                size_bytes = stat.st_size
                
                # Format size for display
                if size_bytes < 1024:
                    size_display = f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    size_display = f"{size_bytes / 1024:.1f} KB"
                else:
                    size_display = f"{size_bytes / (1024 * 1024):.1f} MB"
                
                # Format timestamp
                from datetime import datetime
                uploaded_at = datetime.fromtimestamp(stat.st_mtime).isoformat()
                
                documents.append(DocumentInfo(
                    filename=file_path.name,
                    size_bytes=size_bytes,
                    size_display=size_display,
                    extension=file_path.suffix.lower(),
                    uploaded_at=uploaded_at,
                ))
    
    # Sort by upload time (newest first)
    documents.sort(key=lambda d: d.uploaded_at, reverse=True)
    
    return DocumentListResponse(documents=documents, total=len(documents))


@router.delete("/documents/{filename}")
async def delete_document(
    filename: str,
    background_tasks: BackgroundTasks,
    authorization: Optional[str] = Header(None),
):
    """Delete a document from Supabase Storage (or local disk) and remove vectors."""
    safe_filename = Path(filename).name
    deleted = False
    storage_path = None
    
    # Get user from authorization header
    user = None
    if authorization:
        try:
            user = await get_current_user(authorization)
            logger.info(f"Delete request for user: {user.user_id}")
        except HTTPException:
            pass  # Invalid token, continue as anonymous
        except Exception as e:
            logger.error(f"Auth check error: {e}")
    
    # If user is authenticated and Supabase is enabled, delete from Supabase Storage
    if user and get_memory().enabled:
        # Find the document record
        user_docs = get_memory().list_documents(user.user_id)
        for doc in user_docs:
            if doc.filename == safe_filename or doc.original_filename == safe_filename:
                storage_path = doc.storage_path
                # Delete from Supabase Storage
                if storage_path:
                    get_memory().delete_file(storage_path)
                # Delete document record
                get_memory().delete_document(doc.id, user.user_id)
                deleted = True
                logger.info(f"Document deleted from Supabase: {safe_filename}")
                break
        
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Document not found: {filename}")
    else:
        # Fallback: Delete from local disk
        config = get_config()
        project_root = get_project_root()
        docs_dir = project_root / config.paths.documents_dir
        file_path = docs_dir / safe_filename
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"Document not found: {filename}")
        
        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            raise HTTPException(status_code=400, detail="Invalid file type")
        
        try:
            file_path.unlink()
            deleted = True
            logger.info(f"Document deleted from disk: {filename}")
        except Exception as e:
            logger.exception("Document deletion from disk failed")
            raise HTTPException(status_code=500, detail=f"Failed to delete document: {e}")
    
    # Delete vectors from Qdrant in background
    from src.build_index import delete_vectors_by_source
    background_tasks.add_task(delete_vectors_by_source, safe_filename)
    
    return {
        "status": "success", 
        "message": f"Document '{filename}' deleted and vectors removed from index"
    }

