#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database CLI - Query PostgreSQL qua terminal
"""

import psycopg2
from tabulate import tabulate
import sys


DB_CONFIG = {
    'host': 'localhost',
    'port': 5455,
    'database': 'seo_analysis',
    'user': 'seouser',
    'password': 'seopass123'
}


class DBCLI:
    """Database CLI"""

    def __init__(self):
        self.conn = psycopg2.connect(**DB_CONFIG)
        self.cursor = self.conn.cursor()

    def show_summary(self):
        """Tổng quan database"""
        print("\n" + "="*80)
        print("📊 TỔNG QUAN DATABASE")
        print("="*80)

        # Stats
        self.cursor.execute("""
            SELECT
                COUNT(*) as total,
                COUNT(DISTINCT keyword) as keywords,
                ROUND(AVG(overall_seo_score), 1) as avg_score,
                MAX(overall_seo_score) as max_score,
                MIN(overall_seo_score) as min_score
            FROM seo_on_page
        """)
        result = self.cursor.fetchone()

        print(f"\n  📄 Tổng số báo cáo: {result[0]}")
        print(f"  🔑 Số keywords: {result[1]}")
        print(f"  ⭐ Điểm trung bình: {result[2]}/10")
        print(f"  📈 Điểm cao nhất: {result[3]}/10")
        print(f"  📉 Điểm thấp nhất: {result[4]}/10")

    def list_all(self):
        """Danh sách tất cả URLs"""
        print("\n" + "="*80)
        print("📋 DANH SÁCH TẤT CẢ URLs")
        print("="*80 + "\n")

        self.cursor.execute("""
            SELECT
                id,
                rank,
                LEFT(url, 60) as url_short,
                title_tag_ctr_score,
                overall_seo_score
            FROM seo_on_page
            ORDER BY rank
        """)

        results = self.cursor.fetchall()
        headers = ['ID', 'Rank', 'URL', 'Title CTR', 'Overall']
        print(tabulate(results, headers=headers, tablefmt='grid'))

    def show_detail(self, record_id):
        """Chi tiết 1 record"""
        print("\n" + "="*80)
        print(f"🔍 CHI TIẾT RECORD #{record_id}")
        print("="*80)

        # On-page data
        self.cursor.execute("""
            SELECT
                rank, url, keyword,
                title_tag_content, title_tag_length, title_tag_ctr_score,
                meta_desc_content, meta_desc_persuasion_score,
                h1_content, h2_count, h3_count, heading_structure_score,
                image_count, image_quality_score,
                internal_links_count, internal_links_score,
                external_links_count, external_quality_score,
                speed_score, design_professional_score,
                overall_seo_score
            FROM seo_on_page
            WHERE id = %s
        """, (record_id,))

        result = self.cursor.fetchone()
        if not result:
            print(f"\n❌ Không tìm thấy record #{record_id}")
            return

        print(f"\n📍 THÔNG TIN CƠ BẢN:")
        print(f"  Rank: #{result[0]}")
        print(f"  URL: {result[1]}")
        print(f"  Keyword: {result[2]}")

        print(f"\n📝 TITLE TAG:")
        print(f"  Nội dung: {result[3]}")
        print(f"  Độ dài: {result[4]} ký tự")
        print(f"  CTR Score: {result[5]}/10")

        print(f"\n📄 META DESCRIPTION:")
        print(f"  Nội dung: {result[6][:80]}...")
        print(f"  Persuasion Score: {result[7]}/10")

        print(f"\n🏗️  HEADING STRUCTURE:")
        print(f"  H1: {result[8]}")
        print(f"  H2 count: {result[9]}")
        print(f"  H3 count: {result[10]}")
        print(f"  Structure Score: {result[11]}/10")

        print(f"\n🖼️  IMAGES:")
        print(f"  Count: {result[12]}")
        print(f"  Quality Score: {result[13]}/10")

        print(f"\n🔗 LINKS:")
        print(f"  Internal: {result[14]} links (Score: {result[15]}/10)")
        print(f"  External: {result[16]} links (Quality: {result[17]}/10)")

        print(f"\n⚡ UX:")
        print(f"  Speed Score: {result[18]}/10")
        print(f"  Design Score: {result[19]}/10")

        print(f"\n⭐ OVERALL SEO SCORE: {result[20]}/10")

        # Content data
        self.cursor.execute("""
            SELECT
                word_count, readability_score,
                has_faq, faq_score,
                main_cta, cta_effectiveness_score,
                strength_1, strength_2, strength_3,
                weakness_1, weakness_2, weakness_3,
                opportunity_1, opportunity_2, opportunity_3
            FROM contents
            WHERE seo_on_page_id = %s
        """, (record_id,))

        content = self.cursor.fetchone()
        if content:
            print(f"\n📊 CONTENT:")
            print(f"  Word count: {content[0]}")
            print(f"  Readability: {content[1]}/10")
            print(f"  Has FAQ: {'Có' if content[2] else 'Không'} (Score: {content[3]}/10)")
            print(f"  Main CTA: {content[4]}")
            print(f"  CTA Score: {content[5]}/10")

            print(f"\n✅ ĐIỂM MẠNH:")
            for i, strength in enumerate([content[6], content[7], content[8]], 1):
                if strength:
                    print(f"  {i}. {strength[:70]}...")

            print(f"\n❌ ĐIỂM YẾU:")
            for i, weakness in enumerate([content[9], content[10], content[11]], 1):
                if weakness:
                    print(f"  {i}. {weakness[:70]}...")

            print(f"\n💡 CƠ HỘI:")
            for i, opp in enumerate([content[12], content[13], content[14]], 1):
                if opp:
                    print(f"  {i}. {opp[:70]}...")

    def compare_ranks(self):
        """So sánh top 10"""
        print("\n" + "="*80)
        print("⚔️  SO SÁNH TOP 10 THEO RANK")
        print("="*80 + "\n")

        self.cursor.execute("""
            SELECT
                op.rank,
                op.title_tag_ctr_score,
                op.heading_structure_score,
                c.word_count,
                op.internal_links_count,
                c.faq_score,
                op.overall_seo_score
            FROM seo_on_page op
            LEFT JOIN contents c ON op.id = c.seo_on_page_id
            ORDER BY op.rank
        """)

        results = self.cursor.fetchall()
        headers = ['Rank', 'Title', 'Heading', 'Words', 'Links', 'FAQ', 'Overall']
        print(tabulate(results, headers=headers, tablefmt='grid'))

        # Average by position
        print("\n📊 AVERAGE SCORES BY POSITION:")
        self.cursor.execute("""
            SELECT
                CASE
                    WHEN rank <= 3 THEN 'Top 3'
                    WHEN rank <= 5 THEN 'Top 4-5'
                    ELSE 'Top 6-10'
                END as position,
                ROUND(AVG(overall_seo_score), 1) as avg_overall,
                ROUND(AVG(title_tag_ctr_score), 1) as avg_title,
                ROUND(AVG(heading_structure_score), 1) as avg_heading,
                ROUND(AVG(word_count), 0) as avg_words
            FROM seo_on_page op
            LEFT JOIN contents c ON op.id = c.seo_on_page_id
            GROUP BY position
            ORDER BY position
        """)

        results = self.cursor.fetchall()
        headers = ['Position', 'Overall', 'Title', 'Heading', 'Words']
        print(tabulate(results, headers=headers, tablefmt='grid'))

    def show_weaknesses(self):
        """Top weaknesses"""
        print("\n" + "="*80)
        print("🔴 TOP 10 ĐIỂM YẾU PHỔ BIẾN NHẤT")
        print("="*80 + "\n")

        self.cursor.execute("""
            SELECT
                LEFT(weakness, 80) as weakness_short,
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
            ) w
            GROUP BY weakness
            ORDER BY frequency DESC
            LIMIT 10
        """)

        results = self.cursor.fetchall()
        headers = ['Weakness', 'Count']
        print(tabulate(results, headers=headers, tablefmt='grid'))

    def show_opportunities(self):
        """Top opportunities"""
        print("\n" + "="*80)
        print("💡 TOP 10 CƠ HỘI PHỔ BIẾN NHẤT")
        print("="*80 + "\n")

        self.cursor.execute("""
            SELECT
                LEFT(opportunity, 80) as opp_short,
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
            ) o
            GROUP BY opportunity
            ORDER BY frequency DESC
            LIMIT 10
        """)

        results = self.cursor.fetchall()
        headers = ['Opportunity', 'Count']
        print(tabulate(results, headers=headers, tablefmt='grid'))

    def custom_query(self, sql):
        """Chạy SQL custom"""
        print("\n" + "="*80)
        print("🔧 CUSTOM QUERY")
        print("="*80 + "\n")

        try:
            self.cursor.execute(sql)
            results = self.cursor.fetchall()

            # Get column names
            col_names = [desc[0] for desc in self.cursor.description]

            print(tabulate(results, headers=col_names, tablefmt='grid'))
            print(f"\n✓ {len(results)} rows returned")
        except Exception as e:
            print(f"❌ Lỗi: {e}")

    def close(self):
        self.cursor.close()
        self.conn.close()


def show_menu():
    """Show menu"""
    print("\n" + "="*80)
    print("🗄️  SEO ANALYSIS DATABASE CLI")
    print("="*80)
    print("\n1. Tổng quan database")
    print("2. Danh sách tất cả URLs")
    print("3. Chi tiết 1 record (theo ID)")
    print("4. So sánh top 10")
    print("5. Top weaknesses")
    print("6. Top opportunities")
    print("7. Custom SQL query")
    print("0. Thoát")
    print("\n" + "="*80)


def main():
    """Main function"""
    try:
        cli = DBCLI()
    except Exception as e:
        print(f"\n❌ Không thể kết nối database: {e}")
        print("\nHãy chạy: docker-compose up -d")
        sys.exit(1)

    while True:
        show_menu()
        choice = input("\nChọn (0-7): ").strip()

        if choice == '0':
            print("\n👋 Tạm biệt!")
            break
        elif choice == '1':
            cli.show_summary()
        elif choice == '2':
            cli.list_all()
        elif choice == '3':
            record_id = input("Nhập ID: ").strip()
            if record_id.isdigit():
                cli.show_detail(int(record_id))
            else:
                print("❌ ID phải là số")
        elif choice == '4':
            cli.compare_ranks()
        elif choice == '5':
            cli.show_weaknesses()
        elif choice == '6':
            cli.show_opportunities()
        elif choice == '7':
            print("\nNhập SQL query (kết thúc bằng ; và Enter):")
            sql = input().strip()
            if sql:
                cli.custom_query(sql)
        else:
            print("❌ Lựa chọn không hợp lệ")

        input("\nẤn Enter để tiếp tục...")

    cli.close()


if __name__ == '__main__':
    main()
