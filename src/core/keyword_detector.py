"""
Keyword Detection Module for PJAudio
Detects specified keywords in transcribed text with smart context awareness
"""

import re
from typing import List, Set
from difflib import SequenceMatcher


class KeywordDetector:
    """Detect keywords in text with context-aware matching."""
    
    # Các từ/cụm từ mà khi đi sau "Khánh" thì KHÔNG phải gọi tên người
    # Ví dụ: "Khánh Hòa", "Khánh Thành", "Khánh Hội" -> địa danh
    EXCLUDED_COMBINATIONS = {
        "khánh hòa", "khanh hoa",
        "khánh thành", "khanh thanh", 
        "khánh hội", "khanh hoi",
        "khánh niên", "khanh nien",
        "khánh tiết", "khanh tiet",
        "khánh thọ", "khanh tho",
        "khánh điển", "khanh dien",
        "khánh hạ", "khanh ha",
        "khánh lễ", "khanh le",
        "vĩnh khánh", "vinh khanh",
        "hoàn khánh", "hoan khanh",
        "đại khánh", "dai khanh",
    }
    
    # Các từ thường đi sau tên người khi gọi (context words)
    # Ví dụ: "Khánh ơi", "Khánh đâu", "Khánh à"
    CALLING_CONTEXT_WORDS = {
        "ơi", "oi", "đâu", "dau", "à", "a", "nhé", "nhe", 
        "nha", "rồi", "roi", "chưa", "chua", "không", "khong",
        "đi", "di", "này", "nay", "kìa", "kia", "hả", "ha",
        "nhỉ", "nhi", "vậy", "vay", "thế", "the", "sao", 
        "nào", "nao", "hỡi", "hoi", "hời", "hey", "ê", "e"
    }
    
    # Các từ thường đi trước tên người
    CALLING_PREFIX_WORDS = {
        "bạn", "ban", "anh", "chị", "chi", "em", "ông", "ong",
        "bà", "ba", "cô", "co", "chú", "chu", "dì", "di",
        "thầy", "thay", "cậu", "cau", "mày", "may", "tao",
        "với", "voi", "gọi", "goi", "hỏi", "hoi", "cho",
        "của", "cua", "là", "la", "này", "nay", "kia",
        "mời", "moi", "xin", "hey", "ê", "e", "ơi", "oi"
    }
    
    def __init__(self, keywords: List[str], sensitivity: float = 0.7):
        """
        Initialize keyword detector.
        
        Args:
            keywords: List of keywords to detect
            sensitivity: Matching sensitivity (0.0 - 1.0), higher = stricter
        """
        self.keywords = keywords
        self.sensitivity = sensitivity
        
        # Precompute normalized keywords
        self._normalized_keywords = [self._normalize(k) for k in keywords]
        
        # Vietnamese character variations for accent removal
        self._vietnamese_map = {
            'a': ['á', 'à', 'ả', 'ã', 'ạ', 'ă', 'ắ', 'ằ', 'ẳ', 'ẵ', 'ặ', 'â', 'ấ', 'ầ', 'ẩ', 'ẫ', 'ậ'],
            'e': ['é', 'è', 'ẻ', 'ẽ', 'ẹ', 'ê', 'ế', 'ề', 'ể', 'ễ', 'ệ'],
            'i': ['í', 'ì', 'ỉ', 'ĩ', 'ị'],
            'o': ['ó', 'ò', 'ỏ', 'õ', 'ọ', 'ô', 'ố', 'ồ', 'ổ', 'ỗ', 'ộ', 'ơ', 'ớ', 'ờ', 'ở', 'ỡ', 'ợ'],
            'u': ['ú', 'ù', 'ủ', 'ũ', 'ụ', 'ư', 'ứ', 'ừ', 'ử', 'ữ', 'ự'],
            'y': ['ý', 'ỳ', 'ỷ', 'ỹ', 'ỵ'],
            'd': ['đ']
        }
    
    def _normalize(self, text: str) -> str:
        """Normalize text for comparison."""
        return text.lower().strip()
    
    def _remove_vietnamese_accents(self, text: str) -> str:
        """Remove Vietnamese diacritical marks."""
        result = text.lower()
        for base_char, variants in self._vietnamese_map.items():
            for variant in variants:
                result = result.replace(variant, base_char)
        return result
    
    def _similarity(self, s1: str, s2: str) -> float:
        """Calculate similarity ratio between two strings."""
        return SequenceMatcher(None, s1, s2).ratio()
    
    def _is_excluded_combination(self, text: str, keyword_pos: int, keyword: str) -> bool:
        """
        Check if keyword is part of an excluded combination (like địa danh).
        """
        text_lower = text.lower()
        keyword_lower = keyword.lower()
        text_no_accent = self._remove_vietnamese_accents(text_lower)
        
        # Check for excluded combinations
        for excluded in self.EXCLUDED_COMBINATIONS:
            excluded_no_accent = self._remove_vietnamese_accents(excluded)
            if excluded in text_lower or excluded_no_accent in text_no_accent:
                print(f"[DETECTOR] Excluded: found '{excluded}' in text")
                return True
        
        # Get context after the keyword
        after_start = keyword_pos + len(keyword)
        after_text = text_lower[after_start:after_start + 15].strip()
        after_no_accent = self._remove_vietnamese_accents(after_text)
        
        after_words = after_text.split()
        if after_words:
            next_word = after_words[0]
            next_word_no_accent = self._remove_vietnamese_accents(next_word)
            
            # Common words that form place names with "Khánh"
            place_words = {"hòa", "hoa", "thành", "thanh", "hội", "hoi", 
                          "niên", "nien", "tiết", "tiet", "thọ", "tho",
                          "điển", "dien", "hạ", "ha", "lễ", "le", "sơn", "son"}
            
            if next_word_no_accent in place_words or next_word in place_words:
                print(f"[DETECTOR] Excluded: '{keyword}' + '{next_word}' (place name)")
                return True
        
        return False
    
    def _is_calling_context(self, text: str, keyword_pos: int, keyword: str) -> bool:
        """
        Check if keyword appears in a calling context (someone calling the name).
        """
        text_lower = text.lower()
        text_no_accent = self._remove_vietnamese_accents(text_lower)
        
        after_start = keyword_pos + len(keyword)
        after_text = text_lower[after_start:].strip()
        before_text = text_lower[:keyword_pos].strip()
        
        after_no_accent = self._remove_vietnamese_accents(after_text)
        before_no_accent = self._remove_vietnamese_accents(before_text)
        
        # Check calling context word after name
        after_words = after_text.split()
        after_words_no_accent = after_no_accent.split()
        
        if after_words:
            first_after = after_words[0]
            first_after_no_accent = after_words_no_accent[0] if after_words_no_accent else ""
            
            if first_after in self.CALLING_CONTEXT_WORDS or first_after_no_accent in self.CALLING_CONTEXT_WORDS:
                print(f"[DETECTOR] Calling context: '{keyword}' + '{first_after}'")
                return True
        
        # Check prefix word before name
        before_words = before_text.split()
        before_words_no_accent = before_no_accent.split()
        
        if before_words:
            last_before = before_words[-1]
            last_before_no_accent = before_words_no_accent[-1] if before_words_no_accent else ""
            
            if last_before in self.CALLING_PREFIX_WORDS or last_before_no_accent in self.CALLING_PREFIX_WORDS:
                print(f"[DETECTOR] Calling prefix: '{last_before}' + '{keyword}'")
                return True
        
        # If keyword is at the end of text
        if not after_text or after_text[0] in '.,!?;:\n':
            print(f"[DETECTOR] Name at end: '{keyword}'")
            return True
        
        # If the text is short (likely just calling the name)
        if len(text.split()) <= 5:
            print(f"[DETECTOR] Short text with name: '{text}'")
            return True
        
        return False
    
    def _find_keyword_position(self, text: str, keyword: str) -> int:
        """Find position of keyword in text."""
        text_lower = text.lower()
        keyword_lower = keyword.lower()
        
        pos = text_lower.find(keyword_lower)
        if pos >= 0:
            return pos
        
        text_no_accent = self._remove_vietnamese_accents(text_lower)
        keyword_no_accent = self._remove_vietnamese_accents(keyword_lower)
        
        return text_no_accent.find(keyword_no_accent)
    
    def _smart_match(self, text: str, keyword: str) -> bool:
        """
        Smart matching that considers context.
        """
        text_norm = self._normalize(text)
        keyword_norm = self._normalize(keyword)
        
        text_no_accent = self._remove_vietnamese_accents(text_norm)
        keyword_no_accent = self._remove_vietnamese_accents(keyword_norm)
        
        # For multi-word keywords like "Lê Nam Khánh"
        if len(keyword.split()) > 1:
            if keyword_norm in text_norm or keyword_no_accent in text_no_accent:
                print(f"[DETECTOR] Full name match: '{keyword}' in '{text}'")
                return True
            
            # Fuzzy match for multi-word
            keyword_words = keyword_norm.split()
            text_words = text_norm.split()
            
            matched = 0
            for kw in keyword_words:
                kw_no_accent = self._remove_vietnamese_accents(kw)
                for tw in text_words:
                    tw_no_accent = self._remove_vietnamese_accents(tw)
                    if self._similarity(kw, tw) >= self.sensitivity or \
                       self._similarity(kw_no_accent, tw_no_accent) >= self.sensitivity:
                        matched += 1
                        break
            
            if matched >= len(keyword_words):
                print(f"[DETECTOR] Fuzzy full name match: '{keyword}' in '{text}'")
                return True
            
            return False
        
        # For single-word keywords like "Khánh"
        found = False
        keyword_pos = -1
        
        if keyword_norm in text_norm:
            found = True
            keyword_pos = text_norm.find(keyword_norm)
        elif keyword_no_accent in text_no_accent:
            found = True
            keyword_pos = text_no_accent.find(keyword_no_accent)
        else:
            for i, word in enumerate(text_norm.split()):
                word_no_accent = self._remove_vietnamese_accents(word)
                if self._similarity(keyword_norm, word) >= self.sensitivity or \
                   self._similarity(keyword_no_accent, word_no_accent) >= self.sensitivity:
                    found = True
                    keyword_pos = text_norm.find(word)
                    break
        
        if not found:
            return False
        
        # Check exclusions first
        if self._is_excluded_combination(text, keyword_pos, keyword):
            return False
        
        # Check if it's in a calling context
        if self._is_calling_context(text, keyword_pos, keyword):
            return True
        
        print(f"[DETECTOR] No calling context: '{keyword}' in '{text}'")
        return False
    
    # Các cụm từ thường xuất hiện trong quảng cáo/video - bỏ qua
    IGNORED_PHRASES = {
        "subscribe", "kênh", "channel", "video", "like", "share",
        "comment", "bell", "notification", "hấp dẫn", "bỏ lỡ",
        "đăng ký", "theo dõi", "xem thêm", "click", "link"
    }
    
    # Các câu hallucination phổ biến của Whisper - bỏ qua hoàn toàn
    HALLUCINATION_PATTERNS = {
        "subscribe", "la la school", "ghiền mì gõ", "thank you for watching",
        "thanks for watching", "please subscribe", "don't forget to",
        "like and subscribe", "hit the bell", "see you next time",
        "cảm ơn các bạn", "nhớ đăng ký", "nhấn chuông", "hẹn gặp lại"
    }
    
    def detect(self, text: str) -> List[str]:
        """
        Detect keywords in text with smart context awareness.
        """
        if not text or not self.keywords:
            return []
        
        text_lower = text.lower()
        
        # Bỏ qua hallucination của Whisper
        for hallucination in self.HALLUCINATION_PATTERNS:
            if hallucination in text_lower:
                print(f"[DETECTOR] Ignored hallucination: '{text[:60]}...'")
                return []
        
        # Bỏ qua nếu text chứa các cụm từ quảng cáo
        for ignored in self.IGNORED_PHRASES:
            if ignored in text_lower:
                print(f"[DETECTOR] Ignored ad/promo text: '{text[:50]}...'")
                return []
        
        # Bỏ qua câu quá dài (> 12 từ) - thường là hallucination hoặc nội dung video
        word_count = len(text.split())
        if word_count > 12:
            print(f"[DETECTOR] Ignored long text ({word_count} words): '{text[:50]}...'")
            return []
        
        detected = []
        for keyword in self.keywords:
            if self._smart_match(text, keyword):
                detected.append(keyword)
        
        return detected
    
    def update_keywords(self, keywords: List[str]):
        """Update the list of keywords."""
        self.keywords = keywords
        self._normalized_keywords = [self._normalize(k) for k in keywords]
    
    def add_keyword(self, keyword: str):
        """Add a keyword to the list."""
        if keyword not in self.keywords:
            self.keywords.append(keyword)
            self._normalized_keywords.append(self._normalize(keyword))
    
    def remove_keyword(self, keyword: str):
        """Remove a keyword from the list."""
        if keyword in self.keywords:
            idx = self.keywords.index(keyword)
            self.keywords.pop(idx)
            self._normalized_keywords.pop(idx)
    
    def set_sensitivity(self, sensitivity: float):
        """Set the matching sensitivity."""
        self.sensitivity = max(0.0, min(1.0, sensitivity))
