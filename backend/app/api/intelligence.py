import asyncio
import time

from fastapi import APIRouter, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

from backend.app.intelligence.detector import analyze_project
from backend.app.intelligence.github import (
    GitHubImportError,
    clone_public_repository,
)
from backend.app.intelligence.workflow_bundle import router_bundle
from backend.app.intelligence.workflow_repository import scan_public_workflows
from backend.app.uploads.storage import SESSION_SECONDS

router = APIRouter(prefix="/intelligence", tags=["Project Intelligence"])


class GitHubImportRequest(BaseModel):
    url: str = Field(min_length=1, max_length=300)


class WorkflowScan(GitHubImportRequest):
    previous: str | None = Field(default=None, pattern="^[a-f0-9]{40}$")


@router.post("/workflow-impact")
async def workflow_impact(request: Request, payload: WorkflowScan):
    lock = request.app.state.workflow_scan_lock
    if lock.locked():
        raise HTTPException(429, "Another scan is running. Retry shortly.")
    async with lock:
        try:
            return await asyncio.to_thread(
                scan_public_workflows, payload.url, payload.previous
            )
        except GitHubImportError as error:
            raise HTTPException(422, str(error)) from error
        except (ValueError, OSError) as error:
            raise HTTPException(
                422, "Incomplete Git history. Keep all workflow checks enabled."
            ) from error


@router.post("/workflow-router")
def workflow_router(policy: dict[str, list[str]]):
    try:
        archive = router_bundle(policy)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return Response(
        archive,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="quantci-pages.zip"'},
    )


@router.get("/uploads/{upload_id}")
async def analyze_uploaded_project(
    request: Request,
    upload_id: str,
    x_upload_token: str = Header(default=""),
):
    store = request.app.state.upload_store
    store.get(upload_id, x_upload_token)

    project_path = store.root / upload_id / "project"

    try:
        return await asyncio.to_thread(analyze_project, project_path)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/github", status_code=201)
async def import_github_project(
    request: Request,
    payload: GitHubImportRequest,
):
    store = request.app.state.upload_store

    if request.app.state.upload_lock.locked():
        raise HTTPException(
            status_code=429,
            detail="Another import or upload is processing",
        )

    async with request.app.state.upload_lock:
        upload_id, token, folder = store.create()

        destination = folder / "project"

        try:
            repository = await asyncio.to_thread(
                clone_public_repository,
                payload.url,
                destination,
            )

            analysis = await asyncio.to_thread(
                analyze_project,
                destination,
            )

            metadata = {
                "upload_id": upload_id,
                "token": token,
                "created_at": time.time(),
                "expires_at": time.time() + SESSION_SECONDS,
                "status": "quarantined",
                "source": "github",
                **repository,
            }

            store.save_metadata(upload_id, metadata)

            return {
                "upload_id": upload_id,
                "access_token": token,
                "status": "quarantined",
                "repository": repository,
                "analysis": analysis,
            }

        except GitHubImportError as exc:
            store.delete(upload_id)
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            ) from exc

        except Exception:
            store.delete(upload_id)
            raise
