"""
Service để chạy phân tích keyword - Full pipeline:
1. Google search (google_search_tool.py) - mở Chrome ẩn danh, lấy top results
2. Analyze competitors (comprehensive_analyzer.py) - phân tích SEO chi tiết
3. Save to database (save_to_db.py) - lưu vào PostgreSQL
"""
import subprocess
import threading
import os
from datetime import datetime
from typing import Dict, Optional, List

# Track trạng thái các job đang chạy
_running_jobs: Dict[str, dict] = {}


def get_job_status(job_id: str) -> Optional[dict]:
    """Lấy trạng thái của job"""
    return _running_jobs.get(job_id)


def get_all_jobs() -> Dict[str, dict]:
    """Lấy tất cả jobs"""
    return _running_jobs


def run_keyword_analysis(keywords: List[str], num_results: int = 10) -> dict:
    """
    Chạy FULL PIPELINE phân tích keywords trong background:
    1. Google search → lấy top results
    2. Comprehensive analyze → phân tích SEO + crawl nội dung bài viết
    3. Save to DB → lưu tất cả vào PostgreSQL

    Args:
        keywords: Danh sách từ khóa cần phân tích
        num_results: Số lượng kết quả mỗi keyword (mặc định 10)

    Returns:
        Dict với job_id để theo dõi
    """
    import uuid

    job_id = str(uuid.uuid4())[:8]

    # Tạo job entry
    _running_jobs[job_id] = {
        "job_id": job_id,
        "keywords": keywords,
        "num_results": num_results,
        "total_keywords": len(keywords),
        "status": "running",
        "current_step": "starting",
        "steps_completed": [],
        "started_at": datetime.now().isoformat(),
        "finished_at": None,
        "error": None,
        "output": []
    }

    def run_in_background():
        try:
            project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            venv_python = os.path.join(project_dir, ".venv", "bin", "python")

            output_lines = []

            def run_script(script_name, args=None, step_name=""):
                """Helper để chạy script và capture output"""
                _running_jobs[job_id]["current_step"] = step_name
                output_lines.append(f"\n{'='*60}")
                output_lines.append(f"🚀 STEP: {step_name}")
                output_lines.append(f"{'='*60}")

                script_path = os.path.join(project_dir, script_name)
                cmd = [venv_python, script_path]
                if args:
                    cmd.extend(args)

                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    cwd=project_dir
                )

                for line in iter(process.stdout.readline, ''):
                    if line:
                        output_lines.append(line.strip())
                        _running_jobs[job_id]["output"] = output_lines[-200:]

                process.wait()

                if process.returncode == 0:
                    _running_jobs[job_id]["steps_completed"].append(step_name)
                    output_lines.append(f"✅ {step_name} completed!")
                    return True
                else:
                    output_lines.append(f"❌ {step_name} failed with code {process.returncode}")
                    return False

            # STEP 1: Google Search + AI Analysis + Save to DB (all in one)
            # google_search_tool.py now handles:
            # - Google search
            # - AI analysis with DeepSeek
            # - Send to API (save to DB)
            # - Auto cleanup files
            keywords_str = ",".join(keywords)
            if not run_script("google_search_tool.py", [keywords_str, str(num_results)], "Google Search"):
                raise Exception("Google Search failed")

            # Done!
            _running_jobs[job_id]["status"] = "completed"
            _running_jobs[job_id]["current_step"] = "done"
            _running_jobs[job_id]["finished_at"] = datetime.now().isoformat()
            output_lines.append(f"\n{'='*60}")
            output_lines.append("🎉 FULL PIPELINE COMPLETED!")
            output_lines.append(f"{'='*60}")
            _running_jobs[job_id]["output"] = output_lines[-200:]

        except Exception as e:
            _running_jobs[job_id]["status"] = "failed"
            _running_jobs[job_id]["error"] = str(e)
            _running_jobs[job_id]["finished_at"] = datetime.now().isoformat()

    # Chạy trong thread riêng
    thread = threading.Thread(target=run_in_background, daemon=True)
    thread.start()

    return {
        "success": True,
        "job_id": job_id,
        "keywords": keywords,
        "total_keywords": len(keywords),
        "num_results": num_results,
        "pipeline_steps": [
            "1. Google Search - tìm kiếm top results",
            "2. AI Analysis - phân tích SEO với DeepSeek AI",
            "3. Save to DB - tự động lưu vào PostgreSQL",
            "4. Cleanup - xóa file tạm (md, csv)"
        ],
        "message": f"Đã bắt đầu FULL PIPELINE cho {len(keywords)} keyword(s). Dùng GET /api/analyze-keyword/status/{job_id} để theo dõi tiến độ."
    }
