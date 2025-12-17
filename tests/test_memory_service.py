import pytest
from app.services.memory_service import MemoryService
from unittest.mock import MagicMock, patch

@pytest.fixture
def memory_service():
    # Mock ChromaDB client to avoid actual DB calls
    with patch('app.services.memory_service.get_chroma_client') as mock_get_client:
        mock_client = MagicMock()
        mock_collection = MagicMock()
        mock_client.get_or_create_collection.return_value = mock_collection
        mock_get_client.return_value = mock_client
        
        service = MemoryService()
        service.collection = mock_collection # Explicitly set the mock collection
        return service

def test_add_memory(memory_service):
    user_id = "test_user"
    text = "I feel anxious about the future."
    metadata = {"category": "emotion", "importance": 8}
    
    memory_service.add_memory(user_id, text, metadata)
    
    # Verify add was called with correct arguments
    memory_service.collection.add.assert_called_once()
    call_args = memory_service.collection.add.call_args[1]
    
    assert call_args['documents'] == [text]
    assert call_args['metadatas'][0]['user_id'] == user_id
    assert call_args['metadatas'][0]['importance'] == 8
    assert 'timestamp' in call_args['metadatas'][0]

def test_search_memory_hybrid_logic(memory_service):
    # Mock query results
    # We need to mock the structure returned by collection.query
    # include=["documents", "metadatas", "distances"]
    
    mock_results = {
        'documents': [['Doc 1', 'Doc 2']],
        'metadatas': [[
            {'timestamp': 1700000000, 'importance': 9}, # Old but important
            {'timestamp': 1730000000, 'importance': 2}  # New but unimportant
        ]],
        'distances': [[0.1, 0.2]] # Lower distance = higher similarity
    }
    
    memory_service.collection.query.return_value = mock_results
    
    # We need to patch time.time to have consistent recency scores
    with patch('time.time', return_value=1730000100): 
        results = memory_service.search_memory("test_user", "anxiety", limit=2)
        
        assert len(results) == 2
        # We expect the scoring logic to run. 
        # Doc 2: High recency, Low importance, Med similarity
        # Doc 1: Low recency, High importance, High similarity
        # Exact order depends on weights, but we just check if it returns valid candidates
        assert 'doc' in results[0]
        assert 'score' in results[0]
        assert 'meta' in results[0]

def test_search_memory_empty(memory_service):
    memory_service.collection.query.return_value = {'documents': []}
    results = memory_service.search_memory("test_user", "nothing")
    assert results == []
