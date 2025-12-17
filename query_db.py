#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Query database để xem kết quả
"""

import psycopg2
from tabulate import tabulate


DB_CONFIG = {
    'host': 'localhost',
    'port': 5455,
    'database': 'seo_analysis',
    'user': 'seouser',
    'password': 'seopass123'
}

# Connect
conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

print("="*80)
print("📊 SEO ANALYSIS DATABASE - QUERY RESULTS")
print("="*80)

# Query 1: Tổng quan
print("\n1️⃣  TỔNG QUAN:")
cursor.execute("""
    SELECT
        COUNT(*) as total_reports,
        COUNT(DISTINCT keyword) as unique_keywords,
        ROUND(AVG(overall_seo_score), 1) as avg_overall_score
    FROM seo_on_page
""")
result = cursor.fetchone()
print(f"   - Tổng số báo cáo: {result[0]}")
print(f"   - Số keywords duy nhất: {result[1]}")
print(f"   - Điểm SEO trung bình: {result[2]}/10")

# Query 2: Top 5 theo overall score
print("\n2️⃣  TOP 5 WEBSITES THEO OVERALL SEO SCORE:")
cursor.execute("""
    SELECT
        rank,
        LEFT(url, 50) as url_short,
        title_tag_ctr_score,
        heading_structure_score,
        overall_seo_score
    FROM seo_on_page
    ORDER BY overall_seo_score DESC
    LIMIT 5
""")
results = cursor.fetchall()
headers = ['Rank', 'URL', 'Title CTR', 'Heading', 'Overall']
print(tabulate(results, headers=headers, tablefmt='grid'))

# Query 3: So sánh Title Tag
print("\n3️⃣  SO SÁNH TITLE TAG:")
cursor.execute("""
    SELECT
        rank,
        title_tag_length,
        title_tag_keyword_position,
        title_tag_ctr_score
    FROM seo_on_page
    ORDER BY rank
""")
results = cursor.fetchall()
headers = ['Rank', 'Length', 'Keyword Pos', 'CTR Score']
print(tabulate(results, headers=headers, tablefmt='grid'))

# Query 4: Content depth
print("\n4️⃣  CONTENT DEPTH:")
cursor.execute("""
    SELECT
        op.rank,
        c.word_count,
        op.h2_count,
        c.readability_score,
        c.faq_score
    FROM seo_on_page op
    LEFT JOIN contents c ON op.id = c.seo_on_page_id
    ORDER BY op.rank
""")
results = cursor.fetchall()
headers = ['Rank', 'Words', 'H2s', 'Readability', 'FAQ']
print(tabulate(results, headers=headers, tablefmt='grid'))

# Query 5: Weaknesses phổ biến
print("\n5️⃣  TOP 5 WEAKNESSES PHỔ BIẾN NHẤT:")
cursor.execute("""
    SELECT
        LEFT(weakness, 60) as weakness_short,
        COUNT(*) as frequency
    FROM (
        SELECT weakness_1 as weakness FROM contents WHERE weakness_1 IS NOT NULL
        UNION ALL
        SELECT weakness_2 FROM contents WHERE weakness_2 IS NOT NULL
        UNION ALL
        SELECT weakness_3 FROM contents WHERE weakness_3 IS NOT NULL
    ) w
    GROUP BY weakness
    ORDER BY frequency DESC
    LIMIT 5
""")
results = cursor.fetchall()
headers = ['Weakness', 'Count']
print(tabulate(results, headers=headers, tablefmt='grid'))

# Query 6: H2 structure
print("\n6️⃣  H2 STRUCTURE ANALYSIS:")
cursor.execute("""
    SELECT
        rank,
        h2_count,
        h3_count,
        heading_structure_score
    FROM seo_on_page
    ORDER BY rank
""")
results = cursor.fetchall()
headers = ['Rank', 'H2s', 'H3s', 'Score']
print(tabulate(results, headers=headers, tablefmt='grid'))

# Query 7: Lấy chi tiết 1 URL
print("\n7️⃣  CHI TIẾT RANK #1:")
cursor.execute("""
    SELECT
        url,
        title_tag_content,
        h1_content,
        h2_list,
        overall_explanation
    FROM seo_on_page
    WHERE rank = 1
    LIMIT 1
""")
result = cursor.fetchone()
if result:
    print(f"\n   URL: {result[0]}")
    print(f"   Title: {result[1]}")
    print(f"   H1: {result[2]}")
    print(f"   H2s: {result[3][:3] if result[3] else 'N/A'}...")  # Show first 3 H2s
    print(f"   Overall: {result[4][:100] if result[4] else 'N/A'}...")

cursor.close()
conn.close()

print("\n" + "="*80)
print("✅ Hoàn tất!")
print("="*80)
