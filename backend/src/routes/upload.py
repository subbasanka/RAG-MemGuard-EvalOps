"""Upload and index routes for RAG Assistant API."""

from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from pydantic import BaseModel

from src.build_index import build_and_save_index
from src.config import get_config, get_project_root
from src.dependencies import set_assistant
from src.logging_config import get_logger
from src.rag_chat import RAGAssistant

logger = get_logger(__name__)

router = APIRouter(tags=["Documents"])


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


# --- Routes ---

@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    auto_index: bool = True,
    background_tasks: BackgroundTasks = None,
):
    """Upload a document and optionally trigger index rebuild."""
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_ext}. Supported: {', '.join(SUPPORTED_EXTENSIONS)}"
        )
    
    # Get documents directory
    config = get_config()
    project_root = get_project_root()
    docs_dir = project_root / config.paths.documents_dir
    docs_dir.mkdir(parents=True, exist_ok=True)
    
    # Create safe filename
    safe_name = "".join(c if c.isalnum() or c in "._- " else "_" for c in file.filename)
    file_path = docs_dir / safe_name
    
    # Handle duplicate names
    counter = 1
    original_stem = file_path.stem
    while file_path.exists():
        file_path = docs_dir / f"{original_stem}_{counter}{file_path.suffix}"
        counter += 1
    
    # Save file
    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        logger.info(f"Document uploaded: {file_path.name}")
    except Exception as e:
        logger.exception("File upload failed")
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
    
    # Trigger index rebuild if requested
    index_triggered = False
    if auto_index and background_tasks:
        background_tasks.add_task(run_rebuild_task)
        index_triggered = True
        logger.info("Index rebuild triggered after upload")
    
    return UploadResponse(
        status="success",
        filename=file_path.name,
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
async def list_documents():
    """List all uploaded documents."""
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
async def delete_document(filename: str, background_tasks: BackgroundTasks):
    """Delete a document and remove its vectors from Qdrant."""
    config = get_config()
    project_root = get_project_root()
    docs_dir = project_root / config.paths.documents_dir
    
    # Security: Prevent path traversal
    safe_filename = Path(filename).name
    file_path = docs_dir / safe_filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Document not found: {filename}")
    
    if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    try:
        # Delete the file
        file_path.unlink()
        logger.info(f"Document deleted from disk: {filename}")
        
        # Delete vectors from Qdrant in background
        from src.build_index import delete_vectors_by_source
        background_tasks.add_task(delete_vectors_by_source, safe_filename)
        
        return {
            "status": "success", 
            "message": f"Document '{filename}' deleted and vectors removed from index"
        }
    except Exception as e:
        logger.exception("Document deletion failed")
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {e}")

