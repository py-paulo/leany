import os
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path

from config import BASE_DIR


class ScrapingJob(ABC):

    @abstractmethod
    def start(self, execution_id: str) -> None:
        pass


class LocalScrapingJob(ScrapingJob):

    def __init__(self, python_path: str, project_root: str, websocket_url: str, popen=subprocess.Popen):
        self.python_path = python_path
        self.project_root = project_root
        self.websocket_url = websocket_url
        self._popen = popen

    def start(self, execution_id: str) -> None:
        python_path = Path(self.python_path)
        project_root = Path(self.project_root)
        if not python_path.is_file():
            raise FileNotFoundError(f"Python não encontrado: {python_path}")
        if not project_root.is_dir():
            raise FileNotFoundError(f"Raiz do projeto não encontrada: {project_root}")
        environment = os.environ.copy()
        environment["EXECUTION_ID"] = execution_id
        environment["WEBSOCKET_URL"] = self.websocket_url
        environment["WEB_ROOT"] = str(BASE_DIR)
        self._popen(
            [str(python_path), "job.py"],
            cwd=str(project_root),
            env=environment,
        )


def build_job() -> ScrapingJob:
    from config import JOB_STRATEGY, PROJECT_ROOT, PYTHON_PATH, WEBSOCKET_URL

    if JOB_STRATEGY == "local":
        return LocalScrapingJob(PYTHON_PATH, PROJECT_ROOT, WEBSOCKET_URL)
    raise RuntimeError(f"Unsupported JOB_STRATEGY: {JOB_STRATEGY}")
