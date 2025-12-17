"""
Service để xuất PDF từ bài viết đã phân tích/generated
"""
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from io import BytesIO
import re
import os


class PDFGeneratorService:
    """Service để tạo PDF từ nội dung bài viết"""

    def __init__(self):
        self._register_fonts()
        self.styles = getSampleStyleSheet()
        self._setup_styles()

    def _register_fonts(self):
        """Register Unicode fonts for Vietnamese support"""
        font_paths = [
            '/Library/Fonts/Arial Unicode.ttf',
            '/System/Library/Fonts/Supplemental/Arial Unicode.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        ]

        for font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    pdfmetrics.registerFont(TTFont('UnicodeFont', font_path))
                    self.unicode_font = 'UnicodeFont'
                    return
                except Exception:
                    continue

        # Fallback - no Unicode font
        self.unicode_font = None

    def _setup_styles(self):
        """Setup custom styles cho PDF"""
        font_name = self.unicode_font or 'Helvetica'

        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontName=font_name,
            fontSize=18,
            spaceAfter=20,
            textColor=colors.HexColor('#1a365d'),
            alignment=1  # Center
        ))

        # Heading 2
        self.styles.add(ParagraphStyle(
            name='CustomH2',
            parent=self.styles['Heading2'],
            fontName=font_name,
            fontSize=14,
            spaceBefore=15,
            spaceAfter=10,
            textColor=colors.HexColor('#2d3748')
        ))

        # Heading 3
        self.styles.add(ParagraphStyle(
            name='CustomH3',
            parent=self.styles['Heading3'],
            fontName=font_name,
            fontSize=12,
            spaceBefore=10,
            spaceAfter=8,
            textColor=colors.HexColor('#4a5568')
        ))

        # Normal text
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontName=font_name,
            fontSize=10,
            leading=14,
            spaceAfter=8,
            textColor=colors.HexColor('#2d3748')
        ))

        # Meta info style
        self.styles.add(ParagraphStyle(
            name='MetaInfo',
            parent=self.styles['Normal'],
            fontName=font_name,
            fontSize=9,
            textColor=colors.HexColor('#718096'),
            spaceAfter=5
        ))

    def _markdown_to_paragraphs(self, markdown_text: str) -> list:
        """Convert markdown text to ReportLab paragraphs"""
        elements = []

        if not markdown_text:
            return elements

        lines = markdown_text.split('\n')
        current_paragraph = []

        for line in lines:
            line = line.strip()

            if not line:
                # Empty line - flush current paragraph
                if current_paragraph:
                    text = ' '.join(current_paragraph)
                    text = self._escape_xml(text)
                    elements.append(Paragraph(text, self.styles['CustomBody']))
                    current_paragraph = []
                continue

            # Headers
            if line.startswith('# '):
                if current_paragraph:
                    text = ' '.join(current_paragraph)
                    text = self._escape_xml(text)
                    elements.append(Paragraph(text, self.styles['CustomBody']))
                    current_paragraph = []
                title = self._escape_xml(line[2:])
                elements.append(Paragraph(title, self.styles['CustomTitle']))
                elements.append(Spacer(1, 10))
            elif line.startswith('## '):
                if current_paragraph:
                    text = ' '.join(current_paragraph)
                    text = self._escape_xml(text)
                    elements.append(Paragraph(text, self.styles['CustomBody']))
                    current_paragraph = []
                heading = self._escape_xml(line[3:])
                elements.append(Paragraph(heading, self.styles['CustomH2']))
            elif line.startswith('### '):
                if current_paragraph:
                    text = ' '.join(current_paragraph)
                    text = self._escape_xml(text)
                    elements.append(Paragraph(text, self.styles['CustomBody']))
                    current_paragraph = []
                heading = self._escape_xml(line[4:])
                elements.append(Paragraph(heading, self.styles['CustomH3']))
            elif line.startswith('- ') or line.startswith('* '):
                if current_paragraph:
                    text = ' '.join(current_paragraph)
                    text = self._escape_xml(text)
                    elements.append(Paragraph(text, self.styles['CustomBody']))
                    current_paragraph = []
                bullet_text = self._escape_xml(line[2:])
                bullet_text = self._format_inline(bullet_text)
                elements.append(Paragraph(f"• {bullet_text}", self.styles['CustomBody']))
            elif re.match(r'^\d+\.\s', line):
                if current_paragraph:
                    text = ' '.join(current_paragraph)
                    text = self._escape_xml(text)
                    elements.append(Paragraph(text, self.styles['CustomBody']))
                    current_paragraph = []
                numbered_text = self._escape_xml(line)
                numbered_text = self._format_inline(numbered_text)
                elements.append(Paragraph(numbered_text, self.styles['CustomBody']))
            else:
                # Regular line - add to current paragraph
                current_paragraph.append(line)

        # Flush remaining paragraph
        if current_paragraph:
            text = ' '.join(current_paragraph)
            text = self._escape_xml(text)
            text = self._format_inline(text)
            elements.append(Paragraph(text, self.styles['CustomBody']))

        return elements

    def _escape_xml(self, text: str) -> str:
        """Escape XML special characters"""
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        return text

    def _format_inline(self, text: str) -> str:
        """Format inline markdown (bold, italic)"""
        # Bold **text**
        text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
        # Italic *text*
        text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
        return text

    def generate_content_pdf(self, content_data: dict) -> BytesIO:
        """
        Generate PDF from generated content data

        Args:
            content_data: Dict containing:
                - keyword: str
                - title_tag: str
                - meta_description: str
                - content_md: str
                - word_count: int
                - competitors_analyzed: int
                - created_at: str

        Returns:
            BytesIO buffer containing PDF
        """
        buffer = BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )

        elements = []

        # Title
        title = content_data.get('title_tag') or content_data.get('keyword', 'Untitled')
        elements.append(Paragraph(self._escape_xml(title), self.styles['CustomTitle']))
        elements.append(Spacer(1, 10))

        # Meta info
        keyword = content_data.get('keyword', '')
        word_count = content_data.get('word_count', 0)
        competitors = content_data.get('competitors_analyzed', 0)
        created_at = content_data.get('created_at', '')

        meta_info = f"Keyword: {keyword} | {word_count} tu | {competitors} doi thu phan tich | {created_at}"
        elements.append(Paragraph(meta_info, self.styles['MetaInfo']))

        if content_data.get('meta_description'):
            meta_desc = self._escape_xml(content_data['meta_description'])
            elements.append(Paragraph(f"<i>{meta_desc}</i>", self.styles['MetaInfo']))

        elements.append(Spacer(1, 20))

        # Content
        content_md = content_data.get('content_md', '')
        content_elements = self._markdown_to_paragraphs(content_md)
        elements.extend(content_elements)

        # Build PDF
        doc.build(elements)
        buffer.seek(0)

        return buffer

    def generate_analysis_pdf(self, analysis_data: dict) -> BytesIO:
        """
        Generate PDF from competitor analysis data

        Args:
            analysis_data: Dict containing:
                - keyword: str
                - url: str
                - rank: int
                - full_report_md: str
                - article_content: str (optional)

        Returns:
            BytesIO buffer containing PDF
        """
        buffer = BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )

        elements = []

        # Title
        keyword = analysis_data.get('keyword', 'Unknown')
        rank = analysis_data.get('rank', 0)
        elements.append(Paragraph(
            f"Phân Tích SEO: {self._escape_xml(keyword)}",
            self.styles['CustomTitle']
        ))
        elements.append(Spacer(1, 10))

        # URL info
        url = analysis_data.get('url', '')
        elements.append(Paragraph(f"URL: {self._escape_xml(url)}", self.styles['MetaInfo']))
        elements.append(Paragraph(f"Rank: #{rank}", self.styles['MetaInfo']))
        elements.append(Spacer(1, 20))

        # Full report
        full_report = analysis_data.get('full_report_md', '')
        if full_report:
            elements.append(Paragraph("BÁO CÁO PHÂN TÍCH SEO", self.styles['CustomH2']))
            report_elements = self._markdown_to_paragraphs(full_report)
            elements.extend(report_elements)

        # Article content (if available)
        article_content = analysis_data.get('article_content', '')
        if article_content:
            elements.append(PageBreak())
            elements.append(Paragraph("NỘI DUNG BÀI VIẾT GỐC", self.styles['CustomH2']))
            # Truncate if too long
            if len(article_content) > 10000:
                article_content = article_content[:10000] + "\n\n... (nội dung đã bị cắt bớt)"
            article_elements = self._markdown_to_paragraphs(article_content)
            elements.extend(article_elements)

        # Build PDF
        doc.build(elements)
        buffer.seek(0)

        return buffer


# Singleton instance
pdf_generator = PDFGeneratorService()
