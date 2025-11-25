import unittest
from unittest.mock import patch
import sys
import os

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from audio_processing import compute_chunks
from document_writer import calculate_unique_time_ranges

class TestCore(unittest.TestCase):
    
    def test_compute_chunks_simple(self):
        """Test chunking without overlap (or small overlap relative to chunk)"""
        # 250 seconds duration, 100s chunks, 0 overlap
        # Chunks: 0-100, 100-200, 200-250
        chunks = compute_chunks(
            250 * 1000,
            chunk_target_sec=100,
            chunk_overlap_sec=0
        )
        self.assertEqual(len(chunks), 3)
        self.assertEqual(chunks[0], (0, 100000))
        self.assertEqual(chunks[1], (100000, 200000))
        self.assertEqual(chunks[2], (200000, 250000))

    def test_compute_chunks_overlap(self):
        """Test chunking with overlap"""
        # Step = 100 - 20 = 80
        # 0: 0-100
        # 1: 80-180
        # 2: 160-260 (but capped at 200)
        
        # Duration 200s
        chunks = compute_chunks(
            200 * 1000,
            chunk_target_sec=100,
            chunk_overlap_sec=20
        )
        # 0: 0-100
        # 1: 80-180
        # 2: 160-200
        
        self.assertEqual(len(chunks), 3)
        self.assertEqual(chunks[0], (0, 100000))
        self.assertEqual(chunks[1], (80000, 180000))
        self.assertEqual(chunks[2], (160000, 200000))

    def test_calculate_unique_time_ranges(self):
        """Test overlap calculation for document writing"""
        # Chunks: 0-100, 80-180, 160-200
        time_ranges = [
            (0.0, 100.0),
            (80.0, 180.0),
            (160.0, 200.0)
        ]
        
        unique = calculate_unique_time_ranges(time_ranges)
        
        # Expected:
        # 1. (0, 100, None)
        # 2. (80, 180, 100) -> Overlap ends at 100 (prev_end)
        # 3. (160, 200, 180) -> Overlap ends at 180 (prev_end)
        
        self.assertEqual(len(unique), 3)
        self.assertEqual(unique[0], (0.0, 100.0, None))
        self.assertEqual(unique[1], (80.0, 180.0, 100.0))
        self.assertEqual(unique[2], (160.0, 200.0, 180.0))

if __name__ == '__main__':
    unittest.main()
