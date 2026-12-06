#!/usr/bin/env python3
# =============================================================================
# Контур памяти агента КС-2/КС-3
# Реализация протокола SuperAgent: STATE + FACTS + DECISIONS + ERRORS + ENTITIES
# =============================================================================

import os
import json
import re
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime

# ── Пути контура ─────────────────────────────────────────────────────────────
MEMORY_DIR = Path(__file__).resolve().parent.parent.parent.parent / "memory"
FACTS_FILE = MEMORY_DIR / "FACTS.md"
DECISIONS_FILE = MEMORY_DIR / "DECISIONS.md"
ERRORS_FILE = MEMORY_DIR / "ERRORS.md"
ENTITIES_FILE = MEMORY_DIR / "ENTITIES.md"
STATE_FILE = MEMORY_DIR / "STATE.md"
INDEX_FILE = MEMORY_DIR / "index.jsonl"
SESSIONS_DIR = MEMORY_DIR / "sessions"

for d in [MEMORY_DIR, SESSIONS_DIR]:
    d.mkdir(parents=True, exist_ok=True)


class MemoryContour:
    """Контур памяти агента: поиск по фактам, решениям, ошибкам, сущностям."""

    def __init__(self):
        self._index: List[Dict[str, str]] = []
        self._load_index()

    # ── Загрузка индекса ──────────────────────────────────────────────────
    def _load_index(self):
        if INDEX_FILE.exists():
            with open(INDEX_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            self._index.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass

    # ── Поиск ─────────────────────────────────────────────────────────────
    def search(self, query: str, limit: int = 5) -> List[Dict[str, str]]:
        """Поиск по индексу контура. Возвращает наиболее релевантные записи."""
        query_lower = query.lower()
        results = []

        for entry in self._index:
            text = entry.get("text", "").lower()
            score = 0
            for word in query_lower.split():
                if word in text:
                    score += 1
            if score > 0:
                results.append({**entry, "_score": score})

        results.sort(key=lambda x: x["_score"], reverse=True)
        return results[:limit]

    def get_fact(self, fact_id: str) -> Optional[Dict[str, str]]:
        """Получить факт по ID."""
        for entry in self._index:
            if entry.get("id") == fact_id and entry.get("type") == "fact":
                return entry
        return None

    def get_decision(self, decision_id: str) -> Optional[Dict[str, str]]:
        """Получить решение по ID."""
        for entry in self._index:
            if entry.get("id") == decision_id and entry.get("type") == "decision":
                return entry
        return None

    # ── Запись нового факта ───────────────────────────────────────────────
    def add_fact(self, fact_id: str, text: str, category: str = "general"):
        """Добавить новый факт в контур."""
        entry = {
            "id": fact_id,
            "text": text,
            "type": "fact",
            "category": category,
            "status": "V",
            "checked": datetime.now().strftime("%Y-%m-%d"),
        }
        self._index.append(entry)
        self._save_index()
        return entry

    def add_decision(self, decision_id: str, text: str, category: str = "architecture"):
        """Добавить новое архитектурное решение."""
        entry = {
            "id": decision_id,
            "text": text,
            "type": "decision",
            "category": category,
            "status": "approved",
            "date": datetime.now().strftime("%Y-%m-%d"),
        }
        self._index.append(entry)
        self._save_index()
        return entry

    def _save_index(self):
        with open(INDEX_FILE, "w", encoding="utf-8") as f:
            for entry in self._index:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # ── Сессии ────────────────────────────────────────────────────────────
    def log_session(self, session_id: str, event: str, data: Any = None):
        """Записать событие в лог сессии."""
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        log_file = SESSIONS_DIR / f"{session_id}.jsonl"
        record = {
            "ts": datetime.now().isoformat(),
            "event": event,
            "data": data,
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def get_session_log(self, session_id: str) -> List[Dict[str, Any]]:
        """Получить лог сессии."""
        log_file = SESSIONS_DIR / f"{session_id}.jsonl"
        if not log_file.exists():
            return []
        records = []
        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        return records

    # ── Статистика контура ────────────────────────────────────────────────
    def stats(self) -> Dict[str, int]:
        counts = {}
        for entry in self._index:
            t = entry.get("type", "unknown")
            counts[t] = counts.get(t, 0) + 1
        return {
            "total": len(self._index),
            **counts,
        }


# ── Глобальный экземпляр контура ──────────────────────────────────────────
contour = MemoryContour()

# Предзаполнение базовыми фактами при импорте (если индекс пуст)
if contour.stats()["total"] == 0:
    contour.add_fact("F_BOOT_001", "Контур памяти агента КС-2/КС-3 инициализирован", "system")
    contour.add_decision("D_BOOT_001", "Контур памяти создан по протоколу SuperAgent", "system")
