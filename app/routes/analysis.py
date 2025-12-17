"""
API routes for analysis endpoints
"""
from fastapi import APIRouter, HTTPException, status, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from typing import Optional, List
from app.services.analysis_service import AnalysisService
from app.services.content_generator import ContentGeneratorService
from app.services.keyword_analyzer import run_keyword_analysis, get_job_status, get_all_jobs
from app.services.pdf_generator import pdf_generator
from app.services.pdf_analyzer import pdf_analyzer
from app.schemas.analysis import (
    AnalysisSubmitRequest,
    AnalysisSubmitResponse,
    KeywordSummary,
    AnalysisSummary,
    AnalysisDetail,
    Stats
)

router = APIRouter(prefix="/api", tags=["analysis"])
service = AnalysisService()

# Initialize content generator (lazy loading to avoid startup errors)
_content_generator = None

def get_content_generator():
    global _content_generator
    if _content_generator is None:
        try:
            _content_generator = ContentGeneratorService()
        except ValueError as e:
            raise HTTPException(status_code=500, detail=str(e))
    return _content_generator


@router.post("/analysis/submit", response_model=AnalysisSubmitResponse, status_code=status.HTTP_201_CREATED)
async def submit_analysis(request: AnalysisSubmitRequest):
    """
    Submit analysis from google_search_tool

    - **keyword**: Search keyword
    - **url**: URL analyzed
    - **rank**: Ranking position
    - **markdown_path**: Path to analysis markdown file
    """
    try:
        result = service.submit_analysis(request)
        print(f"✅ Saved analysis: {request.keyword} - {request.url}")
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        print(f"❌ Error saving analysis: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/keywords", response_model=dict)
async def get_keywords():
    """
    Get all keywords with summary stats

    Returns:
    - List of keywords with total_urls, avg_score, last_analysis
    """
    try:
        keywords = service.get_keywords()
        return {
            "success": True,
            "data": [k.dict() for k in keywords],
            "count": len(keywords)
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/analysis", response_model=dict)
async def get_analyses(keyword: Optional[str] = None, limit: int = 50):
    """
    Get analysis summaries

    - **keyword**: Filter by keyword (optional)
    - **limit**: Maximum results (default 50)
    """
    try:
        analyses = service.get_analyses(keyword=keyword, limit=limit)
        return {
            "success": True,
            "data": [a.dict() for a in analyses],
            "count": len(analyses)
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/analysis/{analysis_id}", response_model=dict)
async def get_analysis_detail(analysis_id: int):
    """
    Get full analysis detail

    - **analysis_id**: Analysis ID
    """
    try:
        detail = service.get_analysis_detail(analysis_id)
        return {
            "success": True,
            "data": detail.dict()
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.delete("/analysis/{analysis_id}", response_model=dict)
async def delete_analysis(analysis_id: int):
    """
    Delete an analysis

    - **analysis_id**: Analysis ID
    """
    try:
        service.delete_analysis(analysis_id)
        return {
            "success": True,
            "message": f"Deleted analysis {analysis_id}"
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/stats", response_model=dict)
async def get_stats():
    """
    Get overall statistics

    Returns:
    - total_analyses: Total number of analyses
    - total_keywords: Total unique keywords
    - average_score: Average SEO score
    - latest_analysis: Most recent analysis
    """
    try:
        stats = service.get_stats()
        return {
            "success": True,
            "data": stats.dict()
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/keyword/{keyword}/generate-content", response_model=dict)
async def generate_content_for_keyword(keyword: str, model: str = "deepseek"):
    """
    Generate optimized content based on competitor analysis for a keyword

    - **keyword**: The keyword to generate content for
    - **model**: AI model to use ("deepseek" or "gemini"). Default: deepseek

    Returns:
    - Generated SEO-optimized content in Markdown format
    - Competitor analysis summary
    """
    try:
        # Validate model
        if model not in ["deepseek", "gemini"]:
            model = "deepseek"

        generator = get_content_generator()
        result = generator.generate_content(keyword, model=model)

        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result.get("error", "Failed to generate content")
            )

        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error generating content: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/keyword/{keyword}/urls", response_model=dict)
async def get_urls_by_keyword(keyword: str):
    """
    Get all URLs analyzed for a specific keyword

    - **keyword**: The keyword to search for

    Returns:
    - List of URLs with their analysis summary (rank, score, title, etc.)
    """
    try:
        urls = service.get_urls_by_keyword(keyword)
        return {
            "success": True,
            "keyword": keyword,
            "data": urls,
            "count": len(urls)
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# ======================= Generated Contents APIs =======================

@router.get("/generated-contents", response_model=dict)
async def get_all_generated_contents():
    """
    Get all generated contents

    Returns:
    - List of all generated contents with metadata
    """
    try:
        generator = get_content_generator()
        contents = generator.get_all_generated_contents()
        return {
            "success": True,
            "data": contents,
            "count": len(contents)
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/generated-contents/{content_id}", response_model=dict)
async def get_generated_content_by_id(content_id: int):
    """
    Get a specific generated content by ID

    - **content_id**: The ID of the generated content

    Returns:
    - Full generated content including markdown
    """
    try:
        generator = get_content_generator()
        content = generator.get_generated_content_by_id(content_id)
        if not content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Generated content with ID {content_id} not found"
            )
        return {
            "success": True,
            "data": content
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.delete("/generated-contents/{content_id}", response_model=dict)
async def delete_generated_content(content_id: int):
    """
    Delete a generated content by ID

    - **content_id**: The ID of the generated content to delete
    """
    try:
        generator = get_content_generator()
        deleted = generator.delete_generated_content(content_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Generated content with ID {content_id} not found"
            )
        return {
            "success": True,
            "message": f"Deleted generated content {content_id}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# ======================= Keyword Analysis APIs =======================

@router.post("/analyze-keyword", response_model=dict)
async def analyze_keyword(keywords: str, num_results: int = 10):
    """
    Bắt đầu phân tích keyword mới (mở Chrome ẩn danh, search Google, phân tích top kết quả)

    - **keywords**: Từ khóa cần phân tích (nhiều keywords cách nhau bằng dấu phẩy)
    - **num_results**: Số lượng kết quả mỗi keyword (mặc định 10)

    Ví dụ:
    - 1 keyword: "thiết kế website"
    - Nhiều keywords: "thiết kế website, thiết kế app, SEO"

    Returns:
    - job_id: ID để theo dõi tiến độ
    - keywords: Danh sách keywords
    - message: Hướng dẫn theo dõi
    """
    try:
        if not keywords or not keywords.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Keywords không được để trống"
            )

        # Parse keywords (split by comma)
        keyword_list = [k.strip() for k in keywords.split(",") if k.strip()]

        if not keyword_list:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không tìm thấy keyword hợp lệ"
            )

        result = run_keyword_analysis(keyword_list, num_results)
        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error starting keyword analysis: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/analyze-keyword/status/{job_id}", response_model=dict)
async def get_analysis_job_status(job_id: str):
    """
    Kiểm tra trạng thái của job phân tích keyword

    - **job_id**: ID của job

    Returns:
    - status: running/completed/failed
    - output: Các dòng log gần nhất
    """
    try:
        job = get_job_status(job_id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job {job_id} không tồn tại"
            )
        return {
            "success": True,
            "data": job
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/analyze-keyword/jobs", response_model=dict)
async def get_all_analysis_jobs():
    """
    Lấy danh sách tất cả các jobs phân tích

    Returns:
    - List các jobs với trạng thái
    """
    try:
        jobs = get_all_jobs()
        return {
            "success": True,
            "data": list(jobs.values()),
            "count": len(jobs)
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# ======================= PDF Export APIs =======================

@router.get("/generated-contents/{content_id}/pdf")
async def export_generated_content_to_pdf(content_id: int):
    """
    Export bài viết đã generate ra PDF

    - **content_id**: ID của bài viết

    Returns:
    - PDF file download
    """
    try:
        generator = get_content_generator()
        content = generator.get_generated_content_by_id(content_id)

        if not content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Generated content with ID {content_id} not found"
            )

        # Generate PDF
        pdf_buffer = pdf_generator.generate_content_pdf(content)

        # Create filename - ASCII only for header compatibility
        filename = f"content_{content_id}.pdf"

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error exporting PDF: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/analysis/{analysis_id}/pdf")
async def export_analysis_to_pdf(analysis_id: int):
    """
    Export báo cáo phân tích SEO ra PDF

    - **analysis_id**: ID của analysis

    Returns:
    - PDF file download
    """
    try:
        detail = service.get_analysis_detail(analysis_id)

        # Convert to dict for PDF generator
        analysis_data = {
            'keyword': detail.keyword,
            'url': detail.url,
            'rank': detail.rank,
            'full_report_md': detail.full_report_md,
            'article_content': getattr(detail, 'article_content', '')
        }

        # Generate PDF
        pdf_buffer = pdf_generator.generate_analysis_pdf(analysis_data)

        # Create filename - ASCII only for header compatibility
        filename = f"analysis_{analysis_id}.pdf"

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        print(f"Error exporting analysis PDF: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# ======================= PDF Upload & Generate APIs =======================

@router.post("/generate-from-pdf", response_model=dict)
async def generate_content_from_pdf(
    files: List[UploadFile] = File(...),
    keyword: str = Form(...),
    model: str = Form(default="gemini"),
    custom_prompt: Optional[str] = Form(default=None)
):
    """
    Upload multiple PDF analysis reports and generate optimized content

    - **files**: PDF files to analyze (1-10 files)
    - **keyword**: Target keyword for the new content
    - **model**: AI model to use ("deepseek" or "gemini"). Default: gemini
    - **custom_prompt**: Optional custom instructions

    Returns:
    - Generated SEO-optimized content based on PDF analyses
    """
    try:
        # Validate files
        if not files or len(files) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least 1 PDF file is required"
            )

        if len(files) > 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Maximum 10 PDF files allowed"
            )

        # Validate model
        if model not in ["deepseek", "gemini"]:
            model = "gemini"

        # Read PDF contents
        pdf_contents = []
        for file in files:
            if not file.filename.lower().endswith('.pdf'):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File {file.filename} is not a PDF"
                )
            content = await file.read()
            pdf_contents.append(content)

        # Extract text from PDFs
        pdf_texts = pdf_analyzer.extract_text_from_multiple_pdfs(pdf_contents)

        # Generate content
        result = pdf_analyzer.generate_content_from_analyses(
            pdf_texts=pdf_texts,
            keyword=keyword,
            model=model,
            custom_prompt=custom_prompt
        )

        if result.get("success"):
            # Save to database
            generator = get_content_generator()
            content_id = generator.save_generated_content(
                keyword=keyword,
                content_md=result.get("content_md", ""),
                title_tag=result.get("title_tag", ""),
                meta_description=result.get("meta_description", ""),
                word_count=result.get("word_count", 0),
                competitors_analyzed=len(pdf_texts)
            )
            result["id"] = content_id

        return result

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        print(f"Error generating from PDF: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


from pydantic import BaseModel

class ExportContentPdfRequest(BaseModel):
    keyword: str
    title: str
    content_md: str
    word_count: int = 0


@router.post("/export-content-pdf")
async def export_content_to_pdf(request: ExportContentPdfRequest):
    """
    Export generated content directly to PDF (without saving to database)

    - **keyword**: Keyword for the content
    - **title**: Title of the article
    - **content_md**: Markdown content to export
    - **word_count**: Word count of the content

    Returns:
    - PDF file download
    """
    try:
        # Create content dict for PDF generator
        content = {
            'keyword': request.keyword,
            'title_tag': request.title,
            'content_md': request.content_md,
            'word_count': request.word_count,
            'meta_description': '',
            'competitors_analyzed': 0,
            'created_at': None
        }

        # Generate PDF
        pdf_buffer = pdf_generator.generate_content_pdf(content)

        # Create filename
        safe_keyword = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in request.keyword)
        safe_keyword = safe_keyword.replace(' ', '_')[:30]
        filename = f"{safe_keyword}_article.pdf"

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    except Exception as e:
        print(f"Error exporting content to PDF: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
