from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.models.schemas import RouteProcessResponse
from app.services.excel_processor import RouteProcessorError, get_job_file, process_excel
from app.settings import settings

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title=settings.app_name,
    description="Aplicação web e API para limpar, validar, classificar e exportar listas de rotas de entregas.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
def index() -> FileResponse:
    return FileResponse(BASE_DIR / "templates" / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/rotas/optimizar", response_model=RouteProcessResponse)
async def optimizar_rotas(
    file: UploadFile = File(..., description="Ficheiro Excel .xlsx, .xls ou .csv com a lista diária de entregas."),
    country: str = Form(default="PT"),
    use_google: bool = Form(default=False),
) -> RouteProcessResponse:
    filename = file.filename or "lista.xlsx"
    if not filename.lower().endswith((".xlsx", ".xls", ".csv")):
        raise HTTPException(status_code=400, detail="Envie um ficheiro Excel .xlsx, .xls ou .csv")

    suffix = Path(filename).suffix or ".xlsx"
    temp_path: Path | None = None
    try:
        with NamedTemporaryFile(delete=False, suffix=suffix) as temp:
            temp.write(await file.read())
            temp_path = Path(temp.name)

        return await process_excel(file_path=temp_path, country=country, use_google=use_google)
    except RouteProcessorError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except Exception:
                pass


@app.get("/api/rotas/{job_id}/download/xlsx")
def download_xlsx(job_id: str) -> FileResponse:
    try:
        path = get_job_file(job_id, "xlsx")
    except RouteProcessorError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return FileResponse(
        path,
        filename="rotas_corrigidas.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.get("/api/rotas/{job_id}/download/json")
def download_json(job_id: str) -> FileResponse:
    try:
        path = get_job_file(job_id, "json")
    except RouteProcessorError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return FileResponse(path, filename="rotas_corrigidas.json", media_type="application/json")
