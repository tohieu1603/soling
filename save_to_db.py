#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Parse báo cáo .md và lưu vào PostgreSQL
"""

import re
import json
import psycopg2
from psycopg2.extras import Json
import glob
import sys
import os
import csv
from urllib.parse import urlparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class SEODatabaseSaver:
    """Parse và lưu báo cáo SEO vào database"""

    def __init__(self, db_config):
        """
        Args:
            db_config: {
                'host': 'localhost',
                'port': 5432,
                'database': 'seo_analysis',
                'user': 'seouser',
                'password': 'seopass123'
            }
        """
        self.conn = psycopg2.connect(**db_config)
        self.cursor = self.conn.cursor()
        self.csv_data = {}  # Cache CSV data: {keyword: people_also_search}
        print(f"✓ Kết nối database thành công: {db_config['database']}")

    def load_csv_data(self, csv_file=None):
        """
        Load CSV file để lấy people_also_search data

        Args:
            csv_file: Đường dẫn file CSV (nếu None, tự tìm file mới nhất)
        """
        try:
            if not csv_file:
                # Tìm file CSV mới nhất trong results/
                csv_files = glob.glob('results/*.csv')
                if not csv_files:
                    print("⚠️ Không tìm thấy file CSV")
                    return
                csv_file = max(csv_files, key=os.path.getmtime)

            print(f"📄 Đọc CSV data từ: {csv_file}")

            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    keyword = row.get('Keyword', '')
                    pas = row.get('People_Also_Search', '')

                    # Parse people_also_search từ string "kw1; kw2; kw3"
                    if pas and pas.strip():
                        pas_list = [kw.strip() for kw in pas.split(';') if kw.strip()]
                        # Lưu vào cache theo keyword
                        if keyword not in self.csv_data:
                            self.csv_data[keyword] = pas_list

            print(f"✓ Đã load {len(self.csv_data)} keywords với People Also Search data")

        except Exception as e:
            print(f"⚠️ Lỗi khi load CSV: {e}")

    def extract_base_url(self, url):
        """
        Extract base URL (chỉ domain, không có path/query/fragment)

        Example:
            https://www.lanha.vn/ban-ve-thiet-ke-nha/ -> https://www.lanha.vn/
            https://webrt.vn/?gad_source=1&gclid=xxx -> https://webrt.vn/
            https://example.com/path/to/page?param=value -> https://example.com/
        """
        if not url:
            return None

        try:
            parsed = urlparse(url)
            # CHỈ lấy scheme + netloc, BỎ path/query/fragment
            base = f"{parsed.scheme}://{parsed.netloc}/"
            return base
        except:
            return url

    def parse_markdown_report(self, md_file):
        """Parse file markdown"""
        with open(md_file, 'r', encoding='utf-8') as f:
            content = f.read()

        print(f"\n📄 Đang parse: {md_file}")

        data = {
            'on_page': {},
            'content': {}
        }

        # Parse meta info từ header
        url_match = re.search(r'\*\*URL\*\*:\s*(.+)', content)
        keyword_match = re.search(r'\*\*Từ khóa\*\*:\s*(.+)', content)

        data['on_page']['url'] = url_match.group(1).strip() if url_match else None
        data['on_page']['keyword'] = keyword_match.group(1).strip() if keyword_match else None

        # Lấy rank từ tên file: Rank1_...
        rank_match = re.search(r'Rank(\d+)_', md_file)
        data['on_page']['rank'] = int(rank_match.group(1)) if rank_match else None

        # Parse từng section
        self._parse_section_a(content, data['on_page'])
        self._parse_section_b(content, data['content'])
        self._parse_section_c(content, data['on_page'])
        self._parse_section_d(content, data['content'])

        # Overall score
        overall_match = re.search(r'\*\*(\d+\.?\d*)/10\*\*\s*\n\s*(?:\*\*)?Giải thích', content, re.DOTALL)
        if overall_match:
            data['on_page']['overall_seo_score'] = float(overall_match.group(1))

        overall_explain = re.search(r'Giải thích:\*?\*?\s*(.+?)(?:\n\n|$)', content, re.DOTALL)
        if overall_explain:
            data['on_page']['overall_explanation'] = overall_explain.group(1).strip()

        # Full report (không bao gồm phần nội dung bài viết gốc)
        # Tách nội dung bài viết gốc ra
        article_split = content.split("## NỘI DUNG BÀI VIẾT GỐC")
        data['on_page']['full_report_md'] = article_split[0].rstrip('\n- ')

        # Lưu nội dung bài viết gốc
        if len(article_split) > 1:
            data['on_page']['article_content'] = article_split[1].strip()
        else:
            data['on_page']['article_content'] = None

        return data

    def _parse_section_a(self, content, on_page):
        """Parse Section A: Technical & On-page SEO"""

        # 1. Title Tag
        title_content = re.search(r'### 1\. Thẻ Tiêu đề.*?\*\*Toàn bộ nội dung\*\*:\s*(.+?)(?:\n|$)', content, re.DOTALL)
        if title_content:
            on_page['title_tag_content'] = title_content.group(1).strip()

        title_len = re.search(r'\*\*Độ dài\*\*:\s*(\d+)\s*ký tự', content)
        if title_len:
            on_page['title_tag_length'] = int(title_len.group(1))

        title_pos = re.search(r'\*\*Vị trí từ khóa.*?\*\*:\s*(.+?)(?:\n|$)', content)
        if title_pos:
            on_page['title_tag_keyword_position'] = title_pos.group(1).strip()

        # Title has number/year
        title_number = re.search(r'\*\*Có chứa số.*?\*\*:\s*(.+?)(?:\n|$)', content)
        if title_number:
            val = title_number.group(1).strip().lower()
            on_page['title_tag_has_number'] = 'có' in val or 'yes' in val

        # Title separator
        title_sep = re.search(r'\*\*Ký tự phân cách\*\*:\s*(.+?)(?:\n|$)', content)
        if title_sep:
            on_page['title_tag_separator'] = title_sep.group(1).strip()

        title_ctr = re.search(r'\*\*Đánh giá CTR\*\*:\s*(\d+\.?\d*)/10', content)
        if title_ctr:
            on_page['title_tag_ctr_score'] = float(title_ctr.group(1))

        # 2. Meta Description
        meta_content = re.search(r'### 2\. Thẻ Mô tả.*?\*\*Toàn bộ nội dung\*\*:\s*(.+?)(?:\n|$)', content, re.DOTALL)
        if meta_content:
            on_page['meta_desc_content'] = meta_content.group(1).strip()

        meta_len = re.search(r'### 2.*?\*\*Độ dài\*\*:\s*(\d+)\s*ký tự', content, re.DOTALL)
        if meta_len:
            on_page['meta_desc_length'] = int(meta_len.group(1))

        # Meta has keywords
        meta_keywords = re.search(r'\*\*Chứa từ khóa\*\*:\s*(.+?)(?:\n|$)', content)
        if meta_keywords:
            val = meta_keywords.group(1).strip().lower()
            on_page['meta_desc_has_keywords'] = 'có' in val or 'yes' in val

        # Meta structure
        meta_struct = re.search(r'\*\*Cấu trúc\*\*:\s*(.+?)(?:\n|$)', content)
        if meta_struct:
            on_page['meta_desc_structure'] = meta_struct.group(1).strip()

        meta_persuasion = re.search(r'\*\*Đánh giá thuyết phục\*\*:\s*(\d+\.?\d*)/10', content)
        if meta_persuasion:
            on_page['meta_desc_persuasion_score'] = float(meta_persuasion.group(1))

        # 3. URL
        url_struct = re.search(r'### 3\. URL.*?\*\*Cấu trúc\*\*:\s*(.+?)(?:\n|$)', content, re.DOTALL)
        if url_struct:
            on_page['url_structure'] = url_struct.group(1).strip()

        url_keyword = re.search(r'### 3.*?\*\*Chứa từ khóa\*\*:\s*(.+?)(?:\n|$)', content, re.DOTALL)
        if url_keyword:
            val = url_keyword.group(1).strip().lower()
            on_page['url_has_keyword'] = 'có' in val or 'yes' in val

        url_score = re.search(r'### 3\. URL.*?\*\*Đánh giá tổng thể\*\*:\s*(\d+\.?\d*)/10', content, re.DOTALL)
        if url_score:
            on_page['url_score'] = float(url_score.group(1))

        # 4. Headings
        # H1 Analysis section
        h1_section = re.search(r'\*\*H1 Analysis\*\*:?(.*?)(?:\*\*H2|\n\n)', content, re.DOTALL)
        if h1_section:
            h1_text = h1_section.group(1)
            # Check if matches title
            if 'giống title' in h1_text.lower() or 'trùng title' in h1_text.lower():
                on_page['h1_matches_title'] = True
            elif 'khác title' in h1_text.lower():
                on_page['h1_matches_title'] = False
            # Check keyword
            if 'chứa từ khóa' in h1_text.lower() or 'có từ khóa' in h1_text.lower():
                on_page['h1_has_keyword'] = 'thiếu' not in h1_text.lower() and 'không' not in h1_text.lower()

        # H1 content from header data
        h1_content = re.search(r'\*\*H1\*\*:\s*(.+?)(?:\n|$)', content)
        if h1_content:
            on_page['h1_content'] = h1_content.group(1).strip().strip('"\'')

        # Parse H2 list
        h2_section = re.search(r'\*\*H2 Analysis\*\*.*?\((\d+) headings?\):?(.*?)(?:\*\*H3|\n\n###)', content, re.DOTALL)
        if h2_section:
            on_page['h2_count'] = int(h2_section.group(1))
            h2_text = h2_section.group(2)
            h2_list = []
            for line in h2_text.split('\n'):
                h2_match = re.search(r'\d+\.\s*["\"]?(.+?)["\"]?\s*(?:→|-|$)', line)
                if h2_match:
                    h2_list.append(h2_match.group(1).strip().strip('"\''))
            on_page['h2_list'] = h2_list

        # H3 count
        h3_match = re.search(r'\*\*H3 Analysis\*\*.*?\((\d+) headings?\)', content)
        if h3_match:
            on_page['h3_count'] = int(h3_match.group(1))

        heading_score = re.search(r'\*\*Đánh giá cấu trúc tổng thể\*\*:\s*(\d+\.?\d*)/10', content)
        if heading_score:
            on_page['heading_structure_score'] = float(heading_score.group(1))

        # 5. Images
        img_count = re.search(r'\*\*HÌNH ẢNH\*\*.*?\((\d+) ảnh\)', content)
        if img_count:
            on_page['image_count'] = int(img_count.group(1))

        # Image filename analysis
        img_filename = re.search(r'### 5.*?\*\*Tên file\*\*:\s*(.+?)(?:\n|$)', content, re.DOTALL)
        if img_filename:
            on_page['image_filename_analysis'] = img_filename.group(1).strip()[:500]

        # Image alt text analysis
        img_alt = re.search(r'### 5.*?\*\*Alt text\*\*:?\s*(.+?)(?:\n-\s*\*\*Loại|\n\n)', content, re.DOTALL)
        if img_alt:
            on_page['image_alt_text_analysis'] = img_alt.group(1).strip()[:500]

        # Image type
        img_type = re.search(r'\*\*Loại ảnh\*\*:\s*(.+?)(?:\n|$)', content)
        if img_type:
            on_page['image_type'] = img_type.group(1).strip()

        img_score = re.search(r'### 5.*?\*\*Đánh giá chất lượng\*\*:\s*(\d+\.?\d*)/10', content, re.DOTALL)
        if img_score:
            on_page['image_quality_score'] = float(img_score.group(1))

        # 6. Internal Links
        internal_count = re.search(r'### 6.*?\*\*Tổng số\*\*:\s*(\d+)', content, re.DOTALL)
        if internal_count:
            on_page['internal_links_count'] = int(internal_count.group(1))

        # Internal links destinations
        internal_dest = re.search(r'### 6.*?\*\*Liên kết đến\*\*:\s*(.+?)(?:\n|$)', content, re.DOTALL)
        if internal_dest:
            on_page['internal_links_destinations'] = internal_dest.group(1).strip()[:500]

        # Internal anchor text
        internal_anchor = re.search(r'### 6.*?\*\*Anchor text\*\*:\s*(.+?)(?:\n|$)', content, re.DOTALL)
        if internal_anchor:
            on_page['internal_anchor_text_analysis'] = internal_anchor.group(1).strip()[:500]

        internal_score = re.search(r'### 6.*?\*\*Đánh giá\*\*:\s*(\d+\.?\d*)/10', content, re.DOTALL)
        if internal_score:
            on_page['internal_links_score'] = float(internal_score.group(1))

        # 7. External Links
        external_count = re.search(r'### 7.*?\*\*Tổng số\*\*:\s*(\d+)', content, re.DOTALL)
        if external_count:
            on_page['external_links_count'] = int(external_count.group(1))

        # External sources
        external_src = re.search(r'### 7.*?\*\*Nguồn\*\*:\s*(.+?)(?:\n|$)', content, re.DOTALL)
        if external_src:
            on_page['external_links_sources'] = external_src.group(1).strip()[:500]

        external_score = re.search(r'### 7.*?\*\*Chất lượng nguồn\*\*:\s*(\d+\.?\d*)/10', content, re.DOTALL)
        if external_score:
            on_page['external_quality_score'] = float(external_score.group(1))

        # External target blank
        external_blank = re.search(r'### 7.*?\*\*Target.*?blank\*\*:\s*(.+?)(?:\n|$)', content, re.DOTALL | re.IGNORECASE)
        if external_blank:
            val = external_blank.group(1).strip().lower()
            on_page['external_has_target_blank'] = 'có' in val or 'yes' in val

    def _parse_section_b(self, content, cont):
        """Parse Section B: Content"""

        # 1. Keywords
        main_keyword = re.search(r'\*\*Từ khóa chính\*\*:\s*["\']?(.+?)["\']?\s*(?:\n|$)', content)
        if main_keyword:
            cont['main_keyword'] = main_keyword.group(1).strip()

        # LSI keywords - convert to list for JSON column
        lsi = re.search(r'\*\*Từ khóa phụ.*?\*\*:\s*(.+?)(?:\n|$)', content)
        if lsi:
            lsi_text = lsi.group(1).strip()
            # Parse string thành list: "kw1, kw2, kw3" -> ["kw1", "kw2", "kw3"]
            cont['lsi_keywords'] = [kw.strip().strip('"\'') for kw in lsi_text.split(',') if kw.strip()]

        # Keyword in first 100 words
        kw_position = re.search(r'\*\*Vị trí từ khóa\*\*:\s*(.+?)(?:\n|$)', content)
        if kw_position:
            val = kw_position.group(1).strip().lower()
            cont['keyword_in_first_100_words'] = 'có' in val or '100 từ đầu' in val

        # Keyword density
        kw_density = re.search(r'\*\*Mật độ\*\*:\s*.*?(\d+\.?\d*)%', content)
        if kw_density:
            cont['keyword_density'] = float(kw_density.group(1))

        # 2. Word count
        word_count = re.search(r'\*\*Số từ\*\*:\s*~?(\d+)', content)
        if word_count:
            cont['word_count'] = int(word_count.group(1))

        # Content length rating
        length_rating = re.search(r'\*\*Đánh giá độ dài\*\*:\s*(.+?)(?:\n|$)', content)
        if length_rating:
            cont['content_length_rating'] = length_rating.group(1).strip()

        # Topic coverage
        coverage_section = re.search(r'\*\*Độ phủ chủ đề\*\*:?\s*(.*?)(?:\n\n|### 3)', content, re.DOTALL)
        if coverage_section:
            topics = re.findall(r'[✓✗-]\s*(.+?)(?:\n|$)', coverage_section.group(1))
            cont['topic_coverage'] = topics if topics else [coverage_section.group(1).strip()]

        # 3. Structure & Format
        bullet = re.search(r'\*\*Bullet points\*\*:\s*(.+?)(?:\n|$)', content)
        if bullet:
            cont['has_bullet_points'] = 'có' in bullet.group(1).lower()

        numbered = re.search(r'\*\*Numbered list\*\*:\s*(.+?)(?:\n|$)', content)
        if numbered:
            cont['has_numbered_list'] = 'có' in numbered.group(1).lower()

        bold = re.search(r'\*\*In đậm.*?\*\*:\s*(.+?)(?:\n|$)', content)
        if bold:
            cont['has_bold_italic'] = 'có' in bold.group(1).lower()

        blockquote = re.search(r'\*\*Blockquote\*\*:\s*(.+?)(?:\n|$)', content)
        if blockquote:
            cont['has_blockquote'] = 'có' in blockquote.group(1).lower() or 'không' not in blockquote.group(1).lower()

        para_len = re.search(r'\*\*Độ dài đoạn văn\*\*:\s*(.+?)(?:\n|$)', content)
        if para_len:
            cont['paragraph_length'] = para_len.group(1).strip()

        # 3. Readability
        readability = re.search(r'\*\*Đánh giá khả năng đọc\*\*:\s*(\d+\.?\d*)/10', content)
        if readability:
            cont['readability_score'] = float(readability.group(1))

        # 4. Content Type & Intent
        content_type = re.search(r'\*\*Loại content\*\*:\s*(.+?)(?:\n|$)', content)
        if content_type:
            cont['content_type'] = content_type.group(1).strip()

        search_intent = re.search(r'-\s*\*\*Intent\*\*:\s*(.+?)(?:\n|$)', content)
        if search_intent:
            cont['search_intent'] = search_intent.group(1).strip()

        intent_score = re.search(r'\*\*Match với từ khóa.*?\*\*:\s*(\d+\.?\d*)/10', content)
        if intent_score:
            cont['intent_match_score'] = float(intent_score.group(1))

        # 5. UVP
        uvp = re.search(r'\*\*Điểm độc nhất\*\*:\s*(.+?)(?:\n|$)', content)
        if uvp:
            cont['unique_value_proposition'] = uvp.group(1).strip()

        comparison = re.search(r'\*\*Bảng so sánh\*\*:\s*(.+?)(?:\n|$)', content)
        if comparison:
            cont['has_comparison_table'] = 'có' in comparison.group(1).lower()

        original = re.search(r'\*\*Hình ảnh.*?tự tạo\*\*:\s*(.+?)(?:\n|$)', content)
        if original:
            cont['has_original_media'] = 'có' in original.group(1).lower()

        uvp_score = re.search(r'\*\*Đánh giá UVP\*\*:\s*(\d+\.?\d*)/10', content)
        if uvp_score:
            cont['uvp_score'] = float(uvp_score.group(1))

        # 6. FAQ
        has_faq = re.search(r'\*\*Có phần FAQ\*\*:\s*(Có|Không)', content)
        if has_faq:
            cont['has_faq'] = (has_faq.group(1) == 'Có')

        faq_score = re.search(r'### 6\. FAQ.*?\*\*Đánh giá\*\*:\s*(\d+\.?\d*)/10', content, re.DOTALL)
        if faq_score:
            cont['faq_score'] = float(faq_score.group(1))

        # 7. CTA
        cta = re.search(r'\*\*CTA chính\*\*:\s*(.+?)(?:\n|$)', content)
        if cta:
            cont['main_cta'] = cta.group(1).strip()

        cta_score = re.search(r'### 7\. Call.*?\*\*Đánh giá\*\*:\s*(\d+\.?\d*)/10', content, re.DOTALL)
        if cta_score:
            cont['cta_effectiveness_score'] = float(cta_score.group(1))

    def _parse_section_c(self, content, on_page):
        """Parse Section C: UX"""

        # Speed
        speed_rating = re.search(r'Tốc độ.*?:\s*Dự đoán\s*(\w+)', content)
        if speed_rating:
            on_page['speed_rating'] = speed_rating.group(1).lower()

        speed_score = re.search(r'### 1\. Tốc độ.*?Đánh giá.*?:\s*(\d+\.?\d*)/10', content, re.DOTALL)
        if speed_score:
            on_page['speed_score'] = float(speed_score.group(1))

        # Design
        design_score = re.search(r'Đánh giá chuyên nghiệp.*?:\s*(\d+\.?\d*)/10', content)
        if design_score:
            on_page['design_professional_score'] = float(design_score.group(1))

        # Engagement
        engagement_score = re.search(r'Đánh giá khả năng engagement.*?:\s*(\d+\.?\d*)/10', content)
        if engagement_score:
            on_page['interaction_engagement_score'] = float(engagement_score.group(1))

    def _parse_section_d(self, content, cont):
        """Parse Section D: Strategic Summary"""

        # Strengths
        strengths_section = re.search(r'### 1\. Điểm mạnh.*?\n(.*?)(?:### 2\.|$)', content, re.DOTALL)
        if strengths_section:
            strengths = re.findall(r'\d+\.\s*\*\*(.+?)\*\*(?::|-)\s*(.+?)(?:\n|$)', strengths_section.group(1))
            for i, (title, desc) in enumerate(strengths[:5], 1):
                cont[f'strength_{i}'] = f"{title.strip()}: {desc.strip()}"

        # Weaknesses
        weaknesses_section = re.search(r'### 2\. Điểm yếu.*?\n(.*?)(?:### 3\.|$)', content, re.DOTALL)
        if weaknesses_section:
            weaknesses = re.findall(r'\d+\.\s*\*\*(.+?)\*\*(?::|-)\s*(.+?)(?:\n|$)', weaknesses_section.group(1))
            for i, (title, desc) in enumerate(weaknesses[:5], 1):
                cont[f'weakness_{i}'] = f"{title.strip()}: {desc.strip()}"

        # Opportunities
        opportunities_section = re.search(r'### 3\. Cơ hội.*?\n(.*?)(?:### 4\.|$)', content, re.DOTALL)
        if opportunities_section:
            opportunities = re.findall(r'\d+\.\s*\*\*(.+?)\*\*(?::|-)\s*(.+?)(?:\n|$)', opportunities_section.group(1))
            for i, (title, desc) in enumerate(opportunities[:5], 1):
                cont[f'opportunity_{i}'] = f"{title.strip()}: {desc.strip()}"

    def save_to_database(self, data):
        """Lưu vào database"""

        on_page = data['on_page']
        content = data['content']

        # Extract base URL
        full_url = on_page.get('url')
        base_url = self.extract_base_url(full_url)

        # Lấy people_also_search từ CSV data (theo keyword)
        keyword = on_page.get('keyword')
        people_also_search = self.csv_data.get(keyword, [])

        # Insert vào table seo_on_page với tất cả fields
        self.cursor.execute("""
            INSERT INTO seo_on_page (
                url, base_url, keyword, rank,
                title_tag_content, title_tag_length, title_tag_keyword_position,
                title_tag_has_number, title_tag_separator, title_tag_ctr_score,
                meta_desc_content, meta_desc_length, meta_desc_has_keywords,
                meta_desc_structure, meta_desc_persuasion_score,
                url_structure, url_has_keyword, url_score,
                h1_content, h1_matches_title, h1_has_keyword,
                h2_list, h2_count, h3_count, heading_structure_score,
                image_count, image_filename_analysis, image_alt_text_analysis,
                image_type, image_quality_score,
                internal_links_count, internal_links_destinations,
                internal_anchor_text_analysis, internal_links_score,
                external_links_count, external_links_sources,
                external_quality_score, external_has_target_blank,
                speed_rating, speed_score,
                design_professional_score,
                interaction_engagement_score,
                overall_seo_score, overall_explanation,
                full_report_md, people_also_search, article_content
            ) VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            ) RETURNING id
        """, (
            full_url, base_url, keyword, on_page.get('rank'),
            on_page.get('title_tag_content'), on_page.get('title_tag_length'),
            on_page.get('title_tag_keyword_position'), on_page.get('title_tag_has_number'),
            on_page.get('title_tag_separator'), on_page.get('title_tag_ctr_score'),
            on_page.get('meta_desc_content'), on_page.get('meta_desc_length'),
            on_page.get('meta_desc_has_keywords'), on_page.get('meta_desc_structure'),
            on_page.get('meta_desc_persuasion_score'),
            on_page.get('url_structure'), on_page.get('url_has_keyword'), on_page.get('url_score'),
            on_page.get('h1_content'), on_page.get('h1_matches_title'), on_page.get('h1_has_keyword'),
            Json(on_page.get('h2_list', [])), on_page.get('h2_count'),
            on_page.get('h3_count'), on_page.get('heading_structure_score'),
            on_page.get('image_count'), on_page.get('image_filename_analysis'),
            on_page.get('image_alt_text_analysis'), on_page.get('image_type'),
            on_page.get('image_quality_score'),
            on_page.get('internal_links_count'), on_page.get('internal_links_destinations'),
            on_page.get('internal_anchor_text_analysis'), on_page.get('internal_links_score'),
            on_page.get('external_links_count'), on_page.get('external_links_sources'),
            on_page.get('external_quality_score'), on_page.get('external_has_target_blank'),
            on_page.get('speed_rating'), on_page.get('speed_score'),
            on_page.get('design_professional_score'),
            on_page.get('interaction_engagement_score'),
            on_page.get('overall_seo_score'), on_page.get('overall_explanation'),
            on_page.get('full_report_md'), Json(people_also_search), on_page.get('article_content')
        ))

        seo_id = self.cursor.fetchone()[0]

        # Insert vào table contents với tất cả fields
        self.cursor.execute("""
            INSERT INTO contents (
                seo_on_page_id,
                main_keyword, lsi_keywords, keyword_in_first_100_words, keyword_density,
                word_count, content_length_rating, topic_coverage,
                has_bullet_points, has_numbered_list, has_bold_italic, has_blockquote,
                paragraph_length, readability_score,
                content_type, search_intent, intent_match_score,
                unique_value_proposition, has_comparison_table, has_original_media, uvp_score,
                has_faq, faq_score,
                main_cta, cta_effectiveness_score,
                strength_1, strength_2, strength_3, strength_4, strength_5,
                weakness_1, weakness_2, weakness_3, weakness_4, weakness_5,
                opportunity_1, opportunity_2, opportunity_3, opportunity_4, opportunity_5
            ) VALUES (
                %s,
                %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s,
                %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
        """, (
            seo_id,
            content.get('main_keyword'), Json(content.get('lsi_keywords', [])),
            content.get('keyword_in_first_100_words'), content.get('keyword_density'),
            content.get('word_count'), content.get('content_length_rating'),
            Json(content.get('topic_coverage', [])),
            content.get('has_bullet_points'), content.get('has_numbered_list'),
            content.get('has_bold_italic'), content.get('has_blockquote'),
            content.get('paragraph_length'), content.get('readability_score'),
            content.get('content_type'), content.get('search_intent'), content.get('intent_match_score'),
            content.get('unique_value_proposition'), content.get('has_comparison_table'),
            content.get('has_original_media'), content.get('uvp_score'),
            content.get('has_faq'), content.get('faq_score'),
            content.get('main_cta'), content.get('cta_effectiveness_score'),
            content.get('strength_1'), content.get('strength_2'), content.get('strength_3'),
            content.get('strength_4'), content.get('strength_5'),
            content.get('weakness_1'), content.get('weakness_2'), content.get('weakness_3'),
            content.get('weakness_4'), content.get('weakness_5'),
            content.get('opportunity_1'), content.get('opportunity_2'), content.get('opportunity_3'),
            content.get('opportunity_4'), content.get('opportunity_5')
        ))

        self.conn.commit()
        return seo_id

    def close(self):
        """Đóng kết nối"""
        self.cursor.close()
        self.conn.close()


def main():
    """Main function"""

    # Database config from environment
    DB_CONFIG = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': int(os.getenv('DB_PORT', 5455)),
        'database': os.getenv('DB_NAME', 'seo_analysis'),
        'user': os.getenv('DB_USER', 'seouser'),
        'password': os.getenv('DB_PASSWORD', 'seopass123')
    }

    print("="*70)
    print("💾 SAVE SEO ANALYSIS TO DATABASE")
    print("="*70)

    # Connect to database
    try:
        saver = SEODatabaseSaver(DB_CONFIG)
    except Exception as e:
        print(f"\n❌ Không thể kết nối database: {e}")
        print("\nHãy chạy: docker-compose up -d")
        sys.exit(1)

    # Load CSV data trước (để lấy people_also_search)
    saver.load_csv_data()

    # Tìm tất cả báo cáo .md
    reports = glob.glob('analysis_reports/*.md')

    if not reports:
        print("\n⚠️ Không tìm thấy báo cáo .md trong 'analysis_reports/'")
        sys.exit(1)

    print(f"\n📊 Tìm thấy {len(reports)} báo cáo")
    print("")

    success_count = 0
    error_count = 0
    deleted_files = []

    # Import PDF generator
    from app.services.pdf_generator import pdf_generator

    saved_ids = []  # Track IDs để export PDF

    # Parse và lưu từng báo cáo
    for report_file in reports:
        try:
            data = saver.parse_markdown_report(report_file)
            seo_id = saver.save_to_database(data)
            print(f"  ✓ Đã lưu vào DB với ID: {seo_id}")
            success_count += 1
            saved_ids.append((seo_id, data))

            # Xóa file .md sau khi lưu thành công
            os.remove(report_file)
            deleted_files.append(report_file)
            print(f"  🗑️  Đã xóa file: {os.path.basename(report_file)}")
        except Exception as e:
            print(f"  ✗ Lỗi: {e}")
            error_count += 1
            # Rollback transaction để tiếp tục với file tiếp theo
            try:
                saver.conn.rollback()
            except:
                pass

    saver.close()

    # Export PDF cho tất cả báo cáo vừa lưu
    pdf_exported = []
    if saved_ids:
        print(f"\n📄 Đang xuất PDF cho {len(saved_ids)} báo cáo...")
        for seo_id, data in saved_ids:
            try:
                keyword = data['on_page'].get('keyword', 'unknown')
                # Tạo tên thư mục an toàn từ keyword
                safe_keyword = "".join(c if c.isalnum() or c in ' -_' else '_' for c in keyword).strip()
                safe_keyword = safe_keyword.replace(' ', '_')

                # Tạo thư mục pdf/{keyword}
                pdf_dir = f"pdf/{safe_keyword}"
                os.makedirs(pdf_dir, exist_ok=True)

                analysis_data = {
                    'keyword': keyword,
                    'url': data['on_page'].get('url', ''),
                    'rank': data['on_page'].get('rank', 0),
                    'full_report_md': data['on_page'].get('full_report_md', ''),
                    'article_content': data['on_page'].get('article_content', '')
                }
                pdf_buffer = pdf_generator.generate_analysis_pdf(analysis_data)

                # Lưu PDF với tên rank_id.pdf
                rank = data['on_page'].get('rank', 0)
                pdf_filename = f"{pdf_dir}/rank{rank}_{seo_id}.pdf"
                with open(pdf_filename, 'wb') as f:
                    f.write(pdf_buffer.read())
                print(f"  📄 Đã xuất PDF: {pdf_filename}")
                pdf_exported.append(pdf_filename)
            except Exception as e:
                print(f"  ⚠️ Lỗi xuất PDF cho ID {seo_id}: {e}")

    print("\n" + "="*70)
    print(f"✅ Hoàn tất! Thành công: {success_count} | Lỗi: {error_count}")
    if deleted_files:
        print(f"🗑️  Đã xóa {len(deleted_files)} file markdown")
    if pdf_exported:
        print(f"📄 Đã xuất {len(pdf_exported)} file PDF vào thư mục 'pdf/{safe_keyword}/'")
    print("="*70)
    print("\n💡 Truy cập pgAdmin: http://localhost:5050")
    print("   Email: admin@seoanalysis.com")
    print("   Password: admin123")


# ============================================================================
# Helper functions for API import
# ============================================================================

# Default database config from environment
_DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 5455)),
    'database': os.getenv('DB_NAME', 'seo_analysis'),
    'user': os.getenv('DB_USER', 'seouser'),
    'password': os.getenv('DB_PASSWORD', 'seopass123')
}

def parse_analysis_file(markdown_path: str) -> tuple:
    """
    Parse markdown analysis file and return seo_data, content_data

    Args:
        markdown_path: Path to markdown file

    Returns:
        (seo_data, content_data) tuple
    """
    saver = SEODatabaseSaver(_DB_CONFIG)
    try:
        data = saver.parse_markdown_report(markdown_path)
        seo_data = data.get('on_page', {})
        content_data = data.get('content', {})
        return seo_data, content_data
    finally:
        saver.close()


def save_to_database(seo_data: dict, content_data: dict) -> int:
    """
    Save parsed data to database

    Args:
        seo_data: SEO on-page data
        content_data: Content analysis data

    Returns:
        seo_on_page_id
    """
    saver = SEODatabaseSaver(_DB_CONFIG)
    try:
        data = {
            'on_page': seo_data,
            'content': content_data
        }
        seo_id = saver.save_to_database(data)
        return seo_id
    finally:
        saver.close()


if __name__ == '__main__':
    main()
