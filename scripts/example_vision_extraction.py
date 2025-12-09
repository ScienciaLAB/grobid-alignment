#!/usr/bin/env python3
"""
Example script demonstrating Vision-based Grobid-like text extraction using VLLM.

This script shows how to use the VisionGrobidExtractor class to extract structured
article text from academic PDFs by converting pages to images and using VLLM's
vision capabilities to extract text and structure according to Grobid schema.
"""

import os
import json
import time
from vision_grobid_extractor import VisionGrobidExtractor


def print_progress_bar(iteration, total, prefix='', suffix='', length=50, fill='█'):
    """
    Call in a loop to create terminal progress bar.
    
    Args:
        iteration   - Required  : current iteration (Int)
        total       - Required  : total iterations (Int)
        prefix      - Optional  : prefix string (Str)
        suffix      - Optional  : suffix string (Str)
        length      - Optional  : character length of bar (Int)
        fill        - Optional  : bar fill character (Str)
    """
    percent = ("{0:.1f}").format(100 * (iteration / float(total)))
    filled_length = int(length * iteration // total)
    bar = fill * filled_length + '-' * (length - filled_length)
    print(f'\r{prefix} |{bar}| {percent}% {suffix}', end='')
    if iteration == total:
        print()


def main():
    """Example usage of the VisionGrobidExtractor."""
    
    # Configuration
    SERVICE_URL = "https://lfoppiano--qwen-2-5-vl-7b-instruct-qa-vllm-serve.modal.run"
    API_KEY = "1j9fj9fj29fj329jf392"
    PDF_PATH = "/Users/lfoppiano/Downloads/2502.19587v1.pdf"
    
    # Check if PDF exists
    if not os.path.exists(PDF_PATH):
        print(f"❌ Error: PDF file '{PDF_PATH}' not found.")
        print("Please provide a valid PDF file path.")
        return
    
    # Initialize extractor
    print("🚀 Initializing Vision-based Grobid-like extractor...")
    extractor = VisionGrobidExtractor(SERVICE_URL, API_KEY, timeout=300)
    
    # Extract article text with vision analysis
    print(f"🖼️  Starting Vision-based extraction from '{PDF_PATH}'...")
    print("="*70)
    
    start_time = time.time()
    
    result = extractor.extract_article_text(
        pdf_path=PDF_PATH,
        extract_metadata=True,
        extract_references=True,
        max_pages=None,  # Process all pages
        show_progress=True,  # Show detailed progress
        dpi=150  # Image resolution
    )
    
    elapsed_time = time.time() - start_time
    
    # Check for errors
    if "error" in result:
        print(f"❌ Error during extraction: {result['error']}")
        return
    
    print(f"✅ Vision-based extraction completed in {elapsed_time:.1f} seconds!")
    print("="*70)
    
    # Display results
    print("\n" + "="*70)
    print("VISION-BASED GROBID-LIKE EXTRACTION RESULTS")
    print("="*70)
    
    print(f"\n📄 Document Information:")
    print(f"   Total pages: {result['total_pages']}")
    print(f"   Total text length: {len(result['full_text']):,} characters")
    print(f"   Extraction method: {result['extraction_method']}")
    print(f"   Processing time: {elapsed_time:.1f} seconds")
    
    # Display metadata if available
    if result['metadata']:
        metadata = result['metadata']
        print(f"\n📋 Article Metadata (Vision-extracted):")
        print(f"   Title: {metadata.get('title', 'N/A')}")
        print(f"   Authors: {', '.join(metadata.get('authors', []))}")
        print(f"   Affiliations: {', '.join(metadata.get('affiliations', []))}")
        print(f"   Year: {metadata.get('year', 'N/A')}")
        print(f"   Journal: {metadata.get('journal', 'N/A')}")
        print(f"   DOI: {metadata.get('doi', 'N/A')}")
        print(f"   Email: {metadata.get('email', 'N/A')}")
        print(f"   Corresponding Author: {metadata.get('corresponding_author', 'N/A')}")
        
        if metadata.get('abstract'):
            abstract = metadata['abstract'][:300] + "..." if len(metadata['abstract']) > 300 else metadata['abstract']
            print(f"   Abstract: {abstract}")
        
        if metadata.get('keywords'):
            print(f"   Keywords: {', '.join(metadata['keywords'])}")
    
    # Display sections
    if result['sections']:
        print(f"\n📑 Document Sections ({len(result['sections'])} found):")
        
        # Group sections by type
        section_types = {}
        for section in result['sections']:
            section_type = section['section_type']
            if section_type not in section_types:
                section_types[section_type] = []
            section_types[section_type].append(section)
        
        for section_type, sections in section_types.items():
            print(f"   📝 {section_type.upper()} ({len(sections)} sections):")
            for i, section in enumerate(sections[:3], 1):  # Show first 3 of each type
                confidence = section['confidence']
                page_num = section['page_number']
                content_preview = section['content'][:100] + "..." if len(section['content']) > 100 else section['content']
                
                print(f"      {i}. Page {page_num} (Confidence: {confidence:.2f})")
                print(f"         {content_preview}")
            
            if len(sections) > 3:
                print(f"         ... and {len(sections) - 3} more {section_type} sections")
            print()
    
    # Display references
    if result['references']:
        print(f"\n📚 References ({len(result['references'])} found):")
        for i, ref in enumerate(result['references'][:5], 1):  # Show first 5 references
            ref_preview = ref[:150] + "..." if len(ref) > 150 else ref
            print(f"   {i:2d}. {ref_preview}")
        
        if len(result['references']) > 5:
            print(f"   ... and {len(result['references']) - 5} more references")
    
    # Save results to JSON file
    output_file = "vision_extraction_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Results saved to '{output_file}'")
    
    # Show usage statistics
    print(f"\n📊 Vision-based Extraction Statistics:")
    print(f"   Sections identified: {len(result['sections'])}")
    print(f"   References extracted: {len(result['references'])}")
    print(f"   Metadata fields: {len([k for k, v in result.get('metadata', {}).items() if v]) if result.get('metadata') else 0}")
    print(f"   Average time per page: {elapsed_time / result['total_pages']:.1f} seconds")
    
    print(f"\n✅ Vision-based extraction completed successfully!")


