"""
Content Generator Service - Generate better content from competitor analysis
Đọc toàn bộ bài phân tích đối thủ từ database và tổng hợp để viết bài mới
"""
import os
import re
from datetime import datetime
from typing import List, Dict, Any, Optional, Literal
from openai import OpenAI
import google.generativeai as genai
from app.repositories.analysis_repository import AnalysisRepository
from app.models.database import db_config

# Model types
ModelType = Literal["deepseek", "gemini"]


class ContentGeneratorService:
    """Service for generating SEO-optimized content based on competitor analysis"""

    def __init__(self):
        self.repository = AnalysisRepository()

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

        # Output directory for generated content
        self.output_dir = 'generated_content'
        os.makedirs(self.output_dir, exist_ok=True)

    def get_full_analyses_by_keyword(self, keyword: str) -> List[Dict]:
        """
        Lấy TOÀN BỘ dữ liệu phân tích từ database cho 1 keyword
        Bao gồm: full_report_md, tất cả metrics, điểm mạnh/yếu, opportunities
        """
        query = """
            SELECT
                op.id,
                op.url,
                op.base_url,
                op.rank,
                op.analysis_date,
                -- Title Tag
                op.title_tag_content,
                op.title_tag_length,
                op.title_tag_keyword_position,
                op.title_tag_has_number,
                op.title_tag_ctr_score,
                -- Meta Description
                op.meta_desc_content,
                op.meta_desc_length,
                op.meta_desc_has_keywords,
                op.meta_desc_persuasion_score,
                -- Headings
                op.h1_content,
                op.h1_matches_title,
                op.h1_has_keyword,
                op.h2_list,
                op.h2_count,
                op.h3_count,
                op.heading_structure_score,
                -- Images
                op.image_count,
                op.image_quality_score,
                -- Links
                op.internal_links_count,
                op.internal_links_score,
                op.external_links_count,
                op.external_quality_score,
                -- UX
                op.speed_rating,
                op.speed_score,
                op.design_professional_score,
                -- Overall
                op.overall_seo_score,
                op.overall_explanation,
                op.full_report_md,
                op.people_also_search,
                op.article_content,
                -- Content metrics
                c.main_keyword,
                c.lsi_keywords,
                c.keyword_in_first_100_words,
                c.keyword_density,
                c.word_count,
                c.content_length_rating,
                c.topic_coverage,
                c.has_bullet_points,
                c.has_numbered_list,
                c.has_bold_italic,
                c.has_faq,
                c.readability_score,
                c.content_type,
                c.search_intent,
                c.intent_match_score,
                c.unique_value_proposition,
                c.has_comparison_table,
                c.uvp_score,
                c.main_cta,
                c.cta_effectiveness_score,
                -- Strengths
                c.strength_1,
                c.strength_2,
                c.strength_3,
                c.strength_4,
                c.strength_5,
                -- Weaknesses
                c.weakness_1,
                c.weakness_2,
                c.weakness_3,
                c.weakness_4,
                c.weakness_5,
                -- Opportunities
                c.opportunity_1,
                c.opportunity_2,
                c.opportunity_3,
                c.opportunity_4,
                c.opportunity_5
            FROM seo_on_page op
            LEFT JOIN contents c ON op.id = c.seo_on_page_id
            WHERE op.keyword = %s
            ORDER BY op.rank ASC
        """

        with db_config.get_cursor() as cur:
            cur.execute(query, (keyword,))
            return [dict(row) for row in cur.fetchall()]

    def generate_content(self, keyword: str, model: ModelType = "gemini") -> Dict[str, Any]:
        """
        Generate optimized content based on FULL competitor analysis
        """
        # Get FULL analysis data for this keyword
        analyses = self.get_full_analyses_by_keyword(keyword)

        if not analyses:
            return {
                "success": False,
                "error": f"Không tìm thấy dữ liệu phân tích cho keyword: {keyword}"
            }

        # Build comprehensive competitor analysis
        competitor_analysis = self._build_full_analysis(analyses)

        # Build insights summary
        insights = self._build_insights_summary(analyses)

        # Generate content using selected model
        if model == "gemini":
            generated_content = self._call_gemini(keyword, competitor_analysis, insights, len(analyses))
        else:
            generated_content = self._call_deepseek(keyword, competitor_analysis, insights, len(analyses))

        # Check for errors
        if generated_content.startswith("Error"):
            return {
                "success": False,
                "error": generated_content
            }

        # Export to .md file
        file_path = self._export_to_md(keyword, generated_content, analyses)

        # Parse metadata from generated content
        metadata = self._parse_metadata(generated_content)

        # Save to database
        db_id = self._save_to_db(
            keyword=keyword,
            competitors_analyzed=len(analyses),
            title_tag=metadata.get('title'),
            meta_description=metadata.get('meta_description'),
            word_count=metadata.get('word_count'),
            content_md=generated_content,
            file_path=file_path
        )

        return {
            "success": True,
            "id": db_id,
            "keyword": keyword,
            "model": model,
            "competitors_analyzed": len(analyses),
            "title_tag": metadata.get('title'),
            "meta_description": metadata.get('meta_description'),
            "word_count": metadata.get('word_count'),
            "generated_content": generated_content,
            "file_path": file_path
        }

    def _build_insights_summary(self, analyses: List[Dict]) -> str:
        """
        Tổng hợp insights từ tất cả đối thủ:
        - Điểm mạnh chung
        - Điểm yếu chung (cơ hội cho mình)
        - Cấu trúc heading phổ biến
        - Độ dài content trung bình
        - Search intent
        """
        total = len(analyses)
        if total == 0:
            return ""

        # Collect all strengths, weaknesses, opportunities
        all_strengths = []
        all_weaknesses = []
        all_opportunities = []
        all_h2_topics = []
        word_counts = []
        seo_scores = []
        content_types = []
        search_intents = []
        has_faq_count = 0
        has_table_count = 0

        for data in analyses:
            # Strengths
            for i in range(1, 6):
                s = data.get(f'strength_{i}')
                if s and s != 'N/A':
                    all_strengths.append(s)

            # Weaknesses
            for i in range(1, 6):
                w = data.get(f'weakness_{i}')
                if w and w != 'N/A':
                    all_weaknesses.append(w)

            # Opportunities
            for i in range(1, 6):
                o = data.get(f'opportunity_{i}')
                if o and o != 'N/A':
                    all_opportunities.append(o)

            # H2 topics
            h2_list = data.get('h2_list', [])
            if h2_list:
                all_h2_topics.extend(h2_list if isinstance(h2_list, list) else [])

            # Metrics
            wc = data.get('word_count')
            if wc:
                word_counts.append(wc)

            score = data.get('overall_seo_score')
            if score:
                seo_scores.append(float(score))

            ct = data.get('content_type')
            if ct:
                content_types.append(ct)

            si = data.get('search_intent')
            if si:
                search_intents.append(si)

            if data.get('has_faq'):
                has_faq_count += 1

            if data.get('has_comparison_table'):
                has_table_count += 1

        # Build insights
        insights = f"""
================================================================================
## TỔNG HỢP INSIGHTS TỪ {total} ĐỐI THỦ
================================================================================

### THỐNG KÊ CHUNG:
- **Số từ trung bình**: {sum(word_counts) // len(word_counts) if word_counts else 'N/A'} từ
- **SEO Score trung bình**: {sum(seo_scores) / len(seo_scores):.1f}/10 if seo_scores else 'N/A'
- **{has_faq_count}/{total}** đối thủ có FAQ section
- **{has_table_count}/{total}** đối thủ có bảng so sánh
- **Content types phổ biến**: {', '.join(set(content_types[:5])) if content_types else 'N/A'}
- **Search intents**: {', '.join(set(search_intents[:5])) if search_intents else 'N/A'}

### CÁC CHỦ ĐỀ H2 PHỔ BIẾN (Bạn NÊN cover):
"""
        # Count H2 frequency
        h2_freq = {}
        for h2 in all_h2_topics:
            h2_lower = h2.lower().strip()
            h2_freq[h2_lower] = h2_freq.get(h2_lower, 0) + 1

        sorted_h2 = sorted(h2_freq.items(), key=lambda x: x[1], reverse=True)[:15]
        for h2, count in sorted_h2:
            insights += f"- {h2} ({count} đối thủ)\n"

        insights += f"""
### ĐIỂM MẠNH CHUNG CỦA ĐỐI THỦ (Bạn cần VƯỢT QUA):
"""
        for i, s in enumerate(all_strengths[:10], 1):
            insights += f"{i}. {s}\n"

        insights += f"""
### ĐIỂM YẾU CHUNG CỦA ĐỐI THỦ (CƠ HỘI cho bạn):
"""
        for i, w in enumerate(all_weaknesses[:10], 1):
            insights += f"{i}. {w}\n"

        insights += f"""
### CƠ HỘI CẢI THIỆN (Gợi ý từ phân tích):
"""
        for i, o in enumerate(all_opportunities[:10], 1):
            insights += f"{i}. {o}\n"

        # People also search
        people_also_search = analyses[0].get('people_also_search', []) if analyses else []
        if people_also_search:
            insights += f"""
### PEOPLE ALSO SEARCH (Nên cover trong bài):
"""
            for q in (people_also_search[:10] if isinstance(people_also_search, list) else []):
                insights += f"- {q}\n"

        return insights

    def _build_full_analysis(self, analyses: List[Dict]) -> str:
        """
        Build comprehensive analysis from ALL competitors
        Gửi TOÀN BỘ nội dung bài viết gốc để AI phân tích chuẩn nhất
        """
        parts = []

        # Lọc unique analyses (tránh trùng lặp URL)
        seen_urls = set()
        unique_analyses = []
        for data in analyses:
            url = data.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_analyses.append(data)

        for i, data in enumerate(unique_analyses[:3], 1):  # Chỉ lấy top 3 bài viết
            h2_list = data.get('h2_list', [])
            h2_display = ', '.join(h2_list) if isinstance(h2_list, list) else str(h2_list)

            parts.append(f"""
{'='*80}
## BÀI VIẾT #{i} - RANK {data.get('rank', 'N/A')}
{'='*80}
**URL**: {data.get('url', 'N/A')}
**Title**: {data.get('title_tag_content', 'N/A')}
**H1**: {data.get('h1_content', 'N/A')}
**Số từ**: {data.get('word_count', 'N/A')} từ
**Danh sách H2**: {h2_display}

**Điểm mạnh**: {data.get('strength_1', '')}, {data.get('strength_2', '')}, {data.get('strength_3', '')}
**Điểm yếu**: {data.get('weakness_1', '')}, {data.get('weakness_2', '')}, {data.get('weakness_3', '')}
""")

            # GỬI TOÀN BỘ NỘI DUNG BÀI VIẾT GỐC - không giới hạn
            article_content = data.get('article_content', '')
            if article_content:
                parts.append(f"""
### NỘI DUNG BÀI VIẾT ĐẦY ĐỦ:
{article_content}
""")

        return "\n".join(parts)

    def _build_prompt(self, keyword: str, competitor_analysis: str, insights: str, num_competitors: int) -> str:
        """Build the comprehensive prompt for content generation"""
        return f"""## NHIỆM VỤ: VIẾT BÀI CHUẨN SEO CHO TỪ KHÓA "{keyword}"

Dưới đây là {num_competitors} bài viết đang xếp hạng TOP Google. Hãy đọc kỹ TOÀN BỘ nội dung của từng bài.

{insights}

{competitor_analysis}

## YÊU CẦU:
1. Phân tích sâu nội dung từng bài viết đối thủ
2. Tổng hợp TẤT CẢ các điểm hay, thông tin giá trị từ các bài viết
3. Viết lại thành 1 BÀI VIẾT MỚI HOÀN CHỈNH với:
   - Đầy đủ mọi thông tin quan trọng từ tất cả đối thủ
   - Bổ sung thêm giá trị mà đối thủ chưa có
   - Cấu trúc rõ ràng với H1, H2, H3
   - Độ dài TỐI THIỂU 3000 từ (viết thật chi tiết, không tóm tắt)

VIẾT NGAY BÀI VIẾT HOÀN CHỈNH (không cần giải thích chiến lược, chỉ viết nội dung bài):
"""

    def _call_deepseek(self, keyword: str, competitor_analysis: str, insights: str, num_competitors: int) -> str:
        """Call DeepSeek API to generate content"""
        prompt = self._build_prompt(keyword, competitor_analysis, insights, num_competitors)

        try:
            response = self.deepseek_client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=16000
            )

            return response.choices[0].message.content

        except Exception as e:
            return f"Error generating content (DeepSeek): {str(e)}"

    def _call_gemini(self, keyword: str, competitor_analysis: str, insights: str, num_competitors: int) -> str:
        """Call Gemini API to generate content"""
        prompt = self._build_prompt(keyword, competitor_analysis, insights, num_competitors)

        try:
            response = self.gemini_model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.7,
                    max_output_tokens=16000,
                )
            )

            return response.text

        except Exception as e:
            return f"Error generating content (Gemini): {str(e)}"

    def _export_to_md(self, keyword: str, content: str, analyses: List[Dict]) -> str:
        """Export generated content to .md file"""

        # Create safe filename
        safe_keyword = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in keyword)
        safe_keyword = safe_keyword.replace(' ', '_')[:50]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{safe_keyword}_{timestamp}.md"
        file_path = os.path.join(self.output_dir, filename)

        # Build header with competitor info
        header = f"""<!--
================================================================================
GENERATED BY SEO CONTENT GENERATOR
================================================================================
Keyword: {keyword}
Competitors Analyzed: {len(analyses)}
Generated At: {datetime.now().isoformat()}

Sources (Đối thủ đã phân tích):
"""
        for i, data in enumerate(analyses, 1):
            header += f"  {i}. Rank {data.get('rank', 'N/A')} | Score {data.get('overall_seo_score', 'N/A')}/10 | {data.get('word_count', 0)} words\n"
            header += f"     URL: {data.get('url', 'N/A')}\n"

        header += """
================================================================================
-->

"""

        # Write to file
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(header)
            f.write(content)

        return file_path

    def _parse_metadata(self, content: str) -> Dict[str, Any]:
        """Parse metadata from generated content"""
        metadata = {}

        # Try to parse YAML frontmatter
        yaml_match = re.search(r'```\s*\n?---\s*\n(.*?)\n---\s*\n?```', content, re.DOTALL)
        if not yaml_match:
            # Try without code block
            yaml_match = re.search(r'^---\s*\n(.*?)\n---', content, re.DOTALL | re.MULTILINE)

        if yaml_match:
            yaml_content = yaml_match.group(1)

            # Parse title
            title_match = re.search(r'title:\s*(.+?)(?:\n|$)', yaml_content)
            if title_match:
                metadata['title'] = title_match.group(1).strip().strip('"\'')

            # Parse meta_description
            meta_match = re.search(r'meta_description:\s*(.+?)(?:\n|$)', yaml_content)
            if meta_match:
                metadata['meta_description'] = meta_match.group(1).strip().strip('"\'')

            # Parse word_count
            word_match = re.search(r'word_count:\s*(\d+)', yaml_content)
            if word_match:
                metadata['word_count'] = int(word_match.group(1))

        # Fallback: count words if not in metadata
        if 'word_count' not in metadata or not metadata['word_count']:
            # Remove markdown formatting and count words
            clean_text = re.sub(r'[#*`\[\](){}|<>]', '', content)
            clean_text = re.sub(r'---.*?---', '', clean_text, flags=re.DOTALL)
            clean_text = re.sub(r'```.*?```', '', clean_text, flags=re.DOTALL)
            metadata['word_count'] = len(clean_text.split())

        return metadata

    def _save_to_db(self, keyword: str, competitors_analyzed: int,
                    title_tag: Optional[str], meta_description: Optional[str],
                    word_count: Optional[int], content_md: str,
                    file_path: str) -> int:
        """Save generated content to database"""
        query = """
            INSERT INTO generated_contents (
                keyword, competitors_analyzed, title_tag, meta_description,
                word_count, content_md, file_path
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """

        with db_config.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(query, (
                keyword, competitors_analyzed, title_tag, meta_description,
                word_count, content_md, file_path
            ))
            db_id = cur.fetchone()[0]
            cur.close()
            return db_id

    def get_all_generated_contents(self) -> List[Dict]:
        """Get all generated contents from database"""
        query = """
            SELECT id, keyword, competitors_analyzed, title_tag,
                   meta_description, word_count, file_path, created_at
            FROM generated_contents
            ORDER BY created_at DESC
        """

        with db_config.get_cursor() as cur:
            cur.execute(query)
            return [dict(row) for row in cur.fetchall()]

    def get_generated_content_by_id(self, content_id: int) -> Optional[Dict]:
        """Get a specific generated content by ID"""
        query = """
            SELECT * FROM generated_contents WHERE id = %s
        """

        with db_config.get_cursor() as cur:
            cur.execute(query, (content_id,))
            result = cur.fetchone()
            return dict(result) if result else None

    def delete_generated_content(self, content_id: int) -> bool:
        """Delete a generated content by ID"""
        with db_config.get_connection() as conn:
            cur = conn.cursor()

            # Check exists
            cur.execute("SELECT id, file_path FROM generated_contents WHERE id = %s", (content_id,))
            result = cur.fetchone()
            if not result:
                cur.close()
                return False

            # Delete file if exists
            file_path = result[1]
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception:
                    pass

            # Delete from DB
            cur.execute("DELETE FROM generated_contents WHERE id = %s", (content_id,))
            cur.close()
            return True

    def save_generated_content(
        self,
        keyword: str,
        content_md: str,
        title_tag: str = "",
        meta_description: str = "",
        word_count: int = 0,
        competitors_analyzed: int = 0
    ) -> int:
        """
        Public method to save generated content to database
        Used by PDF analyzer and other services
        """
        # Create safe filename and save to file
        safe_keyword = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in keyword)
        safe_keyword = safe_keyword.replace(' ', '_')[:50]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{safe_keyword}_{timestamp}.md"
        file_path = os.path.join(self.output_dir, filename)

        # Write content to file
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"<!-- Keyword: {keyword} | Generated: {datetime.now().isoformat()} -->\n\n")
            f.write(content_md)

        # Save to database
        return self._save_to_db(
            keyword=keyword,
            competitors_analyzed=competitors_analyzed,
            title_tag=title_tag,
            meta_description=meta_description,
            word_count=word_count,
            content_md=content_md,
            file_path=file_path
        )
