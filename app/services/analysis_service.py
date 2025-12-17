"""
Service layer for business logic
Coordinates between repositories and external services
"""
import os
from typing import List, Optional, Dict, Any
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.analysis import (
    AnalysisSubmitRequest,
    AnalysisSubmitResponse,
    KeywordSummary,
    AnalysisSummary,
    AnalysisDetail,
    Stats
)


class AnalysisService:
    """Service for SEO analysis business logic"""

    def __init__(self):
        self.repository = AnalysisRepository()

    def submit_analysis(self, request: AnalysisSubmitRequest) -> AnalysisSubmitResponse:
        """
        Process and save analysis from tool

        Args:
            request: Analysis submission data

        Returns:
            Response with save status

        Raises:
            FileNotFoundError: If markdown file not found
            ValueError: If parsing fails
        """
        # Validate markdown file exists
        if not os.path.exists(request.markdown_path):
            raise FileNotFoundError(f"Markdown file not found: {request.markdown_path}")

        # Import save_to_db functions
        from save_to_db import parse_analysis_file, save_to_database

        # Parse markdown
        seo_data, content_data = parse_analysis_file(request.markdown_path)

        if not seo_data or not content_data:
            raise ValueError("Failed to parse analysis file")

        # Save to database
        seo_on_page_id = save_to_database(seo_data, content_data)

        # Delete markdown file after successful save
        try:
            os.remove(request.markdown_path)
        except Exception as e:
            print(f"Warning: Could not delete markdown file: {e}")

        return AnalysisSubmitResponse(
            success=True,
            message="Analysis saved successfully",
            keyword=request.keyword,
            url=request.url,
            seo_on_page_id=seo_on_page_id
        )

    def get_keywords(self) -> List[KeywordSummary]:
        """Get all keywords with summary stats"""
        data = self.repository.get_all_keywords()
        return [KeywordSummary(**item) for item in data]

    def get_analyses(
        self,
        keyword: Optional[str] = None,
        limit: int = 50
    ) -> List[AnalysisSummary]:
        """
        Get analysis summaries

        Args:
            keyword: Filter by keyword
            limit: Maximum results

        Returns:
            List of analysis summaries
        """
        data = self.repository.get_analyses(keyword=keyword, limit=limit)
        return [AnalysisSummary(**item) for item in data]

    def get_analysis_detail(self, analysis_id: int) -> Optional[AnalysisDetail]:
        """
        Get full analysis detail

        Args:
            analysis_id: Analysis ID

        Returns:
            Full analysis detail or None

        Raises:
            ValueError: If analysis not found
        """
        data = self.repository.get_analysis_by_id(analysis_id)

        if not data:
            raise ValueError(f"Analysis with ID {analysis_id} not found")

        return AnalysisDetail(**data)

    def delete_analysis(self, analysis_id: int) -> bool:
        """
        Delete an analysis

        Args:
            analysis_id: Analysis ID

        Returns:
            True if deleted

        Raises:
            ValueError: If analysis not found
        """
        deleted = self.repository.delete_analysis(analysis_id)

        if not deleted:
            raise ValueError(f"Analysis with ID {analysis_id} not found")

        return True

    def get_stats(self) -> Stats:
        """Get overall statistics"""
        data = self.repository.get_stats()
        return Stats(**data)

    def get_urls_by_keyword(self, keyword: str) -> List[Dict[str, Any]]:
        """
        Get all URLs analyzed for a specific keyword

        Args:
            keyword: The keyword to search for

        Returns:
            List of URLs with analysis summary
        """
        return self.repository.get_urls_by_keyword(keyword)
