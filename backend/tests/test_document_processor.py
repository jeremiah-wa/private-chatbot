import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, mock_open
from services.document_processor import DocumentProcessor

class TestDocumentProcessor:
    """Test document processing functionality"""
    
    @pytest.fixture
    def processor(self):
        """Create document processor instance"""
        return DocumentProcessor(chunk_size=100, chunk_overlap=20)
    
    def test_init(self):
        """Test processor initialization"""
        processor = DocumentProcessor(chunk_size=500, chunk_overlap=50)
        assert processor.chunk_size == 500
        assert processor.chunk_overlap == 50
    
    def test_process_txt_file(self, processor, temp_dir):
        """Test processing TXT file"""
        # Create test file
        test_file = temp_dir / "test.txt"
        test_content = "This is a test document with some content to process."
        test_file.write_text(test_content)
        
        # Process document
        documents = processor.process_document(str(test_file))
        
        assert len(documents) == 1
        assert documents[0]['content'] == test_content
        assert documents[0]['metadata']['filename'] == "test.txt"
        assert documents[0]['metadata']['file_type'] == ".txt"
        assert documents[0]['metadata']['chunk_index'] == 0
    
    def test_process_nonexistent_file(self, processor):
        """Test processing non-existent file"""
        with pytest.raises(FileNotFoundError):
            processor.process_document("nonexistent.txt")
    
    def test_process_unsupported_file(self, processor, temp_dir):
        """Test processing unsupported file type"""
        test_file = temp_dir / "test.exe"
        test_file.write_bytes(b"binary content")
        
        with pytest.raises(ValueError, match="Unsupported file type"):
            processor.process_document(str(test_file))
    
    def test_extract_txt_with_encoding_fallback(self, processor, temp_dir):
        """Test TXT extraction with encoding fallback"""
        test_file = temp_dir / "test.txt"
        
        # Mock file reading to simulate encoding error then success
        with patch("builtins.open", side_effect=[
            UnicodeDecodeError("utf-8", b"", 0, 1, "invalid start byte"),
            mock_open(read_data="fallback content").return_value
        ]):
            result = processor._extract_txt_text(test_file)
            assert result == "fallback content"
    
    def test_extract_pdf_error_handling(self, processor, temp_dir):
        """Test PDF extraction error handling"""
        test_file = temp_dir / "test.pdf"
        test_file.write_bytes(b"invalid pdf content")
        
        with pytest.raises(ValueError, match="Error reading PDF file"):
            processor._extract_pdf_text(test_file)
    
    def test_extract_docx_error_handling(self, processor, temp_dir):
        """Test DOCX extraction error handling"""
        test_file = temp_dir / "test.docx"
        test_file.write_bytes(b"invalid docx content")
        
        with pytest.raises(ValueError, match="Error reading DOCX file"):
            processor._extract_docx_text(test_file)
    
    def test_split_text_short(self, processor):
        """Test text splitting with short text"""
        text = "Short text"
        chunks = processor._split_text(text)
        assert len(chunks) == 1
        assert chunks[0] == text
    
    def test_split_text_long(self, processor):
        """Test text splitting with long text"""
        # Create text longer than chunk_size (100)
        text = "This is a long text. " * 10  # About 200 characters
        chunks = processor._split_text(text)
        
        assert len(chunks) > 1
        assert all(len(chunk) <= processor.chunk_size + processor.chunk_overlap for chunk in chunks)
    
    def test_split_text_sentence_boundary(self, processor):
        """Test text splitting respects sentence boundaries"""
        text = "First sentence. Second sentence. Third sentence. Fourth sentence."
        chunks = processor._split_text(text)
        
        # Should split at sentence boundaries when possible
        for chunk in chunks:
            if not chunk.endswith('.'):
                # If not ending with period, should be the last chunk
                assert chunk == chunks[-1]
    
    def test_split_text_word_boundary(self, processor):
        """Test text splitting respects word boundaries"""
        # Text without periods but with spaces
        text = "word " * 50  # About 250 characters
        chunks = processor._split_text(text)
        
        assert len(chunks) > 1
        
        # Check that chunks don't break in the middle of words
        # Since chunks are stripped, we need to check the original text positions
        original_text = text
        current_pos = 0
        
        for i, chunk in enumerate(chunks[:-1]):  # Exclude last chunk
            # Find where this chunk appears in the original text
            chunk_start = original_text.find(chunk, current_pos)
            chunk_end = chunk_start + len(chunk)
            
            # Check that the chunk doesn't end in the middle of a word
            # Either it should end at a space or at the end of the text
            if chunk_end < len(original_text):
                next_char = original_text[chunk_end]
                # Should not break in middle of word (next char should be space or we're at text end)
                assert next_char == ' ' or chunk_end == len(original_text), f"Chunk {i} breaks in middle of word"
            
            current_pos = chunk_start + 1
    
    def test_chunk_metadata(self, processor, temp_dir):
        """Test chunk metadata generation"""
        test_file = temp_dir / "test.txt"
        long_content = "This is a test. " * 20  # Force multiple chunks
        test_file.write_text(long_content)
        
        documents = processor.process_document(str(test_file))
        
        assert len(documents) > 1
        for i, doc in enumerate(documents):
            assert doc['metadata']['chunk_index'] == i
            assert doc['metadata']['total_chunks'] == len(documents)
            assert doc['metadata']['source'] == str(test_file)
            assert doc['metadata']['filename'] == "test.txt"
            assert doc['metadata']['file_type'] == ".txt"
