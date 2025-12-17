"""
PDF Analyzer Service - Extract text from PDF and generate content using AI
"""
import os
from io import BytesIO
from typing import List, Dict, Optional, Literal
from pypdf import PdfReader
from openai import OpenAI
import google.generativeai as genai
from datetime import datetime

ModelType = Literal["deepseek", "gemini"]


class PDFAnalyzerService:
    """Service to analyze PDF reports and generate optimized content"""

    def __init__(self):
        # DeepSeek client
        deepseek_key = os.getenv('DEEPSEEK_API_KEY', 'sk-83b5d37f93e14e758a32b71aebbc46aa')
        self.deepseek_client = OpenAI(
            api_key=deepseek_key,
            base_url="https://api.deepseek.com"
        )

        # Gemini client - using Gemini 3 Pro Preview (latest)
        gemini_key = os.getenv('GEMINI_API_KEY', 'AIzaSyDySZwCw4IPJOTElK1EAWwLpqzN-2VBiOs')
        genai.configure(api_key=gemini_key)
        self.gemini_model = genai.GenerativeModel('gemini-3-pro-preview')

    def extract_text_from_pdf(self, pdf_content: bytes) -> str:
        """Extract text content from PDF bytes"""
        try:
            reader = PdfReader(BytesIO(pdf_content))
            text_parts = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            return "\n\n".join(text_parts)
        except Exception as e:
            raise ValueError(f"Cannot read PDF: {str(e)}")

    def extract_text_from_multiple_pdfs(self, pdf_contents: List[bytes]) -> List[str]:
        """Extract text from multiple PDFs"""
        texts = []
        for pdf_content in pdf_contents:
            text = self.extract_text_from_pdf(pdf_content)
            texts.append(text)
        return texts

    def generate_content_from_analyses(
        self,
        pdf_texts: List[str],
        keyword: str,
        model: ModelType = "gemini",
        custom_prompt: Optional[str] = None
    ) -> Dict:
        """
        Generate optimized content based on multiple PDF analyses

        Args:
            pdf_texts: List of extracted text from PDF reports
            keyword: Target keyword for the new content
            model: AI model to use (deepseek or gemini)
            custom_prompt: Optional custom instructions

        Returns:
            Dict with generated content
        """
        # Combine all analyses
        combined_analysis = "\n\n" + "="*50 + "\n\n".join([
            f"=== BÁO CÁO PHÂN TÍCH #{i+1} ===\n{text}"
            for i, text in enumerate(pdf_texts)
        ])

        # Build the prompt
        system_prompt = """Bạn là chuyên gia SEO Content Writer hàng đầu Việt Nam với 15 năm kinh nghiệm.
Nhiệm vụ: Phân tích các báo cáo SEO đối thủ và viết bài viết TỐT HƠN tất cả đối thủ.

NGUYÊN TẮC VIẾT BÀI:
1. Bài viết phải DÀI HƠN đối thủ (tối thiểu 2000 từ)
2. Cấu trúc heading rõ ràng: H1 chứa từ khóa, H2/H3 logic
3. Từ khóa xuất hiện trong 100 từ đầu, mật độ 1-2%
4. Có FAQ section (5-7 câu hỏi)
5. Có CTA rõ ràng
6. Bổ sung những gì đối thủ THIẾU (đã nêu trong báo cáo)
7. Giữ điểm mạnh của đối thủ, khắc phục điểm yếu
8. Nội dung UNIQUE, không copy

QUAN TRỌNG - THÊM HÌNH ẢNH:
- Thêm 4-6 hình ảnh minh họa vào bài viết
- Đặt ảnh sau mỗi H2 section chính (không phải tất cả, chọn 4-6 section quan trọng)
- Format: ![Mô tả ảnh bằng tiếng Anh](UNSPLASH:keyword-tieng-anh)
- Ví dụ: ![Professional website design](UNSPLASH:website-design-professional)
- Keyword ảnh phải liên quan đến nội dung section đó
- Mô tả ảnh (alt text) phải mô tả rõ nội dung ảnh

OUTPUT FORMAT (Markdown):
```
# [Title chứa từ khóa - tối ưu CTR]

[Meta Description gợi ý - 150-160 ký tự]

---

## [H2 đầu tiên - Introduction]
[Nội dung giới thiệu, từ khóa trong 100 từ đầu]

![Mô tả ảnh liên quan](UNSPLASH:keyword-lien-quan)

## [H2 tiếp theo]
### [H3 nếu cần]
[Nội dung chi tiết]

![Mô tả ảnh](UNSPLASH:keyword)

... [Tiếp tục các section với ảnh minh họa]

## Câu Hỏi Thường Gặp (FAQ)
### [Câu hỏi 1]?
[Trả lời]

### [Câu hỏi 2]?
[Trả lời]

... [5-7 FAQ]

## Kết Luận
[Tổng kết + CTA]
```
"""

        user_prompt = f"""TỪ KHÓA MỤC TIÊU: {keyword}

DỮ LIỆU PHÂN TÍCH ĐỐI THỦ:
{combined_analysis}

{custom_prompt or ''}

Hãy viết bài viết SEO hoàn chỉnh dựa trên phân tích trên. Bài viết phải:
1. Tốt hơn TẤT CẢ đối thủ đã phân tích
2. Bổ sung những gì đối thủ thiếu
3. Có cấu trúc rõ ràng, dễ đọc
4. Tối ưu cho featured snippet
5. Có FAQ section đầy đủ

VIẾT BÀI NGAY:"""

        try:
            if model == "gemini":
                response = self.gemini_model.generate_content(
                    f"{system_prompt}\n\n{user_prompt}",
                    generation_config=genai.types.GenerationConfig(
                        max_output_tokens=8000,
                        temperature=0.7,
                    )
                )
                content = response.text
            else:
                response = self.deepseek_client.chat.completions.create(
                    model="deepseek-chat",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=8000,
                    temperature=0.7
                )
                content = response.choices[0].message.content

            # Replace UNSPLASH placeholders with real images
            content = self._replace_unsplash_images(content)

            # Parse content
            title_tag = self._extract_title(content)
            meta_desc = self._extract_meta_description(content)
            word_count = len(content.split())

            return {
                "success": True,
                "keyword": keyword,
                "model": model,
                "title_tag": title_tag,
                "meta_description": meta_desc,
                "content_md": content,
                "word_count": word_count,
                "competitors_analyzed": len(pdf_texts),
                "generated_at": datetime.now().isoformat()
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "keyword": keyword
            }

    def _extract_title(self, content: str) -> str:
        """Extract H1 title from markdown content"""
        import re
        match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if match:
            return match.group(1).strip()
        return ""

    def _replace_unsplash_images(self, content: str) -> str:
        """Replace UNSPLASH:keyword placeholders with real Unsplash image URLs"""
        import re

        def replace_match(match):
            alt_text = match.group(1)
            keyword = match.group(2)
            # Clean keyword for URL
            keyword = keyword.strip().replace(' ', '-').lower()
            # Use Unsplash Source API (free, no API key needed)
            # Format: https://source.unsplash.com/800x450/?keyword
            image_url = f"https://source.unsplash.com/800x450/?{keyword}"
            return f"![{alt_text}]({image_url})"

        # Pattern: ![alt text](UNSPLASH:keyword)
        pattern = r'!\[([^\]]*)\]\(UNSPLASH:([^)]+)\)'
        return re.sub(pattern, replace_match, content)

    def _extract_meta_description(self, content: str) -> str:
        """Extract meta description from content"""
        import re
        # Look for text after title and before first H2
        match = re.search(r'^#\s+.+\n+(.+?)(?=\n##|\n---)', content, re.MULTILINE | re.DOTALL)
        if match:
            desc = match.group(1).strip()
            # Clean up and truncate
            desc = re.sub(r'\[.*?\]|\*\*|__', '', desc)
            if len(desc) > 160:
                desc = desc[:157] + "..."
            return desc
        return ""


# Singleton instance
pdf_analyzer = PDFAnalyzerService()