def compare_extraction_methods():
    """Compare vision-based vs text-based extraction."""
    
    print("""
🔄 VISION-BASED vs TEXT-BASED EXTRACTION COMPARISON:

Vision-Based Extraction (NEW):
✅ Converts PDF pages to high-resolution images
✅ Uses VLLM's vision capabilities for text recognition
✅ Handles complex layouts, tables, figures, equations
✅ Better preservation of formatting and structure
✅ Can extract text from scanned documents
✅ Identifies sections based on visual layout
✅ More accurate metadata extraction from first page

Text-Based Extraction (ORIGINAL):
✅ Direct text extraction from PDF
✅ Faster processing (no image conversion)
✅ Lower bandwidth usage
✅ Works well with text-based PDFs
❌ Cannot handle scanned documents
❌ May lose formatting information
❌ Limited layout understanding

The vision-based approach provides much better accuracy and can handle
complex academic papers with tables, figures, and mathematical equations!
    """)


def show_vision_capabilities():
    """Show what the vision-based extractor can do."""
    
    print("""
🤖 VISION-BASED EXTRACTION CAPABILITIES:

The VisionGrobidExtractor uses VLLM's vision capabilities to:

1. 🖼️ IMAGE PROCESSING:
   - Converts PDF pages to high-resolution images (150 DPI default)
   - Handles various page sizes and orientations
   - Preserves visual layout and formatting

2. 📋 METADATA EXTRACTION:
   - Analyzes first page image for title, authors, affiliations
   - Identifies journal information, publication year, DOI
   - Extracts abstract and keywords from visual layout

3. 📑 SECTION IDENTIFICATION:
   - Uses visual cues to identify document sections
   - Handles multi-column layouts
   - Recognizes headers, footers, and page numbers
   - Identifies figures, tables, and equations

4. 📚 REFERENCE EXTRACTION:
   - Locates reference sections visually
   - Parses individual references with high accuracy
   - Handles various citation formats

5. 🧠 INTELLIGENT PROCESSING:
   - Context-aware text extraction
   - Mathematical equation recognition
   - Table structure preservation
   - Figure caption extraction

This approach provides Grobid-like functionality with modern AI vision capabilities!
    """)


if __name__ == "__main__":
    # Show comparison information
    compare_extraction_methods()
    
    # Show vision capabilities
    show_vision_capabilities()
    
    # Run main extraction
    main()
