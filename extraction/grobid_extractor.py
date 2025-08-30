#!/usr/bin/env python3
"""
Grobid-like Article Text Extractor using VLLM

This module provides functionality to extract structured article text from PDFs
similar to how Grobid processes academic papers, using VLLM for intelligent
text extraction and structure recognition.
"""

import os
import json
import requests
from typing import List, Dict, Any, Optional
import fitz  # PyMuPDF
import argparse
import re
from dataclasses import dataclass
from enum import Enum


class SectionType(Enum):
    """Types of document sections that can be identified."""
    TITLE = "title"
    ABSTRACT = "abstract"
    INTRODUCTION = "introduction"
    METHODS = "methods"
    RESULTS = "results"
    DISCUSSION = "discussion"
    CONCLUSION = "conclusion"
    REFERENCES = "references"
    BODY_TEXT = "body_text"
    UNKNOWN = "unknown"


@dataclass
class ExtractedSection:
    """Represents an extracted section from the document."""
    section_type: SectionType
    content: str
    confidence: float
    page_number: int


@dataclass
class ArticleMetadata:
    """Metadata extracted from the article."""
    title: Optional[str] = None
    authors: List[str] = None
    abstract: Optional[str] = None
    keywords: List[str] = None
    journal: Optional[str] = None
    year: Optional[int] = None
    doi: Optional[str] = None
    references: List[str] = None
    
    def __post_init__(self):
        if self.authors is None:
            self.authors = []
        if self.keywords is None:
            self.keywords = []
        if self.references is None:
            self.references = []


