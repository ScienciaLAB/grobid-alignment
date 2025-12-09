#!/usr/bin/env python3
"""
Vision-based Grobid-like Article Text Extractor using VLLM

This module provides functionality to extract structured article text from PDFs
by converting pages to images and using VLLM's vision capabilities to extract
text and structure according to Grobid schema.
"""

import os
import base64
import json
import requests
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import fitz  # PyMuPDF
from PIL import Image
import io
import argparse
import re
from dataclasses import dataclass
from enum import Enum
import time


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
    AUTHOR_INFO = "author_info"
    AFFILIATION = "affiliation"
    KEYWORDS = "keywords"
    UNKNOWN = "unknown"


@dataclass
class ExtractedSection:
    """Represents an extracted section from the document."""
    section_type: SectionType
    content: str
    confidence: float
    page_number: int
    bounding_box: Optional[Tuple[float, float, float, float]] = None


@dataclass
class ArticleMetadata:
    """Metadata extracted from the article."""
    title: Optional[str] = None
    authors: List[str] = None
    affiliations: List[str] = None
    abstract: Optional[str] = None
    keywords: List[str] = None
    journal: Optional[str] = None
    year: Optional[int] = None
    doi: Optional[str] = None
    references: List[str] = None
    email: Optional[str] = None
    corresponding_author: Optional[str] = None
    
    def __post_init__(self):
        if self.authors is None:
            self.authors = []
        if self.affiliations is None:
            self.affiliations = []
        if self.keywords is None:
            self.keywords = []
        if self.references is None:
            self.references = []


