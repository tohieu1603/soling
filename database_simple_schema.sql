-- =====================================================
-- DATABASE SCHEMA: SEO ANALYSIS - SIMPLE VERSION
-- 2 Tables: seo_on_page + contents
-- =====================================================

-- =====================================================
-- TABLE 1: SEO ON-PAGE (Section A + C)
-- =====================================================
CREATE TABLE seo_on_page (
    id SERIAL PRIMARY KEY,

    -- Meta info
    url TEXT NOT NULL,
    keyword VARCHAR(500),
    rank INTEGER,
    analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- 1. TITLE TAG
    title_tag_content TEXT,                    -- Toàn bộ nội dung
    title_tag_length INTEGER,                  -- Độ dài (ký tự)
    title_tag_keyword_position VARCHAR(50),    -- Vị trí từ khóa: đầu/giữa/cuối
    title_tag_has_number BOOLEAN,              -- Có chứa số/năm
    title_tag_separator VARCHAR(10),           -- Ký tự phân cách: |, -, >, :
    title_tag_ctr_score DECIMAL(3,1),          -- Đánh giá CTR (1-10)
    title_tag_evaluation TEXT,                 -- Đánh giá chi tiết

    -- 2. META DESCRIPTION
    meta_desc_content TEXT,                    -- Toàn bộ nội dung
    meta_desc_length INTEGER,                  -- Độ dài (ký tự)
    meta_desc_has_keywords BOOLEAN,            -- Có chứa từ khóa chính
    meta_desc_structure TEXT,                  -- Cấu trúc: giới thiệu/điểm nổi bật/CTA
    meta_desc_persuasion_score DECIMAL(3,1),   -- Đánh giá thuyết phục (1-10)
    meta_desc_evaluation TEXT,                 -- Đánh giá chi tiết

    -- 3. URL
    url_structure TEXT,                        -- Cấu trúc URL đầy đủ
    url_has_keyword BOOLEAN,                   -- Có chứa từ khóa
    url_is_clean BOOLEAN,                      -- Ngắn gọn, sạch sẽ
    url_parent_category VARCHAR(200),          -- Danh mục cha: /blog/, /tin-tuc/
    url_score DECIMAL(3,1),                    -- Đánh giá tổng thể (1-10)
    url_evaluation TEXT,

    -- 4. HEADING STRUCTURE
    h1_content TEXT,                           -- Nội dung H1
    h1_matches_title BOOLEAN,                  -- Có trùng với Title
    h1_has_keyword BOOLEAN,                    -- Có chứa từ khóa
    h1_evaluation TEXT,                        -- Đánh giá H1

    h2_list JSON,                              -- Danh sách tất cả H2: ["H2-1", "H2-2", ...]
    h2_count INTEGER,                          -- Số lượng H2
    h2_analysis TEXT,                          -- Phân tích logic/bao phủ của H2

    h3_list JSON,                              -- Danh sách tất cả H3
    h3_count INTEGER,                          -- Số lượng H3
    h3_analysis TEXT,                          -- Phân tích H3 bổ trợ H2

    heading_structure_score DECIMAL(3,1),      -- Đánh giá cấu trúc tổng thể (1-10)
    heading_evaluation TEXT,

    -- 5. IMAGE SEO
    image_count INTEGER,                       -- Tổng số ảnh
    image_filename_analysis TEXT,              -- Phân tích tên file
    image_alt_text_analysis TEXT,              -- Phân tích alt text
    image_type TEXT,                           -- Loại: screenshot/infographic/gif
    image_quality_score DECIMAL(3,1),          -- Đánh giá chất lượng (1-10)
    image_evaluation TEXT,

    -- 6. INTERNAL LINKING
    internal_links_count INTEGER,              -- Tổng số links
    internal_links_destinations TEXT,          -- Liên kết đến: bài liên quan/dịch vụ/pillar page
    internal_anchor_text_analysis TEXT,        -- Phân tích anchor text
    internal_links_score DECIMAL(3,1),         -- Đánh giá chiến lược (1-10)
    internal_links_evaluation TEXT,

    -- 7. EXTERNAL LINKING
    external_links_count INTEGER,              -- Tổng số links
    external_links_sources TEXT,               -- Nguồn: Wikipedia/gov/blog uy tín
    external_quality_score DECIMAL(3,1),       -- Chất lượng nguồn (1-10)
    external_has_target_blank BOOLEAN,         -- Có mở tab mới
    external_links_evaluation TEXT,

    -- UX (Section C - gộp vào on-page)
    -- C1. TỐC ĐỘ & TRẢI NGHIỆM
    speed_rating VARCHAR(50),                  -- nhanh/trung bình/chậm
    speed_has_ads BOOLEAN,                     -- Có quảng cáo nhiều
    speed_score DECIMAL(3,1),                  -- Đánh giá (1-10)
    speed_evaluation TEXT,

    -- C2. THIẾT KẾ & BỐ CỤC
    design_responsive BOOLEAN,                 -- Responsive mobile
    design_spacing_quality VARCHAR(50),        -- Khoảng cách: tốt/trung bình/kém
    design_professional_score DECIMAL(3,1),    -- Đánh giá chuyên nghiệp (1-10)
    design_evaluation TEXT,

    -- C3. TÍNH TƯƠNG TÁC
    interaction_has_comments BOOLEAN,          -- Có comment section
    interaction_has_social_share BOOLEAN,      -- Có social share buttons
    interaction_engagement_score DECIMAL(3,1), -- Đánh giá engagement (1-10)
    interaction_evaluation TEXT,

    -- OVERALL
    overall_seo_score DECIMAL(3,1),            -- Điểm tổng thể (1-10)
    overall_explanation TEXT,                  -- Giải thích tổng quan

    -- Full report backup
    full_report_md TEXT,                       -- Toàn bộ báo cáo markdown

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_onpage_url ON seo_on_page(url);
CREATE INDEX idx_onpage_keyword ON seo_on_page(keyword);
CREATE INDEX idx_onpage_rank ON seo_on_page(rank);
CREATE INDEX idx_onpage_date ON seo_on_page(analysis_date);


-- =====================================================
-- TABLE 2: CONTENTS (Section B + D)
-- =====================================================
CREATE TABLE contents (
    id SERIAL PRIMARY KEY,
    seo_on_page_id INTEGER REFERENCES seo_on_page(id) ON DELETE CASCADE,

    -- B1. TỪ KHÓA CHÍNH & LSI KEYWORDS
    main_keyword VARCHAR(500),                 -- Từ khóa chính
    lsi_keywords JSON,                         -- Từ khóa phụ/đồng nghĩa: ["từ 1", "từ 2"]
    keyword_in_first_100_words BOOLEAN,        -- Xuất hiện trong 100 từ đầu
    keyword_density DECIMAL(4,2),              -- Mật độ %: 2.5
    keyword_evaluation TEXT,

    -- B2. ĐỘ DÀI & ĐỘ SÂU
    word_count INTEGER,                        -- Số từ
    content_length_rating VARCHAR(50),         -- ngắn/vừa/dài
    topic_coverage JSON,                       -- Khía cạnh được cover: ["định nghĩa", "ưu điểm", ...]
    topic_coverage_score DECIMAL(3,1),         -- Độ phủ chủ đề (1-10)
    topic_evaluation TEXT,

    -- B3. CẤU TRÚC & ĐỊNH DẠNG
    has_bullet_points BOOLEAN,                 -- Có bullet points
    has_numbered_list BOOLEAN,                 -- Có numbered list
    has_bold_italic BOOLEAN,                   -- Có in đậm/nghiêng
    has_blockquote BOOLEAN,                    -- Có blockquote
    paragraph_length VARCHAR(50),              -- ngắn gọn/dài dòng
    readability_score DECIMAL(3,1),            -- Khả năng đọc (1-10)
    structure_evaluation TEXT,

    -- B4. CONTENT TYPE & INTENT MATCHING
    content_type VARCHAR(100),                 -- How-to/Listicle/Review/Comparison/Commercial
    search_intent VARCHAR(50),                 -- Informational/Commercial/Transactional
    intent_match_score DECIMAL(3,1),           -- Match với từ khóa (1-10)
    intent_evaluation TEXT,

    -- B5. UNIQUE VALUE PROPOSITION
    unique_value_proposition TEXT,             -- Điểm độc nhất
    has_comparison_table BOOLEAN,              -- Có bảng so sánh
    has_original_media BOOLEAN,                -- Có hình ảnh/video tự tạo
    uvp_score DECIMAL(3,1),                    -- Đánh giá UVP (1-10)
    uvp_evaluation TEXT,

    -- B6. FAQ SECTION
    has_faq BOOLEAN,                           -- Có phần FAQ
    faq_questions_list JSON,                   -- Danh sách câu hỏi: ["câu 1", "câu 2"]
    faq_has_schema BOOLEAN,                    -- Có Schema FAQPage
    faq_score DECIMAL(3,1),                    -- Đánh giá (1-10)
    faq_evaluation TEXT,

    -- B7. CALL TO ACTION
    main_cta TEXT,                             -- CTA chính
    cta_effectiveness_score DECIMAL(3,1),      -- Thuyết phục (1-10)
    cta_evaluation TEXT,

    -- D. STRATEGIC SUMMARY
    -- D1. ĐIỂM MẠNH (Top 5)
    strength_1 TEXT,
    strength_2 TEXT,
    strength_3 TEXT,
    strength_4 TEXT,
    strength_5 TEXT,

    -- D2. ĐIỂM YẾU (Top 5)
    weakness_1 TEXT,
    weakness_2 TEXT,
    weakness_3 TEXT,
    weakness_4 TEXT,
    weakness_5 TEXT,

    -- D3. CƠ HỘI VƯỢT MẶT (Top 5)
    opportunity_1 TEXT,
    opportunity_2 TEXT,
    opportunity_3 TEXT,
    opportunity_4 TEXT,
    opportunity_5 TEXT,

    -- D4. OVERALL ASSESSMENT
    final_recommendation TEXT,                 -- Lời khuyên cuối cùng

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_contents_seo_id ON contents(seo_on_page_id);


-- =====================================================
-- VIEWS: Truy vấn thông dụng
-- =====================================================

-- View: Tổng hợp điểm số
CREATE VIEW analysis_summary AS
SELECT
    op.id,
    op.url,
    op.keyword,
    op.rank,
    op.overall_seo_score,

    -- Technical scores
    op.title_tag_ctr_score,
    op.meta_desc_persuasion_score,
    op.url_score,
    op.heading_structure_score,
    op.image_quality_score,
    op.internal_links_score,
    op.external_quality_score,

    -- UX scores
    op.speed_score,
    op.design_professional_score,
    op.interaction_engagement_score,

    -- Content scores
    c.readability_score,
    c.intent_match_score,
    c.uvp_score,
    c.faq_score,
    c.cta_effectiveness_score,

    -- Counts
    op.h2_count,
    op.h3_count,
    op.image_count,
    op.internal_links_count,
    op.external_links_count,
    c.word_count,

    op.analysis_date
FROM seo_on_page op
LEFT JOIN contents c ON op.id = c.seo_on_page_id;


-- View: So sánh top 10 theo keyword
CREATE VIEW keyword_comparison AS
SELECT
    keyword,
    rank,
    url,
    title_tag_content,
    overall_seo_score,
    word_count,
    h2_count,
    internal_links_count
FROM seo_on_page op
LEFT JOIN contents c ON op.id = c.seo_on_page_id
WHERE rank <= 10
ORDER BY keyword, rank;


-- View: Weaknesses phổ biến
CREATE VIEW common_weaknesses AS
SELECT
    weakness,
    COUNT(*) as frequency
FROM (
    SELECT weakness_1 as weakness FROM contents WHERE weakness_1 IS NOT NULL
    UNION ALL
    SELECT weakness_2 FROM contents WHERE weakness_2 IS NOT NULL
    UNION ALL
    SELECT weakness_3 FROM contents WHERE weakness_3 IS NOT NULL
    UNION ALL
    SELECT weakness_4 FROM contents WHERE weakness_4 IS NOT NULL
    UNION ALL
    SELECT weakness_5 FROM contents WHERE weakness_5 IS NOT NULL
) as all_weaknesses
GROUP BY weakness
ORDER BY frequency DESC;


-- =====================================================
-- SAMPLE QUERIES
-- =====================================================

/*
-- Query 1: Lấy full phân tích của 1 URL
SELECT
    op.*,
    c.*
FROM seo_on_page op
LEFT JOIN contents c ON op.id = c.seo_on_page_id
WHERE op.url = 'https://webhd.vn/thiet-ke-website/';

-- Query 2: So sánh Title Tag của top 5
SELECT
    rank,
    url,
    title_tag_content,
    title_tag_length,
    title_tag_ctr_score
FROM seo_on_page
WHERE keyword = 'thiết kế website'
ORDER BY rank
LIMIT 5;

-- Query 3: Tìm websites có H2 structure tốt nhất
SELECT
    url,
    h2_count,
    heading_structure_score,
    h2_list
FROM seo_on_page
WHERE keyword = 'thiết kế website'
ORDER BY heading_structure_score DESC
LIMIT 5;

-- Query 4: Phân tích content depth
SELECT
    rank,
    url,
    word_count,
    topic_coverage,
    readability_score
FROM seo_on_page op
JOIN contents c ON op.id = c.seo_on_page_id
WHERE op.keyword = 'thiết kế website'
ORDER BY rank;

-- Query 5: Tìm opportunities chung
SELECT
    opportunity,
    COUNT(*) as frequency
FROM (
    SELECT opportunity_1 as opportunity FROM contents WHERE opportunity_1 IS NOT NULL
    UNION ALL
    SELECT opportunity_2 FROM contents WHERE opportunity_2 IS NOT NULL
    UNION ALL
    SELECT opportunity_3 FROM contents WHERE opportunity_3 IS NOT NULL
    UNION ALL
    SELECT opportunity_4 FROM contents WHERE opportunity_4 IS NOT NULL
    UNION ALL
    SELECT opportunity_5 FROM contents WHERE opportunity_5 IS NOT NULL
) opps
GROUP BY opportunity
ORDER BY frequency DESC
LIMIT 10;

-- Query 6: Average scores by rank position
SELECT
    rank,
    AVG(overall_seo_score) as avg_overall,
    AVG(title_tag_ctr_score) as avg_title,
    AVG(readability_score) as avg_readability,
    AVG(word_count) as avg_words
FROM seo_on_page op
LEFT JOIN contents c ON op.id = c.seo_on_page_id
WHERE keyword = 'thiết kế website'
GROUP BY rank
ORDER BY rank;
*/
