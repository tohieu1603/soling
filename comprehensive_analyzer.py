#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive URL Analyzer - Phân tích chi tiết từng website theo template chuyên nghiệp
"""

import csv
import os
import requests
from bs4 import BeautifulSoup
from openai import OpenAI
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class ComprehensiveAnalyzer:
    """Phân tích chi tiết website theo template A-B-C-D"""

    def __init__(self, api_key, output_dir='analysis_reports'):
        """
        Khởi tạo analyzer

        Args:
            api_key: DeepSeek API key
            output_dir: Thư mục lưu báo cáo
        """
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com"
        )
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def crawl_url(self, url):
        """
        Crawl và parse HTML của URL

        Args:
            url: URL cần crawl

        Returns:
            Dict chứa thông tin đã parse
        """
        try:
            print(f"    📥 Đang crawl: {url}")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            response = requests.get(url, headers=headers, timeout=15)
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, 'html.parser')

            # Parse HTML structure
            data = {
                'url': url,
                'title_tag': '',
                'title_length': 0,
                'meta_desc': '',
                'meta_length': 0,
                'h1': [],
                'h2': [],
                'h3': [],
                'images': [],
                'internal_links': [],
                'external_links': [],
                'text_sample': '',
                'word_count': 0,
                'has_faq': False
            }

            # Title tag
            title = soup.find('title')
            if title:
                data['title_tag'] = title.get_text(strip=True)
                data['title_length'] = len(data['title_tag'])

            # Meta description
            meta_desc = soup.find('meta', attrs={'name': 'description'}) or soup.find('meta', attrs={'property': 'og:description'})
            if meta_desc:
                data['meta_desc'] = meta_desc.get('content', '')
                data['meta_length'] = len(data['meta_desc'])

            # Headings
            for h1 in soup.find_all('h1'):
                text = h1.get_text(strip=True)
                if text:
                    data['h1'].append(text)

            for h2 in soup.find_all('h2'):
                text = h2.get_text(strip=True)
                if text and len(text) > 3:
                    data['h2'].append(text)

            for h3 in soup.find_all('h3'):
                text = h3.get_text(strip=True)
                if text and len(text) > 3:
                    data['h3'].append(text)

            # Images (top 15)
            for img in soup.find_all('img')[:15]:
                img_data = {
                    'src': img.get('src', '')[:100],
                    'alt': img.get('alt', ''),
                    'title': img.get('title', '')
                }
                if img_data['src']:
                    data['images'].append(img_data)

            # Links
            try:
                domain = url.split('/')[2]
            except:
                domain = url

            for link in soup.find_all('a', href=True)[:50]:  # Limit 50 links
                href = link.get('href', '')
                text = link.get_text(strip=True)[:100]

                if not href or href.startswith('#'):
                    continue

                if domain in href or href.startswith('/'):
                    data['internal_links'].append({'url': href[:150], 'text': text})
                elif href.startswith('http'):
                    data['external_links'].append({'url': href[:150], 'text': text})

            # Text content - lấy TOÀN BỘ nội dung bài viết
            for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
                element.decompose()

            text = soup.get_text(separator=' ', strip=True)
            data['word_count'] = len(text.split())
            data['text_sample'] = text[:3000]  # Lấy 3000 ký tự đầu cho preview
            data['full_content'] = text  # TOÀN BỘ nội dung bài viết

            # Check FAQ
            faq_keywords = ['câu hỏi thường gặp', 'faq', 'q&a', 'hỏi đáp']
            text_lower = text.lower()
            data['has_faq'] = any(kw in text_lower for kw in faq_keywords)

            print(f"    ✓ Crawl thành công: {data['word_count']} từ, {len(data['h2'])} H2, {len(data['images'])} ảnh")
            return data

        except Exception as e:
            print(f"    ❌ Lỗi crawl: {e}")
            return None

    def create_analysis_prompt(self, url_data, keyword):
        """
        Tạo prompt phân tích chi tiết theo template A-B-C-D

        Args:
            url_data: Dict chứa dữ liệu đã crawl
            keyword: Từ khóa tìm kiếm

        Returns:
            String prompt
        """
        # Format danh sách H2, H3
        h2_list = '\n'.join([f"   - {h2}" for h2 in url_data['h2'][:20]])
        h3_list = '\n'.join([f"   - {h3}" for h3 in url_data['h3'][:20]])

        # Format images
        img_list = '\n'.join([f"   - Src: {img['src'][:80]}... | Alt: '{img['alt']}'" for img in url_data['images'][:10]])

        # Format links
        internal_sample = '\n'.join([f"   - {link['text'][:50]} → {link['url'][:80]}" for link in url_data['internal_links'][:10]])
        external_sample = '\n'.join([f"   - {link['text'][:50]} → {link['url'][:80]}" for link in url_data['external_links'][:8]])

        prompt = f"""
