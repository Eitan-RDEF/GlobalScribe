import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stitching_service import stitch_transcripts

class TestStitching(unittest.TestCase):
    
    @patch('stitching_service.st')
    def test_stitch_transcripts_logic(self, mock_st):
        """Test the stitching logic with a mock OpenAI client"""
        
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices[0].message.content = " MERGED_BOUNDARY "
        mock_client.chat.completions.create.return_value = mock_response
        
        # Setup test data
        # Chunk 1 ends with "end of chunk 1"
        # Chunk 2 starts with "start of chunk 2"
        # We simulate that "end of chunk 1" and "start of chunk 2" overlap
        chunk1 = "This is the content of chunk 1. It has some text at the end."
        chunk2 = "It has some text at the end. This is the content of chunk 2."
        
        transcripts = [chunk1, chunk2]
        
        # Run stitching
        # The logic takes last 1000 chars of A and first 1000 chars of B
        # And replaces them with the LLM output " MERGED_BOUNDARY "
        # Since our chunks are short, it will take the whole chunk as context
        
        result = stitch_transcripts(mock_client, transcripts)
        
        # Expected behavior:
        # prefix = chunk1[:-len(chunk1)] -> "" (because len(chunk1) < 1000)
        # suffix = chunk2[len(chunk2):] -> "" (because len(chunk2) < 1000)
        # result = "" + " MERGED_BOUNDARY " + ""
        
        # Wait, my logic in stitching_service.py for short strings might be tricky.
        # Let's check the code:
        # end_a = chunk_a[-1000:] if len > 1000 else chunk_a
        # prefix = chunk_a[:-len(end_a)]
        # If len < 1000, end_a = chunk_a. len(end_a) = len(chunk_a).
        # prefix = chunk_a[:-len(chunk_a)] -> chunk_a[:0] -> ""
        
        # The implementation strips the response, so we expect "MERGED_BOUNDARY"
        self.assertEqual(result, "MERGED_BOUNDARY")
        
        # Verify API call
        mock_client.chat.completions.create.assert_called_once()
        
    @patch('stitching_service.st')
    def test_stitch_long_strings(self, mock_st):
        """Test stitching with strings longer than context window"""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices[0].message.content = " [MERGED] "
        mock_client.chat.completions.create.return_value = mock_response
        
        # Create long strings
        # Prefix (2000 chars) + Boundary (100 chars)
        prefix_text = "A" * 2000
        boundary_text_a = "BOUNDARY_START"
        chunk1 = prefix_text + boundary_text_a
        
        # Boundary (100 chars) + Suffix (2000 chars)
        boundary_text_b = "BOUNDARY_END"
        suffix_text = "B" * 2000
        chunk2 = boundary_text_b + suffix_text
        
        # Context window is 1000
import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stitching_service import stitch_transcripts

class TestStitching(unittest.TestCase):
    
    @patch('stitching_service.st')
    def test_stitch_transcripts_logic(self, mock_st):
        """Test the stitching logic with a mock OpenAI client"""
        
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices[0].message.content = " MERGED_BOUNDARY "
        mock_client.chat.completions.create.return_value = mock_response
        
        # Setup test data
        # Chunk 1 ends with "end of chunk 1"
        # Chunk 2 starts with "start of chunk 2"
        # We simulate that "end of chunk 1" and "start of chunk 2" overlap
        chunk1 = "This is the content of chunk 1. It has some text at the end."
        chunk2 = "It has some text at the end. This is the content of chunk 2."
        
        transcripts = [chunk1, chunk2]
        
        # Run stitching
        # The logic takes last 1000 chars of A and first 1000 chars of B
        # And replaces them with the LLM output " MERGED_BOUNDARY "
        # Since our chunks are short, it will take the whole chunk as context
        
        result = stitch_transcripts(mock_client, transcripts)
        
        # Expected behavior:
        # prefix = chunk1[:-len(chunk1)] -> "" (because len(chunk1) < 1000)
        # suffix = chunk2[len(chunk2):] -> "" (because len(chunk2) < 1000)
        # result = "" + " MERGED_BOUNDARY " + ""
        
        # Wait, my logic in stitching_service.py for short strings might be tricky.
        # Let's check the code:
        # end_a = chunk_a[-1000:] if len > 1000 else chunk_a
        # prefix = chunk_a[:-len(end_a)]
        # If len < 1000, end_a = chunk_a. len(end_a) = len(chunk_a).
        # prefix = chunk_a[:-len(chunk_a)] -> chunk_a[:0] -> ""
        
        # The implementation strips the response, so we expect "MERGED_BOUNDARY"
        self.assertEqual(result, "MERGED_BOUNDARY")
        
        # Verify API call
        mock_client.chat.completions.create.assert_called_once()
        
    @patch('stitching_service.st')
    def test_stitch_long_strings(self, mock_st):
        """Test stitching with strings longer than context window"""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "[MERGED]"
        mock_client.chat.completions.create.return_value = mock_response
        
        # Create long strings
        # Prefix (2000 chars) + Boundary (100 chars)
        prefix_text = "A" * 2000
        boundary_text_a = "BOUNDARY_START"
        chunk1 = prefix_text + boundary_text_a
        
        # Boundary (100 chars) + Suffix (2000 chars)
        boundary_text_b = "BOUNDARY_END"
        suffix_text = "B" * 2000
        chunk2 = boundary_text_b + suffix_text
        
        # Context window is 1000
        # end_a will be last 1000 chars of chunk1
        # start_b will be first 1000 chars of chunk2
        
        result = stitch_transcripts(mock_client, [chunk1, chunk2])
        
        # Expected:
        # prefix part of chunk1 (first 2000 + len(boundary) - 1000) -> first 1014 chars
        # Actually: len(chunk1) = 2000 + 14 = 2014
        # end_a = last 1000 chars.
        # prefix = chunk1[:-1000] = first 1014 chars.
        
        # suffix part of chunk2
        # start_b = first 1000 chars.
        # suffix = chunk2[1000:] = last 1014 chars.
        
        expected_prefix = chunk1[:-1000]
        expected_suffix = chunk2[1000:]
        
        # Implementation strips the response
        self.assertEqual(result, expected_prefix + "[MERGED]" + expected_suffix)

if __name__ == '__main__':
    unittest.main()
