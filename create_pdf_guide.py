"""
Utility script to create PDF versions of the guides
Requires: reportlab library (pip install reportlab)
"""

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import os

def create_pdf_guide(md_file, pdf_file):
    """Convert markdown guide to PDF"""
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30
    )
    
    heading1_style = ParagraphStyle(
        'CustomHeading1',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=12,
        spaceBefore=12
    )
    
    heading2_style = ParagraphStyle(
        'CustomHeading2',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=8,
        spaceBefore=8
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=6
    )
    
    # Read markdown file
    with open(md_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Create PDF
    doc = SimpleDocTemplate(pdf_file, pagesize=letter)
    story = []
    
    for line in lines:
        line = line.strip()
        
        if not line:
            continue
        
        # Parse markdown headings
        if line.startswith('# '):
            story.append(Paragraph(line[2:], title_style))
        elif line.startswith('## '):
            story.append(Paragraph(line[3:], heading1_style))
        elif line.startswith('### '):
            story.append(Paragraph(line[4:], heading2_style))
        else:
            story.append(Paragraph(line, normal_style))
        
        story.append(Spacer(1, 0.1 * inch))
    
    # Build PDF
    doc.build(story)
    print(f"Created PDF: {pdf_file}")

if __name__ == "__main__":
    # Create PDFs for both guides
    guides = ['USER_GUIDE.md', 'QUICK_START_GUIDE.md']
    
    for guide in guides:
        if os.path.exists(guide):
            pdf_name = guide.replace('.md', '.pdf')
            create_pdf_guide(guide, pdf_name)
        else:
            print(f"Warning: {guide} not found")