Bạn là chuyên gia SEO với 10 năm kinh nghiệm. Hãy phân tích CHI TIẾT website sau theo đúng template chuyên nghiệp.

═══════════════════════════════════════════════════════════════
THÔNG TIN WEBSITE CẦN PHÂN TÍCH
═══════════════════════════════════════════════════════════════

**URL**: {url_data['url']}
**Từ khóa đích**: "{keyword}"

**TITLE TAG**: {url_data['title_tag']}
(Độ dài: {url_data['title_length']} ký tự)

**META DESCRIPTION**: {url_data['meta_desc']}
(Độ dài: {url_data['meta_length']} ký tự)

**H1**: {', '.join(url_data['h1'])}

**CÁC THẺ H2** ({len(url_data['h2'])} headings):
{h2_list or '   (Không có H2)'}

**CÁC THẺ H3** ({len(url_data['h3'])} headings):
{h3_list or '   (Không có H3)'}

**HÌNH ẢNH** ({len(url_data['images'])} ảnh):
{img_list or '   (Không có ảnh)'}

**INTERNAL LINKS** ({len(url_data['internal_links'])} links - mẫu 10 link đầu):
{internal_sample or '   (Không có internal link)'}

**EXTERNAL LINKS** ({len(url_data['external_links'])} links - mẫu 8 link đầu):
{external_sample or '   (Không có external link)'}

**NỘI DUNG**: Tổng số từ: ~{url_data['word_count']} từ
**FAQ**: {'Có phần FAQ' if url_data['has_faq'] else 'Không có phần FAQ'}

**SAMPLE NỘI DUNG** (3000 ký tự đầu):
{url_data['text_sample']}

═══════════════════════════════════════════════════════════════
YÊU CẦU PHÂN TÍCH CHI TIẾT
═══════════════════════════════════════════════════════════════

Hãy phân tích theo ĐÚNG format sau (bắt buộc):

## A. PHÂN TÍCH KỸ THUẬT & ON-PAGE SEO

### 1. Thẻ Tiêu đề (Title Tag)
- Toàn bộ nội dung: [đã có ở trên]
- Độ dài: [đánh giá có phù hợp không, lý tưởng 50-60 ký tự]
- Vị trí từ khóa "{keyword}": [đầu/giữa/cuối hoặc không có]
- Có chứa số/năm/từ kích thích: [có/không - nếu có thì là gì]
- Ký tự phân cách: [có sử dụng |, -, >, : không]
- Đánh giá CTR: [mức độ hấp dẫn 1-10, giải thích tại sao]

### 2. Thẻ Mô tả (Meta Description)
- Toàn bộ nội dung: [đã có ở trên]
- Độ dài: [đánh giá có phù hợp không, lý tưởng 120-160 ký tự]
- Chứa từ khóa: [có/không - liệt kê nếu có]
- Cấu trúc: [có giới thiệu/điểm nổi bật/kêu gọi không]
- Đánh giá thuyết phục: [1-10, giải thích]

### 3. URL
- Cấu trúc: [đánh giá độ sạch sẽ, ngắn gọn]
- Chứa từ khóa: [có/không]
- Danh mục cha: [có sử dụng /blog/, /tin-tuc/ không]
- Đánh giá tổng thể: [1-10]

### 4. Heading Structure (H1, H2, H3)
- H1: [Phân tích: có trùng Title không? Chứa từ khóa? Đánh giá]
- H2 Analysis: [Liệt kê TOÀN BỘ H2 và phân tích:
  + Mỗi H2 có phải ý chính/câu hỏi/chủ đề con không?
  + Có logic, bao phủ toàn diện không?
  + Có match với intent tìm kiếm không?]
- H3 Analysis: [Phân tích H3 có bổ trợ cho H2 không]
- Đánh giá cấu trúc tổng thể: [logic/rõ ràng/toàn diện hay không - 1-10]

### 5. Tối ưu hóa hình ảnh
- Tên file: [Phân tích các tên file - có chứa từ khóa không]
- Alt text: [Phân tích alt text - có mô tả chính xác và chứa từ khóa tự nhiên không]
- Loại ảnh: [Ảnh chụp màn hình/minh họa/infographic/gif?]
- Đánh giá chất lượng: [1-10]

### 6. Internal Linking
- Tổng số: {len(url_data['internal_links'])} links
- Liên kết đến: [Phân loại: bài liên quan/dịch vụ/trang chủ/pillar page]
- Anchor text: [Đa dạng không? Chứa từ khóa phù hợp không?]
- Đánh giá: [1-10, có chiến lược rõ ràng không]