class VisionGrobidExtractor:
    """
    Vision-based Grobid-like text extractor using VLLM.
    
    This class converts PDF pages to images and uses VLLM's vision capabilities
    to extract structured text according to Grobid schema.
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
                           show_progress: bool = True,
                           dpi: int = 150) -> Dict[str, Any]:
        """
        Extract structured article text from a PDF using vision analysis.
        
        Args:
            pdf_path: Path to the PDF file
            extract_metadata: Whether to extract article metadata
            extract_references: Whether to extract references
            max_pages: Maximum number of pages to process (None for all)
            show_progress: Whether to show progress indicators
            dpi: Resolution for page images
            
        Returns:
            Dictionary containing extracted text, sections, and metadata
        """
        pdf_processor = VisionPDFProcessor(pdf_path)
        
        try:
            # Get page count
            total_pages = pdf_processor.get_page_count()
            if max_pages:
                total_pages = min(total_pages, max_pages)
            
            if show_progress:
                print(f"📄 Processing {total_pages} pages with vision analysis...")
            
            # Process each page with vision
            all_sections = []
            all_text = ""
            page_images = []
            
            for page_num in range(total_pages):
                if show_progress:
                    print(f"   🖼️  Converting page {page_num + 1}/{total_pages} to image...")
                
                # Convert page to image
                page_image = pdf_processor.extract_page_as_image(page_num, dpi)
                page_images.append(page_image)
                
                if show_progress:
                    print(f"   🤖 Analyzing page {page_num + 1} with VLLM vision...")
                
                # Analyze page with VLLM vision
                page_sections = self._analyze_page_with_vision(page_image, page_num, show_progress)
                all_sections.extend(page_sections)
                
                # Combine text from sections
                page_text = "\n".join([section.content for section in page_sections])
                all_text += f"\n--- PAGE {page_num + 1} ---\n{page_text}\n"
            
            # Extract metadata if requested
            metadata = None
            if extract_metadata:
                if show_progress:
                    print("🔍 Extracting metadata from first page...")
                metadata = self._extract_metadata_from_vision(page_images[0] if page_images else None, all_text)
            
            # Extract references if requested
            references = []
            if extract_references:
                if show_progress:
                    print("📚 Extracting references from document...")
                references = self._extract_references_from_vision(page_images, all_text)
                if metadata:
                    metadata.references = references
            
            # Create structured output
            result = {
                "success": True,
                "total_pages": total_pages,
                "sections": [self._section_to_dict(section) for section in all_sections],
                "full_text": all_text,
                "metadata": self._metadata_to_dict(metadata) if metadata else None,
                "references": references,
                "extraction_method": "vision_based"
            }
            
            return result
            
        except Exception as e:
            return {"error": f"Failed to extract article text: {str(e)}"}
        finally:
            pdf_processor.close()
    
    def _analyze_page_with_vision(self, page_image: Dict[str, Any], page_num: int, show_progress: bool = True) -> List[ExtractedSection]:
        """
        Analyze a page using VLLM vision capabilities.
        
        Args:
            page_image: Page image data
            page_num: Page number
            show_progress: Whether to show progress
            
        Returns:
            List of ExtractedSection objects
        """
        messages = [
            {
                "role": "system",
                "content": """You are an expert at analyzing academic papers using computer vision. 
                Your task is to extract structured text from this document page according to Grobid schema.
                
                Analyze the page image and identify different sections. Return a JSON array of sections:
                [
                    {
                        "section_type": "title|abstract|introduction|methods|results|discussion|conclusion|references|body_text|author_info|affiliation|keywords",
                        "content": "extracted text content",
                        "confidence": 0.95,
                        "page_number": 1
                    }
                ]
                
                Section types and guidelines:
                - title: Paper title (usually largest text at top)
                - author_info: Author names and affiliations
                - abstract: Abstract section (often labeled "Abstract")
                - introduction: Introduction section
                - methods: Methods/Methodology section
                - results: Results section
                - discussion: Discussion section
                - conclusion: Conclusion section
                - references: References/Bibliography
                - keywords: Keywords or key terms
                - body_text: General body text
                
                Important:
                - Extract text exactly as it appears
                - Maintain proper formatting and structure
                - Identify sections based on visual layout and content
                - Provide high confidence scores for clear sections
                - Handle multi-column layouts properly
                - Preserve mathematical equations and special characters
                
                Be accurate and provide high confidence scores."""
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"Please analyze this academic paper page (page {page_num + 1}) and extract structured text according to Grobid schema. Identify all sections and extract their content accurately."
                    },
                    page_image
                ]
            }
        ]
        
        try:
            response = self._call_vllm(messages, max_tokens=3000, temperature=0.1)
            content = response['choices'][0]['message']['content']
            
            # Try to parse JSON from response
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                sections_data = json.loads(json_match.group())
                sections = []
                
                for section_data in sections_data:
                    section = ExtractedSection(
                        section_type=SectionType(section_data.get('section_type', 'unknown')),
                        content=section_data.get('content', ''),
                        confidence=section_data.get('confidence', 0.5),
                        page_number=page_num + 1
                    )
                    sections.append(section)
                
                if show_progress:
                    print(f"      ✅ Found {len(sections)} sections on page {page_num + 1}")
                
                return sections
            
        except Exception as e:
            if show_progress:
                print(f"      ⚠️  Error analyzing page {page_num + 1}: {e}")
        
        # Fallback: return basic text extraction
        return [ExtractedSection(
            section_type=SectionType.BODY_TEXT,
            content="Text extraction failed",
            confidence=0.1,
            page_number=page_num + 1
        )]
    
    def _extract_metadata_from_vision(self, first_page_image: Optional[Dict[str, Any]], text: str) -> ArticleMetadata:
        """
        Extract metadata using vision analysis of the first page.
        
        Args:
            first_page_image: Image of the first page
            text: Extracted text
            
        Returns:
            ArticleMetadata object
        """
        if not first_page_image:
            return self._extract_metadata_fallback(text)
        
        messages = [
            {
                "role": "system",
                "content": """You are an expert at extracting academic paper metadata from document images. 
                Analyze the provided page image and extract the following information in JSON format:
                {
                    "title": "Paper title",
                    "authors": ["Author 1", "Author 2"],
                    "affiliations": ["Affiliation 1", "Affiliation 2"],
                    "abstract": "Abstract text",
                    "keywords": ["keyword1", "keyword2"],
                    "journal": "Journal name",
                    "year": 2024,
                    "doi": "DOI if available",
                    "email": "corresponding author email",
                    "corresponding_author": "Name of corresponding author"
                }
                
                Focus on:
                - Title: Usually the largest text at the top
                - Authors: Names listed below title
                - Abstract: Often labeled "Abstract" or "Summary"
                - Keywords: Often labeled "Keywords" or "Key words"
                - Journal: Usually in header/footer or near title
                - Year: Publication year
                - DOI: Digital Object Identifier
                
                If any field is not found, use null. Be precise and accurate."""
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Please extract metadata from this academic paper page."
                    },
                    first_page_image
                ]
            }
        ]
        
        try:
            response = self._call_vllm(messages, max_tokens=1500, temperature=0.1)
            content = response['choices'][0]['message']['content']
            
            # Try to parse JSON from response
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                metadata_dict = json.loads(json_match.group())
                return ArticleMetadata(**metadata_dict)
            
        except Exception as e:
            print(f"Error extracting metadata from vision: {e}")
        
        return self._extract_metadata_fallback(text)
    
    def _extract_metadata_fallback(self, text: str) -> ArticleMetadata:
        """Fallback metadata extraction from text."""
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
    
    def _extract_references_from_vision(self, page_images: List[Dict[str, Any]], text: str) -> List[str]:
        """
        Extract references using vision analysis.
        
        Args:
            page_images: List of page images
            text: Extracted text
            
        Returns:
            List of reference strings
        """
        # Look for reference section in text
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
            "page_number": section.page_number,
            "bounding_box": section.bounding_box
        }
    
    def _metadata_to_dict(self, metadata: ArticleMetadata) -> Dict[str, Any]:
        """Convert ArticleMetadata to dictionary."""
        return {
            "title": metadata.title,
            "authors": metadata.authors,
            "affiliations": metadata.affiliations,
            "abstract": metadata.abstract,
            "keywords": metadata.keywords,
            "journal": metadata.journal,
            "year": metadata.year,
            "doi": metadata.doi,
            "references": metadata.references,
            "email": metadata.email,
            "corresponding_author": metadata.corresponding_author
        }


class VisionPDFProcessor:
    """Handles PDF processing and image extraction for vision analysis."""
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.doc = fitz.open(pdf_path)
        
    def extract_page_as_image(self, page_num: int, dpi: int = 150) -> Dict[str, Any]:
        """
        Extract a PDF page as an image for vision analysis.
        
        Args:
            page_num: Page number to extract (0-indexed)
            dpi: Resolution for the image extraction
            
        Returns:
            Dictionary with base64 encoded image data
        """
        if page_num >= len(self.doc):
            raise ValueError(f"Page {page_num} does not exist. PDF has {len(self.doc)} pages.")
            
        page = self.doc[page_num]
        
        # Create a transformation matrix for the desired DPI
        mat = fitz.Matrix(dpi/72, dpi/72)
        
        # Render page to pixmap
        pix = page.get_pixmap(matrix=mat)
        
        # Convert to PIL Image
        img_data = pix.tobytes("png")
        pil_image = Image.open(io.BytesIO(img_data))
        
        # Convert to base64
        img_buffer = io.BytesIO()
        pil_image.save(img_buffer, format='PNG')
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode('utf-8')
        
        return {
            "type": "image_url",
            "image_url": {
                "url": f"data:image/png;base64,{img_base64}"
            }
        }
    
    def get_page_count(self) -> int:
        """Get the total number of pages in the PDF."""
        return len(self.doc)
    
    def close(self):
        """Close the PDF document."""
        self.doc.close()


def main():
    """Main function for command-line usage."""
    parser = argparse.ArgumentParser(description="Vision-based Grobid-like article text extraction using VLLM")
    parser.add_argument("pdf_path", help="Path to the PDF file")
    parser.add_argument("--service-url", required=True, help="URL of the VLLM service")
    parser.add_argument("--api-key", required=True, help="API key for the service")
    parser.add_argument("--output", help="Output JSON file path")
    parser.add_argument("--max-pages", type=int, help="Maximum number of pages to process")
    parser.add_argument("--no-metadata", action="store_true", help="Skip metadata extraction")
    parser.add_argument("--no-references", action="store_true", help="Skip reference extraction")
    parser.add_argument("--timeout", type=int, default=300, help="Request timeout in seconds (default: 300)")
    parser.add_argument("--no-progress", action="store_true", help="Hide progress indicators")
    parser.add_argument("--dpi", type=int, default=150, help="Image resolution DPI (default: 150)")
    
    args = parser.parse_args()
    
    # Check if PDF exists
    if not os.path.exists(args.pdf_path):
        print(f"Error: PDF file '{args.pdf_path}' not found.")
        return
    
    # Initialize extractor
    extractor = VisionGrobidExtractor(args.service_url, args.api_key, timeout=args.timeout)
    
    # Extract article text
    result = extractor.extract_article_text(
        pdf_path=args.pdf_path,
        extract_metadata=not args.no_metadata,
        extract_references=not args.no_references,
        max_pages=args.max_pages,
        show_progress=not args.no_progress,
        dpi=args.dpi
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
        print(f"=== Vision-based Extraction Results ===")
        print(f"Total pages: {result['total_pages']}")
        print(f"Sections found: {len(result['sections'])}")
        print(f"Extraction method: {result['extraction_method']}")
        
        if result['metadata']:
            print(f"Title: {result['metadata'].get('title', 'N/A')}")
            print(f"Authors: {', '.join(result['metadata'].get('authors', []))}")
            print(f"Year: {result['metadata'].get('year', 'N/A')}")
        
        print(f"References: {len(result['references'])}")
        print(f"Total text length: {len(result['full_text'])} characters")


if __name__ == "__main__":
    main()
