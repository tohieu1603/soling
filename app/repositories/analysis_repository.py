"""
Repository layer for database operations
Handles all SQL queries and data access
"""
from typing import List, Optional, Dict, Any
from app.models.database import db_config


class AnalysisRepository:
    """Repository for SEO analysis data access"""

    def get_all_keywords(self) -> List[Dict]:
        """Get all keywords with summary stats"""
        query = """
            SELECT
                keyword,
                COUNT(*) as total_urls,
                AVG(overall_seo_score) as avg_score,
                MAX(analysis_date) as last_analysis
            FROM seo_on_page
            GROUP BY keyword
            ORDER BY last_analysis DESC
        """

        with db_config.get_cursor() as cur:
            cur.execute(query)
            return cur.fetchall()

    def get_analyses(self, keyword: Optional[str] = None, limit: int = 50) -> List[Dict]:
        """
        Get analysis summaries

        Args:
            keyword: Filter by keyword (optional)
            limit: Maximum number of results

        Returns:
            List of analysis summaries
        """
        query = """
            SELECT
                op.id,
                op.url,
                op.base_url,
                op.keyword,
                op.rank,
                op.analysis_date,
                op.title_tag_content,
                op.title_tag_length,
                op.meta_desc_content,
                op.meta_desc_length,
                op.h1_content,
                op.overall_seo_score,
                op.overall_explanation,
                c.word_count,
                c.keyword_density,
                c.search_intent,
                c.strength_1,
                c.strength_2,
                c.strength_3,
                c.weakness_1,
                c.weakness_2,
                c.weakness_3,
                c.final_recommendation
            FROM seo_on_page op
            LEFT JOIN contents c ON op.id = c.seo_on_page_id
        """

        params = []
        if keyword:
            query += " WHERE op.keyword = %s"
            params.append(keyword)

        query += " ORDER BY op.analysis_date DESC, op.rank ASC LIMIT %s"
        params.append(limit)

        with db_config.get_cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()

    def get_analysis_by_id(self, analysis_id: int) -> Optional[Dict]:
        """
        Get full analysis detail by ID

        Args:
            analysis_id: Analysis ID

        Returns:
            Full analysis detail or None
        """
        query = """
            SELECT
                op.*,
                c.*,
                op.id as seo_on_page_id
            FROM seo_on_page op
            LEFT JOIN contents c ON op.id = c.seo_on_page_id
            WHERE op.id = %s
        """

        with db_config.get_cursor() as cur:
            cur.execute(query, (analysis_id,))
            return cur.fetchone()

    def delete_analysis(self, analysis_id: int) -> bool:
        """
        Delete an analysis

        Args:
            analysis_id: Analysis ID

        Returns:
            True if deleted, False if not found
        """
        with db_config.get_connection() as conn:
            cur = conn.cursor()

            # Check exists
            cur.execute("SELECT id FROM seo_on_page WHERE id = %s", (analysis_id,))
            if not cur.fetchone():
                cur.close()
                return False

            # Delete (CASCADE will delete contents)
            cur.execute("DELETE FROM seo_on_page WHERE id = %s", (analysis_id,))
            cur.close()
            return True

    def get_stats(self) -> Dict[str, Any]:
        """Get overall statistics"""
        with db_config.get_cursor() as cur:
            # Total analyses
            cur.execute("SELECT COUNT(*) as total FROM seo_on_page")
            total = cur.fetchone()['total']

            # Total keywords
            cur.execute("SELECT COUNT(DISTINCT keyword) as total FROM seo_on_page")
            total_keywords = cur.fetchone()['total']

            # Average score
            cur.execute("SELECT AVG(overall_seo_score) as avg_score FROM seo_on_page")
            avg_score = cur.fetchone()['avg_score']

            # Latest analysis
            cur.execute("""
                SELECT keyword, url, overall_seo_score, analysis_date
                FROM seo_on_page
                ORDER BY analysis_date DESC
                LIMIT 1
            """)
            latest = cur.fetchone()

            return {
                'total_analyses': total,
                'total_keywords': total_keywords,
                'average_score': round(float(avg_score or 0), 2),
                'latest_analysis': latest
            }

    def get_urls_by_keyword(self, keyword: str) -> List[Dict]:
        """
        Get all URLs analyzed for a specific keyword

        Args:
            keyword: The keyword to search for

        Returns:
            List of URLs with analysis summary
        """
        query = """
            SELECT
                op.id,
                op.url,
                op.base_url,
                op.rank,
                op.analysis_date,
                op.title_tag_content,
                op.title_tag_length,
                op.meta_desc_content,
                op.overall_seo_score,
                op.h1_content,
                c.word_count,
                c.content_type,
                c.search_intent,
                c.keyword_density
            FROM seo_on_page op
            LEFT JOIN contents c ON op.id = c.seo_on_page_id
            WHERE op.keyword = %s
            ORDER BY op.rank ASC
        """

        with db_config.get_cursor() as cur:
            cur.execute(query, (keyword,))
            return [dict(row) for row in cur.fetchall()]
