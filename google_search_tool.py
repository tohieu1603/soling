#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Google Search SEO Tool
Tìm kiếm từ khóa trên Google và lưu kết quả vào CSV
"""

import time
import csv
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup


class GoogleSearchTool:
    """Tool để tìm kiếm Google và lưu kết quả vào CSV"""

    def __init__(self, output_dir='results'):
        """
        Khởi tạo tool

        Args:
            output_dir: Thư mục lưu file CSV kết quả
        """
        self.output_dir = output_dir
        self.driver = None

    def setup_driver(self):
        """Thiết lập Selenium WebDriver với chế độ ẩn danh"""
        chrome_options = Options()

        # Chế độ ẩn danh (Incognito)
        chrome_options.add_argument('--incognito')

        # Các tùy chọn khác
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--start-maximized')

        # User agent giống người dùng thật
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

        # Tắt các thông báo automation
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # Sử dụng ChromeDriver từ Homebrew (fix lỗi treo khi dùng ChromeDriverManager)
        import os
        import glob

        # Tìm ChromeDriver từ Homebrew
        homebrew_path = "/opt/homebrew/Caskroom/chromedriver/*/chromedriver-mac-arm64/chromedriver"
        chromedriver_paths = glob.glob(homebrew_path)

        if chromedriver_paths:
            driver_path = chromedriver_paths[0]
            print(f"Sử dụng ChromeDriver: {driver_path}")
        else:
            raise FileNotFoundError(
                "Không tìm thấy ChromeDriver từ Homebrew!\n"
                "Vui lòng cài đặt: brew install --cask chromedriver"
            )

        service = Service(driver_path)
        self.driver = webdriver.Chrome(service=service, options=chrome_options)

        # Ẩn dấu hiệu webdriver
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

    def setup_output_dir(self):
        """Tạo thư mục lưu kết quả nếu chưa có"""
        import os
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"Đã tạo thư mục: {self.output_dir}")

    def close(self):
        """Đóng WebDriver"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

    def extract_people_also_search(self):
        """
        Trích xuất phần 'People also search for' từ Google SERP

        Returns:
            List các từ khóa gợi ý: ["keyword 1", "keyword 2", ...]
        """
        try:
            people_also_search = []

            # Tìm section "People also search for"
            # Google có nhiều format khác nhau:
            # 1. class="oIk2Cb" - Container chính
            # 2. class="dg6jd" - Text của suggestion
            # 3. class="ngTNl" - Link của suggestion

            try:
                # Method 1: Tìm theo container oIk2Cb
                pas_container = self.driver.find_elements(By.XPATH,
                    "//div[@class='oIk2Cb']//span[@class='dg6jd JGD2rd'] | " +
                    "//div[contains(@class, 'oIk2Cb')]//span[contains(@class, 'dg6jd')]"
                )

                if pas_container:
                    for elem in pas_container:
                        text = elem.text.strip()
                        if text:
                            people_also_search.append(text)

                    print(f"\n✅ Tìm thấy {len(people_also_search)} gợi ý 'People also search for'")
                    for idx, suggestion in enumerate(people_also_search, 1):
                        print(f"  {idx}. {suggestion}")
                else:
                    print("\n⚠️ Không tìm thấy 'People also search for' trên trang này")

            except Exception as e:
                print(f"\n⚠️ Không thể trích xuất 'People also search for': {e}")

            return people_also_search

        except Exception as e:
            print(f"Lỗi khi extract people_also_search: {e}")
            return []

    def search_google(self, keyword, num_results=5):
        """
        Tìm kiếm từ khóa trên Google như người dùng thật

        Args:
            keyword: Từ khóa cần tìm
            num_results: Số lượng kết quả cần lấy (mặc định 5)

        Returns:
            List các dict chứa thông tin kết quả tìm kiếm
        """
        print(f"Đang tìm kiếm: {keyword}")

        try:
            # Mở trang Google.com
            print("Đang mở Google...")
            self.driver.get("https://www.google.com")
            time.sleep(2)

            # Tìm ô search và nhập từ khóa
            print(f"Đang nhập từ khóa: {keyword}")
            search_box = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.NAME, "q"))
            )

            # XÓA nội dung cũ trong search box (quan trọng khi search nhiều keywords)
            search_box.clear()
            time.sleep(0.5)

            # Nhập toàn bộ từ khóa từng ký tự
            for char in keyword:
                search_box.send_keys(char)
                time.sleep(0.3)  # Delay giữa các ký tự

            # Đợi gợi ý xuất hiện
            time.sleep(1.5)

            # Nhấn Enter để tìm kiếm
            print("Đang thực hiện tìm kiếm...")
            search_box.submit()

            # Đợi kết quả tải (tăng thời gian để đảm bảo ads load xong)
            print("Đợi trang tải hoàn toàn (bao gồm ads)...")
            time.sleep(8)

            # Scroll xuống cuối để load tất cả kết quả
            print("Đang scroll để load kết quả...")
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)

            # Scroll lại lên đầu để parse results
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)

            # Parse HTML - thử nhiều cách
            results = []
            count = 0

            # Lấy kết quả organic (không phải ads)
            try:
                # Đợi các kết quả xuất hiện
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "h3"))
                )

                # Lấy tất cả các link có h3 (bao gồm cả ads và organic)
                all_links = self.driver.find_elements(By.XPATH, "//h3/ancestor::a")

                print(f"Tìm thấy {len(all_links)} link, đang phân loại ads và organic...")

                for link_elem in all_links:
                    if count >= num_results:
                        break

                    try:
                        # Kiểm tra xem có phải quảng cáo không
                        is_ad = False
                        ad_reason = ""  # Lý do xác định là ad (để debug)

                        try:
                            # Phương pháp 1: Kiểm tra data-text-ad="1" (quan trọng nhất!)
                            try:
                                # Tìm bất kỳ ancestor nào có data-text-ad="1"
                                ad_marker = link_elem.find_element(By.XPATH, "./ancestor::*[@data-text-ad='1']")
                                if ad_marker:
                                    is_ad = True
                                    ad_reason = "data-text-ad=1"
                            except:
                                pass

                            # Phương pháp 2: Kiểm tra ancestor có ID của ads
                            if not is_ad:
                                ad_parent = link_elem.find_elements(By.XPATH,
                                    "./ancestor::*[@id='tads'] | " +
                                    "./ancestor::*[@id='bottomads'] | " +
                                    "./ancestor::*[@id='tvcap']"
                                )
                                if ad_parent:
                                    is_ad = True
                                    ad_reason = "ancestor ID (tads/bottomads)"

                            # Phương pháp 3: Tìm parent div có class="uEierd" (chứa ads section)
                            if not is_ad:
                                try:
                                    ueierd_parent = link_elem.find_element(By.XPATH, "./ancestor::div[contains(@class, 'uEierd')]")
                                    if ueierd_parent:
                                        is_ad = True
                                        ad_reason = "inside uEierd section"
                                except:
                                    pass

                            # Phương pháp 4: Tìm badge "Quảng cáo" hoặc "Được tài trợ" trong parent
                            if not is_ad:
                                try:
                                    # Lấy parent div chứa kết quả này
                                    parent_div = link_elem.find_element(By.XPATH, "./ancestor::div[contains(@class, 'g') or @data-snc or @data-hveid][1]")

                                    # Lấy toàn bộ text của parent để tìm
                                    parent_text = parent_div.text

                                    # Tìm span hoặc div chứa badge ads
                                    ad_badges = parent_div.find_elements(By.XPATH,
                                        ".//*[contains(text(), 'Quảng cáo') or " +
                                        "contains(text(), 'Được tài trợ') or " +
                                        "contains(text(), 'Kết quả được tài trợ') or " +
                                        "contains(text(), 'Sponsored') or " +
                                        "contains(@class, 'ad-attribution')]")

                                    if ad_badges:
                                        is_ad = True
                                        ad_reason = f"badge text ({ad_badges[0].text})"
                                    # Kiểm tra trong text tổng thể
                                    elif 'Quảng cáo' in parent_text or 'Được tài trợ' in parent_text or 'Sponsored' in parent_text or 'Kết quả được tài trợ' in parent_text:
                                        is_ad = True
                                        ad_reason = "parent text contains ad marker"
                                except:
                                    pass


                        except Exception as e:
                            pass

                        # Lấy URL
                        url = link_elem.get_attribute('href')

                        # Bỏ qua các link không hợp lệ
                        if not url or url.startswith('/search') or url.startswith('#'):
                            continue

                        # Bỏ qua link google nội bộ NHƯNG GIỮ LẠI ads links (/aclk)
                        if 'google.com' in url and '/aclk' not in url:
                            # Bỏ qua google.com links trừ ads
                            if any(x in url for x in ['/search', 'translate.google.com', 'support.google', 'play.google.com', 'accounts.google', 'maps.google']):
                                continue

                        # Lấy title từ h3
                        try:
                            title_elem = link_elem.find_element(By.TAG_NAME, "h3")
                            title = title_elem.text
                        except:
                            continue

                        if not title:
                            continue

                        # Lấy description
                        description = ''
                        try:
                            parent = link_elem.find_element(By.XPATH, "./ancestor::div[contains(@class, 'g') or @data-snc or @data-hveid]")
                            desc_elems = parent.find_elements(By.XPATH, ".//div[@data-sncf='1'] | .//div[contains(@class, 'VwiC3b')] | .//span[contains(@class, 'aCOpRe')]")
                            if desc_elems:
                                description = desc_elems[0].text
                        except:
                            pass

                        count += 1
                        results.append({
                            'rank': count,
                            'title': title,
                            'url': url,
                            'description': description,
                            'is_ad': 'Được tài trợ (Ads)' if is_ad else 'Kết quả tự nhiên (Organic)'
                        })
                        ad_label = f" [🎯 ĐƯỢC TÀI TRỢ/ADS - {ad_reason}]" if is_ad else " [✓ Organic]"
                        print(f"{count}. {title[:50]}...")
                        print(f"    URL: {url[:80]}...")
                        print(f"    Type: {ad_label}")

                    except Exception as e:
                        continue

            except Exception as e:
                print(f"Lỗi khi parse kết quả: {e}")

            # Thống kê ads vs organic
            ads_count = sum(1 for r in results if r['is_ad'] == 'Được tài trợ (Ads)')
            organic_count = sum(1 for r in results if r['is_ad'] == 'Kết quả tự nhiên (Organic)')
            print(f"\n📊 Thống kê: {ads_count} Ads | {organic_count} Organic | Tổng: {len(results)}")

            # Crawl "People also search for" / "People Also Ask"
            people_also_search = self.extract_people_also_search()

            # Thêm vào metadata (sẽ lưu riêng trong CSV)
            return {
                'results': results,
                'people_also_search': people_also_search
            }

        except Exception as e:
            print(f"Lỗi khi tìm kiếm: {e}")
            return []

    def save_to_csv(self, keyword, search_data):
        """
        Lưu kết quả vào file CSV (single keyword)

        Args:
            keyword: Từ khóa đã tìm
            search_data: Dict {results, people_also_search} hoặc List (legacy)
        """
        try:
            # Handle cả dict mới và list cũ (backward compatible)
            if isinstance(search_data, dict):
                results = search_data.get('results', [])
                people_also_search = search_data.get('people_also_search', [])
            else:
                # Legacy format (list)
                results = search_data
                people_also_search = []

            # Chuyển people_also_search thành string
            pas_str = '; '.join(people_also_search) if people_also_search else ''

            # Tạo tên file với timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_keyword = "".join(c for c in keyword if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_keyword = safe_keyword.replace(' ', '_')
            filename = f"{self.output_dir}/{safe_keyword}_{timestamp}.csv"

            # Ghi vào file CSV
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['Keyword', 'Rank', 'Title', 'URL', 'Description', 'Type', 'People_Also_Search']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

                # Ghi header
                writer.writeheader()

                # Ghi dữ liệu
                for result in results:
                    writer.writerow({
                        'Keyword': keyword,
                        'Rank': result['rank'],
                        'Title': result['title'],
                        'URL': result['url'],
                        'Description': result['description'],
                        'Type': result['is_ad'],
                        'People_Also_Search': pas_str
                    })

            print(f"\nĐã lưu {len(results)} kết quả vào file: {filename}")
            return filename

        except Exception as e:
            print(f"Lỗi khi lưu vào CSV: {e}")
            return None

    def save_batch_to_csv(self, batch_results, batch_name="batch"):
        """
        Lưu tất cả kết quả từ nhiều keywords vào 1 file CSV

        Args:
            batch_results: List of {keyword, results, people_also_search}
            batch_name: Tên batch (optional)

        Returns:
            filename: Đường dẫn file CSV
        """
        try:
            # Tạo tên file với timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.output_dir}/{batch_name}_{timestamp}.csv"

            # Ghi vào file CSV
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['Keyword', 'Rank', 'Title', 'URL', 'Description', 'Type', 'People_Also_Search']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

                # Ghi header
                writer.writeheader()

                # Ghi dữ liệu từ tất cả keywords
                total_urls = 0
                for item in batch_results:
                    keyword = item['keyword']
                    search_data = item['search_data']

                    # Handle cả dict mới và list cũ (backward compatible)
                    if isinstance(search_data, dict):
                        results = search_data.get('results', [])
                        people_also_search = search_data.get('people_also_search', [])
                    else:
                        # Legacy format (list)
                        results = search_data
                        people_also_search = []

                    # Chuyển people_also_search thành string để lưu CSV
                    pas_str = '; '.join(people_also_search) if people_also_search else ''

                    for result in results:
                        writer.writerow({
                            'Keyword': keyword,
                            'Rank': result['rank'],
                            'Title': result['title'],
                            'URL': result['url'],
                            'Description': result['description'],
                            'Type': result['is_ad'],
                            'People_Also_Search': pas_str
                        })
                        total_urls += 1

            print(f"\n✅ Đã lưu {total_urls} URLs từ {len(batch_results)} keywords vào: {filename}")
            return filename

        except Exception as e:
            print(f"❌ Lỗi khi lưu batch CSV: {e}")
            return None

    def analyze_with_deepseek(self, csv_file, keyword):
        """
        Phân tích URLs bằng DeepSeek AI ngay sau khi tìm kiếm

        Args:
            csv_file: File CSV vừa tạo
            keyword: Từ khóa tìm kiếm
        """
        try:
            from openai import OpenAI

            print(f"\n{'='*60}")
            print("🤖 BẮT ĐẦU PHÂN TÍCH VỚI DEEPSEEK AI")
            print(f"{'='*60}")

            # Khởi tạo DeepSeek client
            DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY')
            client = OpenAI(
                api_key=DEEPSEEK_API_KEY,
                base_url="https://api.deepseek.com"
            )

            # Đọc CSV
            urls_data = []
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    urls_data.append(row)

            # Tạo file output
            base_name = csv_file.replace('.csv', '')
            analysis_file = f"{base_name}_analysis.csv"

            # Phân tích từng URL
            analysis_results = []
            total = len(urls_data)

            for idx, url_data in enumerate(urls_data, 1):
                print(f"\n[{idx}/{total}] Phân tích: {url_data['Title'][:50]}...")

                # Tạo prompt phân tích chi tiết
                prompt = f"""
Bạn là chuyên gia SEO, hãy phân tích website sau đây theo tiêu chuẩn chuyên nghiệp:

**THÔNG TIN WEBSITE:**
- Tiêu đề: {url_data['Title']}
- URL: {url_data['URL']}
- Mô tả: {url_data['Description']}
- Loại: {url_data['Type']}
- Từ khóa đích: "{keyword}"

**YÊU CẦU PHÂN TÍCH:**

A. PHÂN TÍCH KỸ THUẬT & ON-PAGE SEO:
1. Title Tag: Đánh giá độ tối ưu cho từ khóa "{keyword}" (1-10)
2. Meta Description: Đánh giá khả năng thu hút click (1-10)
3. Cấu trúc URL: Đánh giá độ thân thiện SEO (1-10)
4. Heading Structure: Dự đoán về cấu trúc H1-H3 (tốt/trung bình/kém)
5. Hình ảnh: Dự đoán về tối ưu hóa hình ảnh (có/không/không rõ)
6. Internal Links: Dự đoán về liên kết nội bộ (tốt/yếu)
7. External Links: Dự đoán về nguồn trích dẫn (có/không)

B. PHÂN TÍCH NỘI DUNG:
1. Mật độ từ khóa: Dự đoán mức độ tối ưu (1-10)
2. Độ sâu nội dung: Ước lượng số từ (ngắn <500/trung bình 500-1500/dài >1500)
3. Cấu trúc nội dung: Đánh giá logic (1-10)
4. Ý định tìm kiếm: Match với từ khóa (1-10)
5. Giá trị độc đáo: So với đối thủ (1-10)
6. FAQ section: Dự đoán có/không
7. Call-to-Action: Dự đoán rõ ràng/mơ hồ/không có

C. PHÂN TÍCH UX:
1. Tốc độ tải: Dự đoán (nhanh/trung bình/chậm)
2. Thiết kế: Đánh giá tính chuyên nghiệp (1-10)
3. Tính tương tác: Dự đoán (cao/trung bình/thấp)

D. TỔNG KẾT CHIẾN LƯỢC:
1. Điểm SEO tổng thể: (1-10)
2. Top 3-5 điểm mạnh (ngắn gọn, phân cách bằng ;)
3. Top 3-5 điểm yếu (ngắn gọn, phân cách bằng ;)
4. Cơ hội vượt mặt (ngắn gọn, 1-2 ý chính)

**FORMAT TRẢ VỀ:**
Trả về ĐÚNG 1 dòng CSV theo thứ tự (không xuống dòng, không giải thích thêm):
<title_score>,<meta_score>,<url_score>,<heading>,<image>,<internal>,<external>,<keyword_density>,<content_length>,<structure_score>,<intent_score>,<unique_value>,<faq>,<cta>,<speed>,<design_score>,<interaction>,<total_seo_score>,<strengths>,<weaknesses>,<opportunities>

Ví dụ format:
8,7,9,tốt,có,tốt,có,8,dài >1500,9,9,8,có,rõ ràng,nhanh,9,cao,9,Title tối ưu tốt; Nội dung chuyên sâu; Design chuyên nghiệp,Thiếu FAQ; CTA chưa nổi bật,Tăng tương tác; Thêm video hướng dẫn

CHỈ TRẢ VỀ 1 DÒNG CSV DUY NHẤT!
"""

                try:
                    # Gọi API
                    response = client.chat.completions.create(
                        model="deepseek-chat",
                        messages=[
                            {"role": "system", "content": "Bạn là chuyên gia SEO. Trả lời CHÍNH XÁC theo format CSV được yêu cầu, không thêm text giải thích."},
                            {"role": "user", "content": prompt}
                        ],
                        stream=False,
                        temperature=0.3
                    )

                    analysis = response.choices[0].message.content.strip()

                    # Parse kết quả
                    # Lấy dòng chứa dấu phẩy (CSV data)
                    lines = [line.strip() for line in analysis.split('\n') if line.strip()]
                    csv_line = None
                    for line in lines:
                        if line.count(',') >= 19:  # Phải có ít nhất 19 dấu phẩy (20 trường)
                            csv_line = line
                            break

                    if csv_line:
                        parts = [p.strip() for p in csv_line.split(',', 20)]  # Split tối đa 21 phần
                        if len(parts) >= 21:
                            analysis_results.append({
                                'Rank': url_data['Rank'],
                                'Title': url_data['Title'],
                                'URL': url_data['URL'],
                                'Type': url_data['Type'],
                                # Technical SEO (7 columns)
                                'Title Score': parts[0],
                                'Meta Score': parts[1],
                                'URL Score': parts[2],
                                'Heading': parts[3],
                                'Image': parts[4],
                                'Internal Links': parts[5],
                                'External Links': parts[6],
                                # Content (7 columns)
                                'Keyword Density': parts[7],
                                'Content Length': parts[8],
                                'Structure Score': parts[9],
                                'Intent Score': parts[10],
                                'Unique Value': parts[11],
                                'FAQ': parts[12],
                                'CTA': parts[13],
                                # UX (3 columns)
                                'Speed': parts[14],
                                'Design Score': parts[15],
                                'Interaction': parts[16],
                                # Strategy (4 columns)
                                'Total SEO Score': parts[17],
                                'Strengths': parts[18],
                                'Weaknesses': parts[19],
                                'Opportunities': parts[20]
                            })
                            print(f"  ✓ SEO Score: {parts[17]}/10 | Strengths: {parts[18][:40]}...")
                        else:
                            raise ValueError(f"Không đủ trường dữ liệu: {len(parts)}/21")
                    else:
                        raise ValueError("Không tìm thấy dòng CSV hợp lệ")

                except Exception as e:
                    print(f"  ⚠️ Lỗi: {e}")
                    # Fallback
                    analysis_results.append({
                        'Rank': url_data['Rank'],
                        'Title': url_data['Title'],
                        'URL': url_data['URL'],
                        'Type': url_data['Type'],
                        # Technical SEO
                        'Title Score': 'N/A',
                        'Meta Score': 'N/A',
                        'URL Score': 'N/A',
                        'Heading': 'N/A',
                        'Image': 'N/A',
                        'Internal Links': 'N/A',
                        'External Links': 'N/A',
                        # Content
                        'Keyword Density': 'N/A',
                        'Content Length': 'N/A',
                        'Structure Score': 'N/A',
                        'Intent Score': 'N/A',
                        'Unique Value': 'N/A',
                        'FAQ': 'N/A',
                        'CTA': 'N/A',
                        # UX
                        'Speed': 'N/A',
                        'Design Score': 'N/A',
                        'Interaction': 'N/A',
                        # Strategy
                        'Total SEO Score': 'N/A',
                        'Strengths': 'Lỗi phân tích',
                        'Weaknesses': 'Lỗi phân tích',
                        'Opportunities': f'Không thể phân tích: {str(e)[:100]}'
                    })

            # Ghi file phân tích
            with open(analysis_file, 'w', newline='', encoding='utf-8') as f:
                fieldnames = [
                    'Rank', 'Title', 'URL', 'Type',
                    # Technical SEO
                    'Title Score', 'Meta Score', 'URL Score', 'Heading',
                    'Image', 'Internal Links', 'External Links',
                    # Content
                    'Keyword Density', 'Content Length', 'Structure Score',
                    'Intent Score', 'Unique Value', 'FAQ', 'CTA',
                    # UX
                    'Speed', 'Design Score', 'Interaction',
                    # Strategy
                    'Total SEO Score', 'Strengths', 'Weaknesses', 'Opportunities'
                ]
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(analysis_results)

            print(f"\n{'='*60}")
            print(f"✅ Đã lưu kết quả phân tích: {analysis_file}")
            print(f"📊 Tổng: {len(analysis_results)} URLs được phân tích")
            print(f"{'='*60}")

            return analysis_file

        except ImportError:
            print("\n⚠️ Cần cài đặt OpenAI SDK: pip3 install openai")
            return None
        except Exception as e:
            print(f"\n❌ Lỗi phân tích DeepSeek: {e}")
            return None

    def run_comprehensive_analysis(self, csv_file):
        """
        Chạy phân tích chi tiết + gửi kết quả tới API để lưu database

        Args:
            csv_file: File CSV chứa URLs cần phân tích
        """
        try:
            print(f"\n{'='*70}")
            print("🤖 PHÂN TÍCH CHI TIẾT VỚI AI")
            print(f"{'='*70}")

            # Import modules
            from comprehensive_analyzer import ComprehensiveAnalyzer
            import requests

            # Step 1: Comprehensive Analysis
            DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY')
            analyzer = ComprehensiveAnalyzer(api_key=DEEPSEEK_API_KEY)

            print(f"\n📊 Đang phân tích từ file: {csv_file}")
            reports = analyzer.analyze_from_csv(csv_file)

            if not reports:
                print("⚠️ Không có báo cáo nào được tạo")
                return

            print(f"\n✅ Đã tạo {len(reports)} báo cáo chi tiết")

            # Step 2: Gửi từng report tới API
            print(f"\n{'='*70}")
            print("📡 ĐANG GỬI KẾT QUẢ TỚI API...")
            print(f"{'='*70}")

            API_URL = "http://localhost:8080/api/analysis/submit"

            # Đọc CSV để lấy keyword và rank cho mỗi URL
            import csv as csv_module
            url_to_info = {}
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv_module.DictReader(f)
                for row in reader:
                    url_to_info[row['URL']] = {
                        'keyword': row['Keyword'],
                        'rank': int(row['Rank'])
                    }

            success_count = 0
            failed_count = 0

            for report_path in reports:
                try:
                    # Parse filename để lấy URL
                    # Format: analysis_reports/analysis_BASEURL_TIMESTAMP.md
                    filename = os.path.basename(report_path)

                    # Tìm URL từ report content
                    with open(report_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        # Tìm URL trong content
                        import re
                        url_match = re.search(r'\*\*URL\*\*:\s*(.+)', content)
                        if not url_match:
                            print(f"   ⚠️  Không tìm thấy URL trong {filename}")
                            failed_count += 1
                            continue

                        url = url_match.group(1).strip()

                        # Lấy info từ CSV
                        if url not in url_to_info:
                            print(f"   ⚠️  URL không có trong CSV: {url}")
                            failed_count += 1
                            continue

                        info = url_to_info[url]

                        # Gửi request tới API
                        payload = {
                            "keyword": info['keyword'],
                            "url": url,
                            "rank": info['rank'],
                            "markdown_path": report_path
                        }

                        response = requests.post(API_URL, json=payload, timeout=30)

                        if response.status_code in [200, 201]:
                            result = response.json()
                            seo_id = result.get('seo_on_page_id')
                            print(f"   ✅ [{info['rank']}] {url[:60]}... → DB (ID: {seo_id})")
                            success_count += 1

                            # Export PDF
                            try:
                                pdf_response = requests.get(
                                    f"http://localhost:8080/api/analysis/{seo_id}/pdf",
                                    timeout=30
                                )
                                if pdf_response.status_code == 200:
                                    # Tạo thư mục pdf/{keyword}
                                    safe_keyword = "".join(c if c.isalnum() or c in ' -_' else '_' for c in info['keyword']).strip()
                                    safe_keyword = safe_keyword.replace(' ', '_')
                                    pdf_dir = f"pdf/{safe_keyword}"
                                    os.makedirs(pdf_dir, exist_ok=True)

                                    pdf_path = f"{pdf_dir}/rank{info['rank']}_{seo_id}.pdf"
                                    with open(pdf_path, 'wb') as f:
                                        f.write(pdf_response.content)
                                    print(f"   📄 Đã xuất PDF: {pdf_path}")
                            except Exception as pdf_err:
                                print(f"   ⚠️  Lỗi xuất PDF: {pdf_err}")

                            # Xóa file markdown sau khi lưu thành công
                            try:
                                os.remove(report_path)
                                print(f"   🗑️  Đã xóa: {os.path.basename(report_path)}")
                            except:
                                pass
                        else:
                            print(f"   ❌ [{info['rank']}] {url[:60]}... → Lỗi {response.status_code}")
                            try:
                                error_detail = response.json().get('detail', 'Unknown error')
                                print(f"      Chi tiết: {error_detail[:100]}")
                            except:
                                pass
                            failed_count += 1

                except Exception as e:
                    print(f"   ❌ Lỗi khi gửi {report_path}: {e}")
                    failed_count += 1

            # Xóa file CSV sau khi hoàn tất
            if success_count > 0:
                try:
                    os.remove(csv_file)
                    print(f"\n🗑️  Đã xóa CSV: {os.path.basename(csv_file)}")
                except:
                    pass

            print(f"\n{'='*70}")
            print(f"📊 KẾT QUẢ GỬI API:")
            print(f"   ✅ Thành công: {success_count}")
            print(f"   ❌ Thất bại: {failed_count}")
            print(f"   📈 Tổng: {len(reports)}")
            print(f"{'='*70}")

        except ImportError as e:
            print(f"\n⚠️ Thiếu module: {e}")
            print("Cài đặt: pip install openai beautifulsoup4 requests")
        except Exception as e:
            print(f"\n❌ Lỗi: {e}")
            import traceback
            traceback.print_exc()

    def run(self, keywords, num_results=5):
        """
        Chạy tool với danh sách từ khóa

        Args:
            keywords: List các từ khóa hoặc 1 từ khóa duy nhất
            num_results: Số lượng kết quả mỗi từ khóa (mặc định 5)
        """
        # Chuyển về list nếu là string
        if isinstance(keywords, str):
            keywords = [keywords]

        try:
            # Setup
            print("Đang tạo thư mục kết quả...")
            self.setup_output_dir()

            print("Đang khởi tạo WebDriver...")
            self.setup_driver()

            # BƯỚC 1: Thu thập TẤT CẢ keywords trước
            print(f"\n{'='*70}")
            print(f"🔍 BƯỚC 1: THU THẬP {len(keywords)} KEYWORDS")
            print(f"{'='*70}")

            batch_results = []

            for idx, keyword in enumerate(keywords, 1):
                print(f"\n📌 [{idx}/{len(keywords)}] Đang tìm kiếm: {keyword}")
                print(f"{'='*60}")

                results = self.search_google(keyword, num_results)

                if results:
                    batch_results.append({
                        'keyword': keyword,
                        'search_data': results
                    })
                    print(f"✅ Đã thu thập {len(results.get('results', []))} URLs cho keyword: {keyword}")
                else:
                    print(f"⚠️ Không tìm thấy kết quả cho: {keyword}")

                # Đợi giữa các tìm kiếm để tránh bị block
                if idx < len(keywords):
                    print("⏳ Đợi 3 giây trước khi tìm kiếm tiếp...")
                    time.sleep(3)

            # BƯỚC 2: Gom tất cả vào 1 CSV
            if batch_results:
                print(f"\n{'='*70}")
                print(f"📊 BƯỚC 2: GOM {len(batch_results)} KEYWORDS VÀO 1 CSV")
                print(f"{'='*70}")

                csv_file = self.save_batch_to_csv(batch_results, batch_name="batch")

                # BƯỚC 3: PHÂN TÍCH 1 LẦN DUY NHẤT
                if csv_file:
                    print(f"\n{'='*70}")
                    print(f"🤖 BƯỚC 3: PHÂN TÍCH TẤT CẢ BẰNG AI")
                    print(f"{'='*70}")
                    self.run_comprehensive_analysis(csv_file)
            else:
                print("\n⚠️ Không có kết quả nào để phân tích")

            print(f"\n{'='*70}")
            print("✅ HOÀN THÀNH TẤT CẢ!")
            print(f"{'='*70}")

        except Exception as e:
            print(f"❌ Lỗi: {e}")
            import traceback
            traceback.print_exc()

        finally:
            # Đóng browser
            if self.driver:
                self.driver.quit()


def main():
    """Hàm main để chạy tool"""
    import sys

    # Cấu hình
    OUTPUT_DIR = 'results'  # Thư mục lưu file CSV
    NUM_RESULTS = 5  # Số lượng kết quả cho mỗi từ khóa (mặc định 5)

    print("="*60)
    print("GOOGLE SEARCH SEO TOOL")
    print("="*60)

    keywords = []

    # Hỗ trợ cả command-line args và interactive input
    if len(sys.argv) >= 2:
        # Mode 1: Command line - Hỗ trợ nhiều keywords
        # python google_search_tool.py "keyword1,keyword2,keyword3" 5
        # hoặc: python google_search_tool.py "keyword1" 5

        keyword_arg = sys.argv[1]

        # Check nếu có dấu phẩy -> nhiều keywords
        if ',' in keyword_arg:
            keywords = [k.strip() for k in keyword_arg.split(',') if k.strip()]
            print(f"\n[CLI Mode] Nhận {len(keywords)} keywords")
        else:
            keywords = [keyword_arg]
            print(f"\n[CLI Mode] Keyword: {keyword_arg}")

        # Lấy num_results nếu có
        if len(sys.argv) >= 3 and sys.argv[2].isdigit():
            NUM_RESULTS = int(sys.argv[2])
    else:
        # Mode 2: Interactive input
        print("\nNhập từ khóa (nếu nhiều keywords, cách nhau bằng dấu phẩy):")
        keyword_input = input("Ví dụ: thiết kế nhà, thiết kế nhà 2 tầng\n> ").strip()

        if not keyword_input:
            print("Lỗi: Bạn phải nhập từ khóa!")
            return

        # Split by comma nếu có
        if ',' in keyword_input:
            keywords = [k.strip() for k in keyword_input.split(',') if k.strip()]
        else:
            keywords = [keyword_input]

        # Tùy chọn: Hỏi số lượng kết quả
        num_input = input(f"Số lượng kết quả mỗi keyword (mặc định {NUM_RESULTS}): ").strip()
        if num_input.isdigit():
            NUM_RESULTS = int(num_input)

    print(f"\nSẽ tìm kiếm {len(keywords)} keyword(s), mỗi keyword lấy {NUM_RESULTS} kết quả")
    for i, kw in enumerate(keywords, 1):
        print(f"  {i}. {kw}")

    # Khởi tạo và chạy tool
    tool = GoogleSearchTool(output_dir=OUTPUT_DIR)
    tool.run(keywords, num_results=NUM_RESULTS)


if __name__ == '__main__':
    main()
