"""
Tests for keyword detector
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import unittest
from core.keyword_detector import KeywordDetector


class TestKeywordDetector(unittest.TestCase):
    """Test cases for KeywordDetector."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.keywords = ["Khánh", "Lê Nam Khánh"]
        self.detector = KeywordDetector(self.keywords, sensitivity=0.6)
    
    def test_exact_match(self):
        """Test exact keyword matching."""
        result = self.detector.detect("Xin chào Khánh")
        self.assertIn("Khánh", result)
    
    def test_full_name_match(self):
        """Test full name matching."""
        result = self.detector.detect("Lê Nam Khánh có nghe không?")
        self.assertIn("Lê Nam Khánh", result)
    
    def test_case_insensitive(self):
        """Test case insensitive matching."""
        result = self.detector.detect("KHÁNH ơi")
        self.assertIn("Khánh", result)
    
    def test_no_match(self):
        """Test no keyword match."""
        result = self.detector.detect("Xin chào các bạn")
        self.assertEqual(result, [])
    
    def test_without_accents(self):
        """Test matching without Vietnamese accents."""
        result = self.detector.detect("Khanh oi nghe may di")
        self.assertIn("Khánh", result)
    
    def test_multiple_keywords(self):
        """Test detecting multiple keywords."""
        result = self.detector.detect("Khánh và Lê Nam Khánh đều có mặt")
        self.assertEqual(len(result), 2)
    
    def test_empty_text(self):
        """Test with empty text."""
        result = self.detector.detect("")
        self.assertEqual(result, [])
    
    def test_empty_keywords(self):
        """Test with no keywords."""
        detector = KeywordDetector([], sensitivity=0.6)
        result = detector.detect("Khánh ơi")
        self.assertEqual(result, [])
    
    def test_update_keywords(self):
        """Test updating keywords."""
        self.detector.update_keywords(["Minh", "Tuấn"])
        result = self.detector.detect("Minh ơi")
        self.assertIn("Minh", result)
        result = self.detector.detect("Khánh ơi")
        self.assertEqual(result, [])
    
    def test_add_keyword(self):
        """Test adding a keyword."""
        self.detector.add_keyword("Hùng")
        result = self.detector.detect("Hùng đâu rồi?")
        self.assertIn("Hùng", result)
    
    def test_remove_keyword(self):
        """Test removing a keyword."""
        self.detector.remove_keyword("Khánh")
        result = self.detector.detect("Khánh ơi")
        self.assertNotIn("Khánh", result)
    
    def test_sensitivity(self):
        """Test sensitivity adjustment."""
        # High sensitivity - strict matching
        self.detector.set_sensitivity(0.9)
        result = self.detector.detect("Khaanh")  # Typo
        self.assertEqual(result, [])
        
        # Low sensitivity - fuzzy matching
        self.detector.set_sensitivity(0.5)
        result = self.detector.detect("Khaanh")
        self.assertIn("Khánh", result)


class TestVietnameseMatching(unittest.TestCase):
    """Test Vietnamese-specific matching."""
    
    def test_vietnamese_names(self):
        """Test common Vietnamese names."""
        keywords = ["Nguyễn Văn An", "Trần Thị Bình"]
        detector = KeywordDetector(keywords, sensitivity=0.6)
        
        result = detector.detect("Anh Nguyễn Văn An đã đến")
        self.assertIn("Nguyễn Văn An", result)
        
        result = detector.detect("Chị Trần Thị Bình gọi điện")
        self.assertIn("Trần Thị Bình", result)
    
    def test_tone_variations(self):
        """Test with different tone marks."""
        detector = KeywordDetector(["Hà Nội"], sensitivity=0.6)
        
        # With accents
        result = detector.detect("Tôi sống ở Hà Nội")
        self.assertIn("Hà Nội", result)
        
        # Without accents
        result = detector.detect("Toi song o Ha Noi")
        self.assertIn("Hà Nội", result)


if __name__ == "__main__":
    unittest.main()
