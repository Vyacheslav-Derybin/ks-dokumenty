#!/usr/bin/env python3
# =============================================================================
# Контур форм КС-2/КС-3
# Загрузка образцов, инструкций, генерация комплектов документов
# =============================================================================

import os
import json
import shutil
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime

# ── Пути ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
FORMS_DIR = BASE_DIR / "forms"
SAMPLES_DIR = FORMS_DIR / "samples"
TEMPLATES_DIR = FORMS_DIR / "templates"
INSTRUCTIONS_DIR = BASE_DIR / "instructions"
OUTPUT_DIR = BASE_DIR / "documents" / "output"

for d in [FORMS_DIR, SAMPLES_DIR, TEMPLATES_DIR, INSTRUCTIONS_DIR, OUTPUT_DIR]:
    d.mkdir(parents=True, exist_ok=True)


class FormsContour:
    """Контур форм: образцы, инструкции, генерация документов."""

    def __init__(self):
        self._samples_cache: Dict[str, str] = {}
        self._instructions_cache: Dict[str, str] = {}

    # ── Образцы форм ──────────────────────────────────────────────────────
    def list_samples(self) -> List[Dict[str, str]]:
        """Список доступных образцов форм."""
        samples = []
        if SAMPLES_DIR.exists():
            for f in SAMPLES_DIR.iterdir():
                if f.is_file():
                    samples.append({
                        "name": f.name,
                        "path": str(f),
                        "size": f.stat().st_size,
                        "type": f.suffix.lstrip("."),
                    })
        return samples

    def get_sample(self, name: str) -> Optional[str]:
        """Получить содержимое образца по имени файла."""
        if name in self._samples_cache:
            return self._samples_cache[name]
        path = SAMPLES_DIR / name
        if path.exists():
            content = path.read_text(encoding="utf-8")
            self._samples_cache[name] = content
            return content
        return None

    # ── Инструкции ────────────────────────────────────────────────────────
    def list_instructions(self) -> List[Dict[str, str]]:
        """Список доступных инструкций."""
        instructions = []
        if INSTRUCTIONS_DIR.exists():
            for f in INSTRUCTIONS_DIR.iterdir():
                if f.is_file() and f.suffix == ".md":
                    instructions.append({
                        "name": f.name,
                        "path": str(f),
                    })
        return instructions

    def get_instruction(self, name: str) -> Optional[str]:
        """Получить инструкцию по имени файла."""
        if name in self._instructions_cache:
            return self._instructions_cache[name]
        path = INSTRUCTIONS_DIR / name
        if path.exists():
            content = path.read_text(encoding="utf-8")
            self._instructions_cache[name] = content
            return content
        return None

    # ── Генерация комплекта ───────────────────────────────────────────────
    def generate_package(self, project_id: str, documents: List[Dict[str, str]]) -> Dict[str, Any]:
        """Сгенерировать комплект документов для проекта."""
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        generated = []

        for doc in documents:
            out_name = doc.get("name", f"document_{project_id}.pdf")
            out_path = OUTPUT_DIR / out_name
            # Заглушка: копируем образец как результат генерации
            sample = self.get_sample("KS-2-sample.html")
            if sample:
                out_path.write_text(sample, encoding="utf-8")
            generated.append({
                "name": out_name,
                "path": str(out_path),
                "download_url": f"/output/{out_name}",
                "size": out_path.stat().st_size if out_path.exists() else 0,
            })

        return {
            "project_id": project_id,
            "documents": generated,
            "generated_at": datetime.now().isoformat(),
        }


# ── Глобальный экземпляр ──────────────────────────────────────────────────
forms_contour = FormsContour()
