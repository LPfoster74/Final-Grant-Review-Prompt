#!/usr/bin/env python3
"""Final Grant Review Prompt -> CLI tool

Usage:
  python final_grant_review.py --sf424 SF424.docx --sf424a SF424A.docx --narrative narrative.docx --output report.docx

This script extracts text from provided files, builds a Word report template following the prompt's output structure,
and (optionally) calls an LLM via the OpenAI API to produce a filled analysis when `--auto` is used and API key is provided.
"""
import argparse
import os
import zipfile
from xml.etree import ElementTree as ET
from docx import Document

def extract_docx_text(path: str) -> str:
    """Extract plain text from a .docx file by reading word/document.xml"""
    with zipfile.ZipFile(path) as z:
        xml = z.read('word/document.xml')
    root = ET.fromstring(xml)
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    texts = [t.text for t in root.findall('.//w:t', ns) if t.text]
    return '\n'.join(texts)

def extract_text(path: str) -> str:
    """Dispatch to supported extractors. Currently supports .docx and plain text."""
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    ext = os.path.splitext(path)[1].lower()
    if ext == '.docx':
        return extract_docx_text(path)
    elif ext in ('.txt', '.md'):
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    else:
        raise ValueError(f'Unsupported file type: {ext}')

def build_report(output_path: str, sf424_text: str, sf424a_text: str, narrative_text: str, llm_output: str | None = None):
    doc = Document()
    doc.add_heading('Final Grant Review — Analysis Report', level=1)
    doc.add_heading('Executive Summary', level=2)
    if llm_output:
        doc.add_paragraph(llm_output)
    else:
        doc.add_paragraph('Executive Summary: N/A — run with --auto and OpenAI credentials for automated analysis.')

    doc.add_heading('1. SF-424 Field Table', level=2)
    t = doc.add_table(rows=1, cols=3)
    hdr = t.rows[0].cells
    hdr[0].text = 'Field'
    hdr[1].text = 'Value'
    hdr[2].text = 'Status (Present/Missing/Inconsistent)'

    doc.add_heading('2. SF-424A Section B Object Class', level=2)
    t2 = doc.add_table(rows=1, cols=4)
    hdr = t2.rows[0].cells
    hdr[0].text = 'Object Class'
    hdr[1].text = 'Federal ($)'
    hdr[2].text = 'Non-Federal ($)'
    hdr[3].text = 'Notes'

    doc.add_heading('3. Indirect Cost Calculation', level=2)
    doc.add_paragraph('Indirect ($): N/A')
    doc.add_paragraph('Total Direct ($): N/A')
    doc.add_paragraph('Indirect Rate (%): N/A')

    doc.add_heading('4. Federal vs. Non-Federal Share', level=2)
    doc.add_paragraph('Federal Total ($): N/A')
    doc.add_paragraph('Non-Federal Total ($): N/A')

    doc.add_heading('5. Number of Subawards and Contracts', level=2)
    doc.add_paragraph('Subawards: N/A')
    doc.add_paragraph('Contracts: N/A')

    doc.add_heading('6. Narrative / SOW Alignment', level=2)
    doc.add_paragraph('Please see the extracted narrative below and fill the alignment analysis. Automated tooling is available with --auto.')

    doc.add_heading('--- Extracted Inputs (Raw) ---', level=2)
    doc.add_heading('SF-424 (raw text)', level=3)
    doc.add_paragraph(sf424_text[:10000] if sf424_text else 'Missing')
    doc.add_heading('SF-424A (raw text)', level=3)
    doc.add_paragraph(sf424a_text[:10000] if sf424a_text else 'Missing')
    doc.add_heading('Project Narrative / SOW (raw text)', level=3)
    doc.add_paragraph(narrative_text[:20000] if narrative_text else 'Missing')

    doc.save(output_path)

def main():
    parser = argparse.ArgumentParser(description='Convert Final Grant Review Prompt into a report template or run automated analysis.')
    parser.add_argument('--sf424', required=True, help='Path to SF-424 file (.docx or .txt)')
    parser.add_argument('--sf424a', required=True, help='Path to SF-424A file (.docx or .txt)')
    parser.add_argument('--narrative', required=True, help='Path to Project Narrative / SOW (.docx or .txt)')
    parser.add_argument('--output', default='final_grant_review_report.docx', help='Output Word file')
    parser.add_argument('--auto', action='store_true', help='If set and OpenAI credentials are configured, attempt automated analysis')
    parser.add_argument('--model', default='gpt-4', help='LLM model to call when using --auto (optional)')
    args = parser.parse_args()

    sf424_text = extract_text(args.sf424)
    sf424a_text = extract_text(args.sf424a)
    narrative_text = extract_text(args.narrative)

    llm_out = None
    if args.auto:
        try:
            import openai
            key = os.environ.get('OPENAI_API_KEY')
            if not key:
                raise RuntimeError('OPENAI_API_KEY not set in environment')
            openai.api_key = key
            prompt = ('You are a federal financial assistance expert. Perform the Final Grant Review analysis as described in the provided instructions. '
                      '\n---SF424---\n' + sf424_text[:8000] + '\n---SF424A---\n' + sf424a_text[:8000] + '\n---NARRATIVE---\n' + narrative_text[:8000])
            resp = openai.ChatCompletion.create(model=args.model, messages=[{'role':'system','content':'You are a concise federal grants reviewer.'},{'role':'user','content':prompt}], temperature=0)
            llm_out = resp['choices'][0]['message']['content']
        except Exception as e:
            llm_out = f'Automated analysis failed: {e}'

    build_report(args.output, sf424_text, sf424a_text, narrative_text, llm_out)
    print(f'Report written to {args.output}')

if __name__ == '__main__':
    main()
