#!/usr/bin/env python3
"""
Example script demonstrating Grobid-like text extraction using VLLM.

This script shows how to use the GrobidExtractor class to extract structured
article text from academic PDFs, similar to how Grobid processes documents.
"""

import os
import json
import time
from grobid_extractor import GrobidExtractor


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
    """Example usage of the GrobidExtractor."""
    
    # Configuration
    SERVICE_URL = "https://lfoppiano--qwen-2-5-vl-7b-instruct-qa-vllm-serve.modal.run"  # Replace with your service URL
    API_KEY = "1j9fj9fj29fj329jf392"  # Replace with your API key
    PDF_PATH = "/Users/lfoppiano/Downloads/2502.19587v1.pdf"  # Replace with your PDF path
    
    # Check if PDF exists
    if not os.path.exists(PDF_PATH):
        print(f"Error: PDF file '{PDF_PATH}' not found.")
        print("Please provide a valid PDF file path.")
        return
    
    # Initialize the extractor
    print("Initializing Grobid-like extractor...")
    extractor = GrobidExtractor(SERVICE_URL, API_KEY, timeout=300)  # 5 minute timeout
    
    # Extract article text with all features enabled
    print(f"🚀 Starting Grobid-like extraction from '{PDF_PATH}'...")
    print("="*60)
    
    result = extractor.extract_article_text(
        pdf_path=PDF_PATH,
        extract_metadata=True,
        extract_references=True,
        max_pages=None,  # Process all pages
        show_progress=True  # Show detailed progress
    )
    
    # Check for errors
    if "error" in result:
        print(f"❌ Error during extraction: {result['error']}")
        return
    
    print("✅ Extraction completed successfully!")
    print("="*60)
    
    # Display results
    print("\n" + "="*60)
    print("GROBID-LIKE EXTRACTION RESULTS")
    print("="*60)
    
    print(f"\n📄 Document Information:")
    print(f"   Total pages: {result['total_pages']}")
    print(f"   Total text length: {len(result['full_text']):,} characters")
    
    # Display metadata if available
    if result['metadata']:
        metadata = result['metadata']
        print(f"\n📋 Article Metadata:")
        print(f"   Title: {metadata.get('title', 'N/A')}")
        print(f"   Authors: {', '.join(metadata.get('authors', []))}")
        print(f"   Year: {metadata.get('year', 'N/A')}")
        print(f"   Journal: {metadata.get('journal', 'N/A')}")
        print(f"   DOI: {metadata.get('doi', 'N/A')}")
        
        if metadata.get('abstract'):
            abstract = metadata['abstract'][:200] + "..." if len(metadata['abstract']) > 200 else metadata['abstract']
            print(f"   Abstract: {abstract}")
        
        if metadata.get('keywords'):
            print(f"   Keywords: {', '.join(metadata['keywords'])}")
    
    # Display sections
    if result['sections']:
        print(f"\n📑 Document Sections ({len(result['sections'])} found):")
        for i, section in enumerate(result['sections'], 1):
            section_type = section['section_type'].upper()
            confidence = section['confidence']
            page_num = section['page_number']
            content_preview = section['content'][:100] + "..." if len(section['content']) > 100 else section['content']
            
            print(f"   {i:2d}. {section_type} (Page {page_num}, Confidence: {confidence:.2f})")
            print(f"       {content_preview}")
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
    output_file = "extraction_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Results saved to '{output_file}'")
    
    # Show usage statistics
    print(f"\n📊 Extraction Statistics:")
    print(f"   Sections identified: {len(result['sections'])}")
    print(f"   References extracted: {len(result['references'])}")
    print(f"   Metadata fields: {len([k for k, v in result.get('metadata', {}).items() if v]) if result.get('metadata') else 0}")
    
    print(f"\n✅ Extraction completed successfully!")


def extract_specific_sections():
    """Example of extracting specific sections only."""
    
    SERVICE_URL = "https://your-modal-app.modal.run"
    API_KEY = "your-api-key-here"
    PDF_PATH = "sample_paper.pdf"
    
    extractor = GrobidExtractor(SERVICE_URL, API_KEY)
    
    # Extract only metadata and references (skip section identification)
    print("Extracting metadata and references only...")
    result = extractor.extract_article_text(
        pdf_path=PDF_PATH,
        extract_metadata=True,
        extract_references=True,
        max_pages=5  # Limit to first 5 pages
    )
    
    if "error" not in result:
        print(f"Title: {result['metadata'].get('title', 'N/A')}")
        print(f"References found: {len(result['references'])}")


def compare_with_grobid():
    """Example showing how this compares to Grobid functionality."""
    
    print("""
GROBID-LIKE EXTRACTOR vs GROBID COMPARISON:

Similarities:
✅ Structured text extraction
✅ Metadata extraction (title, authors, abstract, etc.)
✅ Section identification (introduction, methods, results, etc.)
✅ Reference extraction
✅ Academic paper focus

Differences:
🔄 Uses VLLM instead of CRF models
🔄 No layout analysis (text-only)
🔄 No TEI XML output
🔄 No citation parsing
🔄 No figure/table extraction

This extractor provides similar functionality to Grobid's text extraction
but uses modern language models for better understanding of document structure.
    """)

def show_llm_usage_info():
    """Show information about how the LLM is used during extraction."""
    
    print("""
🤖 LLM USAGE DURING EXTRACTION:

The VLLM (Qwen2.5-VL-7B-Instruct) is used for:

1. 📋 METADATA EXTRACTION:
   - Analyzes first 15k characters of the document
   - Extracts title, authors, abstract, keywords, journal, year, DOI
   - Uses structured JSON output format

2. 📑 SECTION IDENTIFICATION:
   - Processes document in 12k character chunks
   - Identifies sections: title, abstract, introduction, methods, results, discussion, conclusion, references
   - Provides confidence scores for each section

3. 📚 REFERENCE EXTRACTION:
   - Locates reference section in the document
   - Parses individual references using LLM understanding
   - Handles various citation formats

4. 🧠 INTELLIGENT PROCESSING:
   - Uses context understanding to identify document structure
   - Handles various academic paper formats
   - Provides fallback mechanisms for parsing errors

The LLM provides much better understanding than rule-based systems!
    """)


if __name__ == "__main__":
    # Show comparison information
    compare_with_grobid()
    
    # Show LLM usage information
    show_llm_usage_info()
    
    # Run main extraction
    main()
    
    # Example of specific extraction
    # extract_specific_sections()
