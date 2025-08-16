import pytest
import tempfile
import shutil
from pathlib import Path
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
import os

# Set test environment variables
os.environ["CHROMA_PERSIST_DIRECTORY"] = "./tests/test_chroma_db"
os.environ["UPLOAD_DIRECTORY"] = "./tests/test_uploads"

# Ensure test directories exist before importing main
test_upload_dir = Path("./tests/test_uploads")
test_chroma_dir = Path("./tests/test_chroma_db")
test_upload_dir.mkdir(parents=True, exist_ok=True)
test_chroma_dir.mkdir(parents=True, exist_ok=True)

from main import app

@pytest.fixture
def client():
    """Create test client for FastAPI app"""
    with TestClient(app) as test_client:
        yield test_client

@pytest.fixture
def temp_dir():
    """Create temporary directory for test files"""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)

@pytest.fixture
def sample_pdf_content():
    """Sample PDF content for testing"""
    return b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n2 0 obj\n<<\n/Type /Pages\n/Kids [3 0 R]\n/Count 1\n>>\nendobj\n3 0 obj\n<<\n/Type /Page\n/Parent 2 0 R\n/MediaBox [0 0 612 792]\n/Contents 4 0 R\n>>\nendobj\n4 0 obj\n<<\n/Length 44\n>>\nstream\nBT\n/F1 12 Tf\n72 720 Td\n(Test PDF content) Tj\nET\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000206 00000 n \ntrailer\n<<\n/Size 5\n/Root 1 0 R\n>>\nstartxref\n299\n%%EOF"

@pytest.fixture
def cleanup_test_dirs():
    """Cleanup test directories after tests"""
    yield
    # Cleanup test directories with error handling
    test_dirs = ["./tests/test_chroma_db", "./tests/test_uploads"]
    for dir_path in test_dirs:
        if Path(dir_path).exists():
            try:
                shutil.rmtree(dir_path)
            except (PermissionError, OSError):
                # If files are locked, try to remove individual files
                import time
                time.sleep(0.1)
                try:
                    shutil.rmtree(dir_path)
                except (PermissionError, OSError):
                    pass  # Ignore if still can't delete