class GrobidExtractor:
    """
    Grobid-like text extractor using VLLM.
    
    This class provides methods to extract structured text from academic papers
    similar to how Grobid processes documents, but using VLLM for intelligent
    understanding and structure recognition.
    """
    
    def __init__(self, service_url: str, api_key: str, timeout: int = 300):
        """
        Initialize the extractor.
        
        Args:
            service_url: URL of the VLLM service
            api_key: API key for authentication
            timeout: Request timeout in seconds (default: 300)
        """
        self.service_url = service_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def extract_article_text(self, pdf_path: str, 
                           extract_metadata: bool = True,
                           extract_references: bool = True,
                           max_pages: Optional[int] = None,
                           show_progress: bool = True) -> Dict[str, Any]:
        """
        Extract structured article text from a PDF.
        
        Args:
            pdf_path: Path to the PDF file
            extract_metadata: Whether to extract article metadata
            extract_references: Whether to extract references
            max_pages: Maximum number of pages to process (None for all)
            
        Returns:
            Dictionary containing extracted text, sections, and metadata
        """
        pdf_processor = PDFProcessor(pdf_path)
        
        try:
            # Get page count
            total_pages = pdf_processor.get_page_count()
            if max_pages:
                total_pages = min(total_pages, max_pages)
            
            if show_progress:
                print(f"📄 Processing {total_pages} pages...")
            
            # Extract text from all pages
            all_text = ""
            page_texts = []
            
            for page_num in range(total_pages):
                if show_progress:
                    print(f"   📖 Extracting text from page {page_num + 1}/{total_pages}")
                
                page_text = pdf_processor.extract_text(page_num)
                page_texts.append(page_text)
                all_text += f"\n--- PAGE {page_num + 1} ---\n{page_text}\n"
            
            # Extract metadata if requested
            metadata = None
            if extract_metadata:
                if show_progress:
                    print("🔍 Extracting metadata...")
                metadata = self._extract_metadata(all_text)
            
            # Identify document sections
            if show_progress:
                print("📑 Identifying document sections...")
            sections = self._identify_sections(all_text, page_texts, show_progress)
            
            # Extract references if requested
            references = []
            if extract_references:
                if show_progress:
                    print("📚 Extracting references...")
                references = self._extract_references(all_text)
                if metadata:
                    metadata.references = references
            
            # Create structured output
            result = {
                "success": True,
                "total_pages": total_pages,
                "sections": [self._section_to_dict(section) for section in sections],
                "full_text": all_text,
                "metadata": self._metadata_to_dict(metadata) if metadata else None,
                "references": references
            }
            
            return result
            
        except Exception as e:
            return {"error": f"Failed to extract article text: {str(e)}"}
        finally:
            pdf_processor.close()
    
    def _extract_metadata(self, text: str) -> ArticleMetadata:
        """
        Extract article metadata using VLLM.
        
        Args:
            text: Full document text
            
        Returns:
            ArticleMetadata object
        """
        # Use first few pages for metadata extraction
        first_pages = text[:15000]  # Increased to ~15k characters for better metadata extraction
        
        messages = [
            {
                "role": "system",
                "content": """You are an expert at extracting academic paper metadata. 
                Analyze the provided text and extract the following information in JSON format:
                {
                    "title": "Paper title",
                    "authors": ["Author 1", "Author 2"],
                    "abstract": "Abstract text",
                    "keywords": ["keyword1", "keyword2"],
                    "journal": "Journal name",
                    "year": 2024,
                    "doi": "DOI if available"
                }
                
                If any field is not found, use null. Be precise and accurate."""
            },
            {
                "role": "user",
                "content": f"Please extract metadata from this academic paper:\n\n{first_pages}"
            }
        ]
        
        try:
            response = self._call_vllm(messages, max_tokens=1000, temperature=0.1)
            content = response['choices'][0]['message']['content']
            
            # Try to parse JSON from response
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                metadata_dict = json.loads(json_match.group())
                return ArticleMetadata(**metadata_dict)
            
            # Fallback: try to extract manually
            return self._extract_metadata_manual(first_pages)
            
        except Exception as e:
            print(f"Error extracting metadata: {e}")
            return self._extract_metadata_manual(first_pages)
    
    def _extract_metadata_manual(self, text: str) -> ArticleMetadata:
        """Fallback manual metadata extraction."""
        metadata = ArticleMetadata()
        
        # Extract title (usually first line or after "Title:")
        title_match = re.search(r'(?:Title:?\s*)?([A-Z][^.!?]*[.!?])', text[:2000])
        if title_match:
            metadata.title = title_match.group(1).strip()
        
        # Extract year
        year_match = re.search(r'\b(19|20)\d{2}\b', text)
        if year_match:
            metadata.year = int(year_match.group())
        
        # Extract DOI
        doi_match = re.search(r'10\.\d{4,}/[-._;()/:\w]+', text)
        if doi_match:
            metadata.doi = doi_match.group()
        
        return metadata
    
    def _identify_sections(self, text: str, page_texts: List[str], show_progress: bool = True) -> List[ExtractedSection]:
        """
        Identify document sections using VLLM.
        
        Args:
            text: Full document text
            page_texts: List of text from each page
            
        Returns:
            List of ExtractedSection objects
        """
        sections = []
        
        # Process text in chunks to avoid token limits
        chunk_size = 12000  # Increased chunk size for better processing
        chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
        
        if show_progress:
            print(f"   📝 Processing {len(chunks)} text chunks...")
        
        for chunk_idx, chunk in enumerate(chunks):
            if show_progress:
                print(f"      📄 Analyzing chunk {chunk_idx + 1}/{len(chunks)}")
            messages = [
                {
                    "role": "system",
                    "content": """You are an expert at identifying academic paper sections. 
                    Analyze the provided text and identify different sections. Return a JSON array of sections:
                    [
                        {
                            "section_type": "title|abstract|introduction|methods|results|discussion|conclusion|references|body_text",
                            "content": "section content",
                            "confidence": 0.95,
                            "page_number": 1
                        }
                    ]
                    
                    Section types:
                    - title: Paper title
                    - abstract: Abstract section
                    - introduction: Introduction section
                    - methods: Methods/Methodology section
                    - results: Results section
                    - discussion: Discussion section
                    - conclusion: Conclusion section
                    - references: References/Bibliography
                    - body_text: General body text
                    
                    Be accurate and provide high confidence scores."""
                },
                {
                    "role": "user",
                    "content": f"Identify sections in this text chunk:\n\n{chunk}"
                }
            ]
            
            try:
                response = self._call_vllm(messages, max_tokens=2000, temperature=0.1)
                content = response['choices'][0]['message']['content']
                
                # Try to parse JSON from response
                json_match = re.search(r'\[.*\]', content, re.DOTALL)
                if json_match:
                    sections_data = json.loads(json_match.group())
                    for section_data in sections_data:
                        section = ExtractedSection(
                            section_type=SectionType(section_data.get('section_type', 'unknown')),
                            content=section_data.get('content', ''),
                            confidence=section_data.get('confidence', 0.5),
                            page_number=section_data.get('page_number', 1)
                        )
                        sections.append(section)
                
            except Exception as e:
                print(f"Error identifying sections in chunk {chunk_idx}: {e}")
        
        return sections
    
    def _extract_references(self, text: str) -> List[str]:
        """
        Extract references from the document.
        
        Args:
            text: Full document text
            
        Returns:
            List of reference strings
        """
        # Look for reference section
        ref_patterns = [
            r'References?\s*\n(.*?)(?=\n[A-Z]|$)',
            r'Bibliography\s*\n(.*?)(?=\n[A-Z]|$)',
            r'References?\s*\n(.*)',
        ]
        
        references_text = ""
        for pattern in ref_patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                references_text = match.group(1)
                break
        
        if not references_text:
            return []
        
        # Use VLLM to parse references
        messages = [
            {
                "role": "system",
                "content": """You are an expert at parsing academic references. 
                Extract individual references from the provided text and return them as a JSON array of strings.
                Each reference should be a complete citation."""
            },
            {
                "role": "user",
                "content": f"Parse these references:\n\n{references_text}"
            }
        ]
        
        try:
            response = self._call_vllm(messages, max_tokens=1500, temperature=0.1)
            content = response['choices'][0]['message']['content']
            
            # Try to parse JSON from response
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            
            # Fallback: simple line-based parsing
            return [ref.strip() for ref in references_text.split('\n') if ref.strip()]
            
        except Exception as e:
            print(f"Error extracting references: {e}")
            return [ref.strip() for ref in references_text.split('\n') if ref.strip()]
    
    def _call_vllm(self, messages: List[Dict[str, Any]], 
                   max_tokens: int = 2048, 
                   temperature: float = 0.7) -> Dict[str, Any]:
        """
        Make a call to the VLLM service.
        
        Args:
            messages: List of message dictionaries
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            API response dictionary
        """
        payload = {
            "model": "Qwen/Qwen2.5-VL-7B-Instruct",
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False
        }
        
        response = requests.post(
            f"{self.service_url}/v1/chat/completions",
            headers=self.headers,
            json=payload,
            timeout=self.timeout
        )
        
        response.raise_for_status()
        return response.json()
    
    def _section_to_dict(self, section: ExtractedSection) -> Dict[str, Any]:
        """Convert ExtractedSection to dictionary."""
        return {
            "section_type": section.section_type.value,
            "content": section.content,
            "confidence": section.confidence,
            "page_number": section.page_number
        }
    
    def _metadata_to_dict(self, metadata: ArticleMetadata) -> Dict[str, Any]:
        """Convert ArticleMetadata to dictionary."""
        return {
            "title": metadata.title,
            "authors": metadata.authors,
            "abstract": metadata.abstract,
            "keywords": metadata.keywords,
            "journal": metadata.journal,
            "year": metadata.year,
            "doi": metadata.doi,
            "references": metadata.references
        }