### 7. External Linking
- Tổng số: {len(url_data['external_links'])} links
- Nguồn: [Wikipedia/chính phủ/blog uy tín/nghiên cứu?]
- Chất lượng nguồn: [Đánh giá 1-10]
- Target="_blank": [Có mở tab mới không - best practice]

---

## B. PHÂN TÍCH NỘI DUNG (CONTENT)

### 1. Từ khóa chính & LSI Keywords
- Từ khóa chính: [xác định rõ ràng]
- Từ khóa phụ/đồng nghĩa: [liệt kê các từ liên quan được dùng]
- Vị trí từ khóa: [có xuất hiện trong 100 từ đầu không]
- Mật độ: [ước lượng % - có tự nhiên không]

### 2. Độ dài & Độ sâu
- Số từ: ~{url_data['word_count']} từ
- Đánh giá độ dài: [ngắn/vừa/dài so với chủ đề]
- Độ phủ chủ đề: [Liệt kê TẤT CẢ các khía cạnh được đề cập.
  Ví dụ với "gạch nhựa giả đá": định nghĩa/ưu điểm/nhược điểm/giá/địa chỉ mua/so sánh/cách thi công...
  Phân tích xem đã cover đầy đủ chưa]

### 3. Cấu trúc & Định dạng
- Bullet points: [có/không - đánh giá hiệu quả]
- Numbered list: [có/không]
- In đậm/nghiêng: [có sử dụng highlight điểm quan trọng không]
- Blockquote: [có/không]
- Độ dài đoạn văn: [ngắn gọn hay dài dòng]
- Đánh giá khả năng đọc: [1-10]

### 4. Content Type & Intent Matching
- Loại content: [How-to/Listicle/Review/Comparison/What is/Commercial...]
- Intent: [Informational/Commercial/Transactional]
- Match với từ khóa "{keyword}": [Có khớp với intent tìm kiếm không - 1-10]

### 5. Unique Value Proposition
- Điểm độc nhất: [Gì khiến bài này nổi bật? Thông tin độc quyền/nghiên cứu/chuyên gia?]
- Bảng so sánh: [có/không]
- Hình ảnh/video tự tạo: [có/không]
- Đánh giá UVP: [1-10]

### 6. FAQ Section
- Có phần FAQ: {'Có' if url_data['has_faq'] else 'Không'}
- Nếu có: [Các câu hỏi có thực tế không? Có Schema FAQPage không?]
- Đánh giá: [1-10]

### 7. Call to Action
- CTA chính: [Kêu gọi gì? Comment/gọi điện/xem sản phẩm/đọc bài khác?]
- Đánh giá: [Tự nhiên/thuyết phục không - 1-10]

---

## C. PHÂN TÍCH TRẢI NGHIỆM NGƯỜI DÙNG (UX)

### 1. Tốc độ & Trải nghiệm
- Tốc độ: [Dự đoán: nhanh/trung bình/chậm dựa trên số ảnh, cấu trúc]
- Quảng cáo: [Có nhiều ads gây khó chịu không - dựa vào cấu trúc HTML]
- Đánh giá: [1-10]

### 2. Thiết kế & Bố cục
- Giao diện: [Dự đoán responsive mobile dựa trên cấu trúc]
- Khoảng cách: [Đoạn văn có thoáng không]
- Đánh giá chuyên nghiệp: [1-10]

### 3. Tính tương tác
- Yếu tố tương tác: [Comment section/social share buttons - có trong HTML không]
- Đánh giá khả năng engagement: [1-10]

---

## D. TỔNG KẾT & ĐÁNH GIÁ CHIẾN LƯỢC

### 1. Điểm mạnh chính (Top 3-5)
[Liệt kê cụ thể các điểm mạnh khiến bài này lên top. Ví dụ:
- Cấu trúc H2 cực kỳ logic, cover đủ 8 góc độ người dùng quan tâm
- Hình ảnh minh họa chi tiết với alt text tối ưu tốt
- Internal linking mạnh với 15 links đến pillar pages
- ...]

### 2. Điểm yếu chính (Top 3-5)
[Liệt kê cụ thể các điểm yếu/cơ hội cải thiện. Ví dụ:
- Title dài 72 ký tự, bị cắt trên SERP
- Thiếu section FAQ mặc dù có nhiều câu hỏi trong từ khóa
- External links toàn blog cá nhân, thiếu nguồn uy tín
- ...]

### 3. Cơ hội vượt mặt (Actionable)
[Đưa ra 3-5 hành động CỤ THỂ để vượt bài này. Ví dụ:
- Tạo 1 video so sánh thực tế 3-5 phút về [chủ đề]
- Viết thêm section "10 câu hỏi thường gặp" với Schema markup
- Bổ sung bảng giá cập nhật 2025 so với giá 2024
- Liên kết với 3 nguồn .gov hoặc nghiên cứu quốc tế uy tín
- ...]

