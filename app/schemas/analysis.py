"""
Pydantic schemas for API request/response validation
"""
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Union, Any
from datetime import datetime


class AnalysisSubmitRequest(BaseModel):
    """Request model for submitting analysis"""
    keyword: str = Field(..., min_length=1, description="Search keyword")
    url: str = Field(..., description="URL analyzed")
    rank: int = Field(..., ge=1, description="Ranking position")
    markdown_path: str = Field(..., description="Path to analysis markdown file")
    csv_path: Optional[str] = Field(None, description="Path to CSV file")
    screenshot_paths: Optional[List[str]] = Field(None, description="Paths to screenshots")


class AnalysisSubmitResponse(BaseModel):
    """Response after submitting analysis"""
    success: bool
    message: str
    keyword: str
    url: str
    seo_on_page_id: Optional[int] = None


class KeywordSummary(BaseModel):
    """Summary of keyword analysis"""
    keyword: str
    total_urls: int
    avg_score: Optional[float]
    last_analysis: Optional[datetime]


class AnalysisSummary(BaseModel):
    """Summary view of analysis"""
    id: int
    url: str
    base_url: str
    keyword: str
    rank: int
    analysis_date: datetime
    title_tag_content: str
    title_tag_length: int
    meta_desc_content: Optional[str]
    meta_desc_length: Optional[int]
    h1_content: Optional[str]
    overall_seo_score: Optional[float]
    overall_explanation: Optional[str]
    word_count: Optional[int]
    keyword_density: Optional[float]
    search_intent: Optional[str]
    strength_1: Optional[str]
    strength_2: Optional[str]
    strength_3: Optional[str]
    weakness_1: Optional[str]
    weakness_2: Optional[str]
    weakness_3: Optional[str]
    final_recommendation: Optional[str]


class AnalysisDetail(BaseModel):
    """Full detail view of analysis"""
    # All fields from seo_on_page and contents tables
    id: int
    url: str
    base_url: Optional[str]
    keyword: str
    rank: int
    analysis_date: datetime

    # Title Tag
    title_tag_content: str
    title_tag_length: int
    title_tag_keyword_position: Optional[Union[int, str]]  # Can be int or "không"
    title_tag_has_number: Optional[bool]
    title_tag_separator: Optional[str]
    title_tag_ctr_score: Optional[float]
    title_tag_evaluation: Optional[str]

    # Meta Description
    meta_desc_content: Optional[str]
    meta_desc_length: Optional[int]
    meta_desc_has_keywords: Optional[bool]
    meta_desc_structure: Optional[str]
    meta_desc_persuasion_score: Optional[float]
    meta_desc_evaluation: Optional[str]

    # URL
    url_structure: Optional[str]
    url_has_keyword: Optional[bool]
    url_is_clean: Optional[bool]
    url_parent_category: Optional[str]
    url_score: Optional[float]
    url_evaluation: Optional[str]

    # Headings
    h1_content: Optional[str]
    h1_matches_title: Optional[bool]
    h1_has_keyword: Optional[bool]
    h1_evaluation: Optional[str]
    h2_list: Optional[List[str]]
    h2_count: Optional[int]
    h2_analysis: Optional[str]
    h3_list: Optional[List[str]]
    h3_count: Optional[int]
    h3_analysis: Optional[str]
    heading_structure_score: Optional[float]
    heading_evaluation: Optional[str]

    # Images
    image_count: Optional[int]
    image_filename_analysis: Optional[str]
    image_alt_text_analysis: Optional[str]
    image_type: Optional[str]
    image_quality_score: Optional[float]
    image_evaluation: Optional[str]

    # Internal Links
    internal_links_count: Optional[int]
    internal_links_destinations: Optional[Union[str, List[str]]]
    internal_anchor_text_analysis: Optional[str]
    internal_links_score: Optional[float]
    internal_links_evaluation: Optional[str]

    # External Links
    external_links_count: Optional[int]
    external_links_sources: Optional[Union[str, List[str]]]
    external_quality_score: Optional[float]
    external_has_target_blank: Optional[bool]
    external_links_evaluation: Optional[str]

    # UX
    speed_rating: Optional[str]
    speed_has_ads: Optional[bool]
    speed_score: Optional[float]
    speed_evaluation: Optional[str]
    design_responsive: Optional[bool]
    design_spacing_quality: Optional[str]
    design_professional_score: Optional[float]
    design_evaluation: Optional[str]
    interaction_has_comments: Optional[bool]
    interaction_has_social_share: Optional[bool]
    interaction_engagement_score: Optional[float]
    interaction_evaluation: Optional[str]

    # Overall
    overall_seo_score: Optional[float]
    overall_explanation: Optional[str]
    people_also_search: Optional[List[str]]
    full_report_md: Optional[str]
    article_content: Optional[str]

    # Content
    main_keyword: Optional[str]
    lsi_keywords: Optional[List[str]]
    keyword_in_first_100_words: Optional[bool]
    keyword_density: Optional[float]
    keyword_evaluation: Optional[str]
    word_count: Optional[int]
    content_length_rating: Optional[str]
    topic_coverage: Optional[Union[str, List[str]]]  # Can be string or list
    topic_coverage_score: Optional[float]
    topic_evaluation: Optional[str]
    has_bullet_points: Optional[bool]
    has_numbered_list: Optional[bool]
    has_bold_italic: Optional[bool]
    has_blockquote: Optional[bool]
    paragraph_length: Optional[str]
    readability_score: Optional[float]
    structure_evaluation: Optional[str]
    content_type: Optional[str]
    search_intent: Optional[str]
    intent_match_score: Optional[float]
    intent_evaluation: Optional[str]
    unique_value_proposition: Optional[str]
    has_comparison_table: Optional[bool]
    has_original_media: Optional[bool]
    uvp_score: Optional[float]
    uvp_evaluation: Optional[str]
    has_faq: Optional[bool]
    faq_questions_list: Optional[List[str]]
    faq_has_schema: Optional[bool]
    faq_score: Optional[float]
    faq_evaluation: Optional[str]
    main_cta: Optional[str]
    cta_effectiveness_score: Optional[float]
    cta_evaluation: Optional[str]

    # Strategic
    strength_1: Optional[str]
    strength_2: Optional[str]
    strength_3: Optional[str]
    strength_4: Optional[str]
    strength_5: Optional[str]
    weakness_1: Optional[str]
    weakness_2: Optional[str]
    weakness_3: Optional[str]
    weakness_4: Optional[str]
    weakness_5: Optional[str]
    opportunity_1: Optional[str]
    opportunity_2: Optional[str]
    opportunity_3: Optional[str]
    opportunity_4: Optional[str]
    opportunity_5: Optional[str]
    final_recommendation: Optional[str]


class Stats(BaseModel):
    """Statistics summary"""
    total_analyses: int
    total_keywords: int
    average_score: float
    latest_analysis: Optional[dict]


# Remove ApiResponse class - not used
