import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import Config
from app.skills.registry import SkillRegistry
from app.services.github_client import GitHubClient
from app.services.ai_client import AIClient
from app.pipeline import run_pipeline


router = APIRouter(prefix="/api")


class AnalyzeRequest(BaseModel):
    pr_url: str = Field(..., description="GitHub PR URL")
    api_key: str = Field(..., description="User AI API key (not stored)")
    provider: str = Field(default="openai", description="AI provider: openai, anthropic, ollama, openai_compatible")
    model: str = Field(default="gpt-4o", description="Model name")
    skill_id: str = Field(default="general_review", description="Skill to use")
    api_base: str = Field(default="", description="Custom API base URL")
    github_token: str = Field(default="", description="GitHub token (optional for public repos)")


@router.get("/skills")
async def list_skills():
    config = Config()
    registry = SkillRegistry(config.skills_dir)
    return [s.to_frontend() for s in registry.list_all()]


@router.get("/models")
async def list_models():
    return {
        provider_id: {
            "label": info["label"],
            "default_base": info["default_base"],
            "models": info["models"],
        }
        for provider_id, info in AIClient.PROVIDERS.items()
    }


@router.post("/analyze")
async def analyze_pr(req: AnalyzeRequest):
    config = Config()
    registry = SkillRegistry(config.skills_dir)
    skill = registry.get(req.skill_id)
    if not skill:
        raise HTTPException(404, f"Skill not found: {req.skill_id}")

    gh = GitHubClient(token=req.github_token, timeout=config.github_timeout)
    ai = AIClient(
        provider=req.provider, api_key=req.api_key, model=req.model,
        api_base=req.api_base, timeout=config.ai_timeout, retry=config.ai_retry,
    )

    try:
        owner, repo, pr_number = gh.parse_pr_url(req.pr_url)
    except ValueError as e:
        raise HTTPException(400, str(e))

    async def event_stream():
        try:
            async for event in run_pipeline(gh, ai, skill, owner, repo, pr_number):
                yield f"event: {event['event']}\ndata: {json.dumps(event['data'], ensure_ascii=False)}\n\n"
        except Exception as e:
            import traceback
            msg = str(e)
            if "SSL" in msg or "ssl" in msg.lower() or "UNEXPECTED_EOF" in msg:
                msg += "\n\nTip: Try setting environment variable SSL_VERIFY=false to bypass SSL verification."
            yield f"event: error\ndata: {json.dumps({'message': msg, 'trace': traceback.format_exc()}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