class PDFProcessor:
    """Handles PDF processing and text extraction."""
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.doc = fitz.open(pdf_path)
        
    def extract_text(self, page_num: int) -> str:
        """Extract text from a specific page of the PDF."""
        if page_num >= len(self.doc):
            raise ValueError(f"Page {page_num} does not exist. PDF has {len(self.doc)} pages.")
            
        page = self.doc[page_num]
        return page.get_text()
    
    def get_page_count(self) -> int:
        """Get the total number of pages in the PDF."""
        return len(self.doc)
    
    def close(self):
        """Close the PDF document."""
        self.doc.close()


def main():
    """Main function for command-line usage."""
    parser = argparse.ArgumentParser(description="Grobid-like article text extraction using VLLM")
    parser.add_argument("pdf_path", help="Path to the PDF file")
    parser.add_argument("--service-url", required=True, help="URL of the VLLM service")
    parser.add_argument("--api-key", required=True, help="API key for the service")
    parser.add_argument("--output", help="Output JSON file path")
    parser.add_argument("--max-pages", type=int, help="Maximum number of pages to process")
    parser.add_argument("--no-metadata", action="store_true", help="Skip metadata extraction")
    parser.add_argument("--no-references", action="store_true", help="Skip reference extraction")
    parser.add_argument("--timeout", type=int, default=300, help="Request timeout in seconds (default: 300)")
    parser.add_argument("--no-progress", action="store_true", help="Hide progress indicators")
    
    args = parser.parse_args()
    
    # Check if PDF exists
    if not os.path.exists(args.pdf_path):
        print(f"Error: PDF file '{args.pdf_path}' not found.")
        return
    
    # Initialize extractor
    extractor = GrobidExtractor(args.service_url, args.api_key, timeout=args.timeout)
    
    # Extract article text
    result = extractor.extract_article_text(
        pdf_path=args.pdf_path,
        extract_metadata=not args.no_metadata,
        extract_references=not args.no_references,
        max_pages=args.max_pages,
        show_progress=not args.no_progress
    )
    
    # Output results
    if "error" in result:
        print(f"Error: {result['error']}")
        return
    
    # Save to file if specified
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"Results saved to {args.output}")
    else:
        # Print summary
        print(f"=== Extraction Results ===")
        print(f"Total pages: {result['total_pages']}")
        print(f"Sections found: {len(result['sections'])}")
        
        if result['metadata']:
            print(f"Title: {result['metadata'].get('title', 'N/A')}")
            print(f"Authors: {', '.join(result['metadata'].get('authors', []))}")
            print(f"Year: {result['metadata'].get('year', 'N/A')}")
        
        print(f"References: {len(result['references'])}")
        print(f"Total text length: {len(result['full_text'])} characters")


if __name__ == "__main__":
    main()