### 4. Overall SEO Score
[Cho điểm tổng thể từ 1-10 và giải thích ngắn gọn]

═══════════════════════════════════════════════════════════════
QUAN TRỌNG:
- Phân tích TOÀN DIỆN, CHI TIẾT từng mục
- Dựa trên DỮ LIỆU THỰC tôi cung cấp ở trên
- Đưa ra INSIGHTS CỤ THỂ, không chung chung
- Format đẹp, dễ đọc với Markdown
═══════════════════════════════════════════════════════════════
"""
        return prompt

    def analyze_url(self, url, keyword, rank, title):
        """
        Phân tích 1 URL và tạo báo cáo chi tiết

        Args:
            url: URL cần phân tích
            keyword: Từ khóa đích
            rank: Thứ hạng
            title: Tiêu đề từ Google SERP

        Returns:
            Path đến file báo cáo
        """
        print(f"\n[Rank #{rank}] {title[:60]}...")

        # Crawl URL
        url_data = self.crawl_url(url)
        if not url_data:
            return None

        # Tạo prompt
        prompt = self.create_analysis_prompt(url_data, keyword)

        # Gọi DeepSeek API
        try:
            print(f"    🤖 Đang phân tích với DeepSeek AI...")
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "Bạn là chuyên gia SEO hàng đầu Việt Nam với 10 năm kinh nghiệm. Phân tích chi tiết, chuyên sâu, đưa ra insights cụ thể dựa trên dữ liệu thực."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.4,
                max_tokens=4000
            )

            analysis = response.choices[0].message.content

            # Lưu báo cáo
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            safe_title = "".join(c for c in title[:50] if c.isalnum() or c in (' ', '_', '-')).strip()
            filename = f"{self.output_dir}/Rank{rank}_{safe_title}_{timestamp}.md"

            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"# Phân tích SEO Chi tiết - Rank #{rank}\n\n")
                f.write(f"**URL**: {url}\n")
                f.write(f"**Từ khóa**: {keyword}\n")
                f.write(f"**Ngày phân tích**: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")
                f.write("---\n\n")
                f.write(analysis)
                # Lưu nội dung bài viết gốc
                f.write("\n\n---\n\n")
                f.write("## NỘI DUNG BÀI VIẾT GỐC\n\n")
                f.write(url_data.get('full_content', ''))

            print(f"    ✅ Đã lưu báo cáo: {filename}")
            return filename

        except Exception as e:
            print(f"    ❌ Lỗi phân tích: {e}")
            return None

    def analyze_from_csv(self, csv_file):
        """
        Đọc CSV và phân tích tất cả URLs

        Args:
            csv_file: File CSV từ google_search_tool

        Returns:
            List các file báo cáo đã tạo
        """
        print("="*70)
        print("🔍 COMPREHENSIVE SEO ANALYSIS - PHÂN TÍCH CHI TIẾT")
        print("="*70)

        # Đọc CSV
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            urls = list(reader)

        if not urls:
            print("❌ Không có URLs trong file CSV!")
            return []

        keyword = urls[0].get('Keyword', 'N/A')
        print(f"\n📌 Từ khóa: {keyword}")
        print(f"📊 Tổng số URLs: {len(urls)}")
        print(f"📁 Thư mục báo cáo: {self.output_dir}/")
        print("")

        # Phân tích từng URL
        reports = []
        for url_data in urls:
            try:
                report = self.analyze_url(
                    url=url_data['URL'],
                    keyword=keyword,
                    rank=url_data['Rank'],
                    title=url_data['Title']
                )
                if report:
                    reports.append(report)
            except KeyboardInterrupt:
                print("\n⚠️ Người dùng dừng phân tích")
                break
            except Exception as e:
                print(f"    ❌ Lỗi: {e}")
                continue

        print("\n" + "="*70)
        print(f"✅ HOÀN TẤT! Đã tạo {len(reports)}/{len(urls)} báo cáo")
        print("="*70)

        return reports


def main():
    """Test function"""
    API_KEY = os.getenv('DEEPSEEK_API_KEY')

    print("="*70)
    print("COMPREHENSIVE URL ANALYZER")
    print("="*70)

    csv_file = input("\nNhập đường dẫn file CSV kết quả tìm kiếm: ").strip()

    if not os.path.exists(csv_file):
        print(f"❌ Không tìm thấy file: {csv_file}")
        return

    analyzer = ComprehensiveAnalyzer(api_key=API_KEY)
    reports = analyzer.analyze_from_csv(csv_file)

    if reports:
        print(f"\n✨ Mở thư mục '{analyzer.output_dir}' để xem các báo cáo chi tiết!")


if __name__ == '__main__':
    main()
