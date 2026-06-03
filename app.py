"""
Auto Search Agent — PyQt5 Desktop Client
Подключается к FastAPI backend на localhost:8000
"""

import sys
import json
import threading
from typing import Optional

import httpx
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QFrame, QScrollArea,
    QStackedWidget, QComboBox, QSpinBox, QTextEdit, QSplitter,
    QGraphicsOpacityEffect, QSizePolicy, QProgressBar,
)
from PyQt5.QtCore import (
    Qt, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve,
    QTimer, QSize, QPoint,
)
from PyQt5.QtGui import (
    QFont, QColor, QPalette, QIcon, QPainter, QBrush,
    QLinearGradient, QPen, QPixmap, QFontMetrics,
)


# ─────────────────────────── Constants ──────────────────────────────

API_BASE = "http://localhost:8000/api/v1"

PALETTE = {
    "bg":        "#0d0f14",
    "surface":   "#141720",
    "surface2":  "#1c2030",
    "border":    "#252a3a",
    "accent":    "#4f8ef7",
    "accent2":   "#7c5cfc",
    "success":   "#3ecf8e",
    "warning":   "#f5a623",
    "error":     "#e05c5c",
    "text":      "#e8eaf0",
    "text_dim":  "#6b7280",
    "text_mid":  "#9ca3af",
}

STYLE_MAIN = f"""
QMainWindow, QWidget {{
    background-color: {PALETTE['bg']};
    color: {PALETTE['text']};
    font-family: 'Segoe UI', 'SF Pro Display', 'Inter', sans-serif;
}}
QScrollBar:vertical {{
    background: {PALETTE['surface']};
    width: 6px;
    border-radius: 3px;
}}
QScrollBar::handle:vertical {{
    background: {PALETTE['border']};
    border-radius: 3px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {PALETTE['accent']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ height: 0; }}
QToolTip {{
    background: {PALETTE['surface2']};
    color: {PALETTE['text']};
    border: 1px solid {PALETTE['border']};
    padding: 4px 8px;
    border-radius: 4px;
}}
"""


# ─────────────────────────── API Client ─────────────────────────────

class ApiClient:
    def __init__(self, base: str = API_BASE):
        self.base = base
        self._http = httpx.Client(timeout=60)

    def status(self) -> dict:
        r = self._http.get(f"{self.base}/status")
        r.raise_for_status()
        return r.json()

    def search(self, query: str, collection: str, limit: int, topic: Optional[str] = None) -> dict:
        payload = {"query": query, "collection_name": collection, "limit": limit}
        if topic:
            payload["topic_filter"] = topic
        r = self._http.post(f"{self.base}/search", json=payload)
        r.raise_for_status()
        return r.json()

    def index_url(self, url: str, topic: str, subtopic: str, collection: str) -> dict:
        r = self._http.post(f"{self.base}/index/url", json={
            "url": url, "topic": topic, "subtopic": subtopic,
            "collection_name": collection,
        })
        r.raise_for_status()
        return r.json()

    def crawl_and_index(self, query: str, topic: str, collection: str, max_pages: int) -> list:
        r = self._http.post(f"{self.base}/index/crawl", json={
            "query": query, "topic": topic, "subtopic": "",
            "collection_name": collection, "max_pages": max_pages,
        })
        r.raise_for_status()
        return r.json()


api = ApiClient()


# ─────────────────────────── Worker Threads ─────────────────────────

class WorkerThread(QThread):
    result = pyqtSignal(object)
    error  = pyqtSignal(str)

    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self._fn = fn
        self._args = args
        self._kwargs = kwargs

    def run(self):
        try:
            self.result.emit(self._fn(*self._args, **self._kwargs))
        except Exception as e:
            self.error.emit(str(e))


# ─────────────────────────── UI Components ──────────────────────────

def mk_label(text: str, size: int = 13, color: str = PALETTE['text'],
             bold: bool = False, dim: bool = False) -> QLabel:
    lbl = QLabel(text)
    c = PALETTE['text_dim'] if dim else color
    w = "600" if bold else "400"
    lbl.setStyleSheet(f"color: {c}; font-size: {size}px; font-weight: {w}; background: transparent;")
    return lbl


def mk_input(placeholder: str = "", height: int = 40) -> QLineEdit:
    inp = QLineEdit()
    inp.setPlaceholderText(placeholder)
    inp.setMinimumHeight(height)
    inp.setStyleSheet(f"""
        QLineEdit {{
            background: {PALETTE['surface']};
            border: 1.5px solid {PALETTE['border']};
            border-radius: 8px;
            color: {PALETTE['text']};
            font-size: 13px;
            padding: 0 14px;
        }}
        QLineEdit:focus {{
            border-color: {PALETTE['accent']};
        }}
        QLineEdit::placeholder {{
            color: {PALETTE['text_dim']};
        }}
    """)
    return inp


def mk_button(text: str, primary: bool = True, height: int = 40, icon: str = "") -> QPushButton:
    btn = QPushButton(f"{icon} {text}".strip() if icon else text)
    btn.setMinimumHeight(height)
    btn.setCursor(Qt.PointingHandCursor)
    if primary:
        btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {PALETTE['accent']}, stop:1 {PALETTE['accent2']});
                border: none;
                border-radius: 8px;
                color: white;
                font-size: 13px;
                font-weight: 600;
                padding: 0 20px;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #6aa0ff, stop:1 #9070ff);
            }}
            QPushButton:pressed {{ opacity: 0.85; }}
            QPushButton:disabled {{
                background: {PALETTE['border']};
                color: {PALETTE['text_dim']};
            }}
        """)
    else:
        btn.setStyleSheet(f"""
            QPushButton {{
                background: {PALETTE['surface2']};
                border: 1.5px solid {PALETTE['border']};
                border-radius: 8px;
                color: {PALETTE['text']};
                font-size: 13px;
                padding: 0 16px;
            }}
            QPushButton:hover {{
                border-color: {PALETTE['accent']};
                color: {PALETTE['accent']};
            }}
            QPushButton:pressed {{
                background: {PALETTE['surface']};
            }}
        """)
    return btn


class Divider(QFrame):
    def __init__(self):
        super().__init__()
        self.setFrameShape(QFrame.HLine)
        self.setStyleSheet(f"color: {PALETTE['border']}; background: {PALETTE['border']}; border: none; max-height: 1px;")


class StatusDot(QLabel):
    def __init__(self):
        super().__init__()
        self.setFixedSize(10, 10)
        self.set_status("unknown")

    def set_status(self, status: str):
        color = {"ok": PALETTE['success'], "error": PALETTE['error'], "unknown": PALETTE['text_dim']}[status]
        self.setStyleSheet(f"background: {color}; border-radius: 5px;")


class ResultCard(QFrame):
    """Карточка одного результата поиска."""

    def __init__(self, result: dict, index: int):
        super().__init__()
        self.setObjectName("ResultCard")
        score = result.get("score", 0)
        score_color = PALETTE['success'] if score > 0.75 else (PALETTE['warning'] if score > 0.5 else PALETTE['text_dim'])

        self.setStyleSheet(f"""
            #ResultCard {{
                background: {PALETTE['surface']};
                border: 1px solid {PALETTE['border']};
                border-left: 3px solid {PALETTE['accent']};
                border-radius: 10px;
                margin: 3px 0;
            }}
            #ResultCard:hover {{
                border-color: {PALETTE['accent']};
                border-left-color: {PALETTE['accent2']};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)

        # Header row
        hdr = QHBoxLayout()
        num = mk_label(f"#{index + 1}", 11, PALETTE['text_dim'])
        num.setFixedWidth(28)
        title_text = result.get("title", result.get("url", "Untitled"))[:80]
        title = mk_label(title_text, 13, PALETTE['text'], bold=True)
        title.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        score_lbl = mk_label(f"{score:.3f}", 12, score_color, bold=True)
        topic_lbl = mk_label(result.get("topic", ""), 10, PALETTE['text_dim'])
        hdr.addWidget(num)
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(topic_lbl)
        hdr.addSpacing(12)
        hdr.addWidget(score_lbl)
        layout.addLayout(hdr)

        # URL
        url = result.get("url", "")
        if url:
            url_lbl = mk_label(url[:90], 10, PALETTE['accent'])
            url_lbl.setWordWrap(False)
            layout.addWidget(url_lbl)

        # Snippet
        text = result.get("text", "")[:300].replace("\n", " ")
        if text:
            snippet = mk_label(text + ("…" if len(result.get("text","")) > 300 else ""), 12, PALETTE['text_mid'])
            snippet.setWordWrap(True)
            layout.addWidget(snippet)


class PulsingDot(QLabel):
    """Анимированный индикатор загрузки."""
    def __init__(self):
        super().__init__("●  ●  ●")
        self.setStyleSheet(f"color: {PALETTE['accent']}; font-size: 16px; background: transparent;")
        self.setAlignment(Qt.AlignCenter)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._step = 0

    def start(self):
        self.show()
        self._timer.start(400)

    def stop(self):
        self._timer.stop()
        self.hide()

    def _tick(self):
        dots = ["●  ·  ·", "·  ●  ·", "·  ·  ●"]
        self.setText(dots[self._step % 3])
        self._step += 1


# ─────────────────────────── Pages ──────────────────────────────────

class SearchPage(QWidget):
    def __init__(self, status_bar):
        super().__init__()
        self._status_bar = status_bar
        self._worker: Optional[WorkerThread] = None
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 24, 32, 24)
        root.setSpacing(0)

        # ── Title
        title = mk_label("Semantic Search", 26, bold=True)
        subtitle = mk_label("Поиск по локальному индексу на BGE-M3 + Qdrant", 13, dim=True)
        root.addWidget(title)
        root.addWidget(subtitle)
        root.addSpacing(20)

        # ── Search bar
        bar = QHBoxLayout()
        bar.setSpacing(10)
        self.inp_query = mk_input("Введи поисковый запрос…", 44)
        self.inp_query.returnPressed.connect(self._do_search)

        self.cmb_collection = QComboBox()
        self.cmb_collection.addItems(["documents", "news", "custom"])
        self.cmb_collection.setEditable(True)
        self.cmb_collection.setMinimumHeight(44)
        self.cmb_collection.setFixedWidth(160)
        self.cmb_collection.setStyleSheet(f"""
            QComboBox {{
                background: {PALETTE['surface']};
                border: 1.5px solid {PALETTE['border']};
                border-radius: 8px;
                color: {PALETTE['text']};
                font-size: 13px;
                padding: 0 12px;
            }}
            QComboBox:focus {{ border-color: {PALETTE['accent']}; }}
            QComboBox QAbstractItemView {{
                background: {PALETTE['surface2']};
                color: {PALETTE['text']};
                selection-background-color: {PALETTE['accent']};
            }}
        """)

        self.spn_limit = QSpinBox()
        self.spn_limit.setRange(1, 50)
        self.spn_limit.setValue(10)
        self.spn_limit.setMinimumHeight(44)
        self.spn_limit.setFixedWidth(80)
        self.spn_limit.setStyleSheet(f"""
            QSpinBox {{
                background: {PALETTE['surface']};
                border: 1.5px solid {PALETTE['border']};
                border-radius: 8px;
                color: {PALETTE['text']};
                font-size: 13px;
                padding: 0 10px;
            }}
            QSpinBox:focus {{ border-color: {PALETTE['accent']}; }}
            QSpinBox::up-button, QSpinBox::down-button {{
                width: 0;
            }}
        """)

        self.btn_search = mk_button("Поиск", primary=True, height=44, icon="🔍")
        self.btn_search.setFixedWidth(120)
        self.btn_search.clicked.connect(self._do_search)

        bar.addWidget(self.inp_query)
        bar.addWidget(self.cmb_collection)
        bar.addWidget(self.spn_limit)
        bar.addWidget(self.btn_search)
        root.addLayout(bar)
        root.addSpacing(16)

        # ── Loading indicator
        self.loading = PulsingDot()
        self.loading.hide()
        root.addWidget(self.loading)

        # ── Results area
        self.results_label = mk_label("", 12, dim=True)
        root.addWidget(self.results_label)
        root.addSpacing(6)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        self.results_container = QWidget()
        self.results_container.setStyleSheet("background: transparent;")
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        self.results_layout.setSpacing(8)
        self.results_layout.addStretch()

        scroll.setWidget(self.results_container)
        root.addWidget(scroll, 1)

    def _do_search(self):
        query = self.inp_query.text().strip()
        if not query:
            return
        if self._worker and self._worker.isRunning():
            return

        self.btn_search.setEnabled(False)
        self.loading.start()
        self.results_label.setText("")
        self._clear_results()

        collection = self.cmb_collection.currentText()
        limit = self.spn_limit.value()

        self._worker = WorkerThread(api.search, query, collection, limit)
        self._worker.result.connect(self._on_results)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_results(self, data: dict):
        self.btn_search.setEnabled(True)
        self.loading.stop()
        results = data.get("results", [])
        total = data.get("total", 0)
        self.results_label.setText(f"Найдено: {total} результатов")
        self._clear_results()

        if not results:
            no = mk_label("Ничего не найдено. Попробуй добавить страницы во вкладке «Индекс».", 13, dim=True)
            no.setAlignment(Qt.AlignCenter)
            self.results_layout.insertWidget(0, no)
            return

        for i, r in enumerate(results):
            card = ResultCard(r, i)
            self.results_layout.insertWidget(i, card)

    def _on_error(self, err: str):
        self.btn_search.setEnabled(True)
        self.loading.stop()
        self._status_bar.show_error(f"Ошибка поиска: {err}")

    def _clear_results(self):
        while self.results_layout.count() > 1:
            item = self.results_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()


class IndexPage(QWidget):
    def __init__(self, status_bar):
        super().__init__()
        self._status_bar = status_bar
        self._worker: Optional[WorkerThread] = None
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 24, 32, 24)
        root.setSpacing(16)

        title = mk_label("Индексация", 26, bold=True)
        subtitle = mk_label("Добавь URL или найди страницы автоматически", 13, dim=True)
        root.addWidget(title)
        root.addWidget(subtitle)

        # ── Single URL panel
        url_frame = QFrame()
        url_frame.setStyleSheet(f"""
            QFrame {{
                background: {PALETTE['surface']};
                border: 1px solid {PALETTE['border']};
                border-radius: 12px;
            }}
        """)
        url_lay = QVBoxLayout(url_frame)
        url_lay.setContentsMargins(20, 16, 20, 16)
        url_lay.setSpacing(10)
        url_lay.addWidget(mk_label("Индексировать URL", 14, bold=True))

        self.inp_url = mk_input("https://example.com/article")
        row1 = QHBoxLayout()
        self.inp_topic = mk_input("Тема (topic)")
        self.inp_subtopic = mk_input("Подтема (subtopic)")
        self.inp_col_url = mk_input("Коллекция")
        self.inp_col_url.setText("documents")
        row1.addWidget(self.inp_topic)
        row1.addWidget(self.inp_subtopic)
        row1.addWidget(self.inp_col_url)

        self.btn_index_url = mk_button("Индексировать", primary=True, height=40)
        self.btn_index_url.clicked.connect(self._do_index_url)

        url_lay.addWidget(self.inp_url)
        url_lay.addLayout(row1)
        url_lay.addWidget(self.btn_index_url)
        root.addWidget(url_frame)

        # ── Auto-crawl panel
        crawl_frame = QFrame()
        crawl_frame.setStyleSheet(f"""
            QFrame {{
                background: {PALETTE['surface']};
                border: 1px solid {PALETTE['border']};
                border-radius: 12px;
            }}
        """)
        crawl_lay = QVBoxLayout(crawl_frame)
        crawl_lay.setContentsMargins(20, 16, 20, 16)
        crawl_lay.setSpacing(10)
        crawl_lay.addWidget(mk_label("Авто-краулинг (DuckDuckGo)", 14, bold=True))

        self.inp_crawl_query = mk_input("Поисковый запрос для краулинга…")
        row2 = QHBoxLayout()
        self.inp_crawl_topic = mk_input("Тема")
        self.inp_crawl_col = mk_input("Коллекция")
        self.inp_crawl_col.setText("documents")
        self.spn_pages = QSpinBox()
        self.spn_pages.setRange(1, 20)
        self.spn_pages.setValue(5)
        self.spn_pages.setMinimumHeight(40)
        self.spn_pages.setFixedWidth(80)
        self.spn_pages.setPrefix("стр: ")
        self.spn_pages.setStyleSheet(f"""
            QSpinBox {{
                background: {PALETTE['surface2']};
                border: 1.5px solid {PALETTE['border']};
                border-radius: 8px;
                color: {PALETTE['text']};
                font-size: 13px;
                padding: 0 8px;
            }}
            QSpinBox::up-button, QSpinBox::down-button {{ width: 0; }}
        """)
        row2.addWidget(self.inp_crawl_topic)
        row2.addWidget(self.inp_crawl_col)
        row2.addWidget(self.spn_pages)

        self.btn_crawl = mk_button("Запустить краулинг", primary=True, height=40, icon="🌐")
        self.btn_crawl.clicked.connect(self._do_crawl)

        crawl_lay.addWidget(self.inp_crawl_query)
        crawl_lay.addLayout(row2)
        crawl_lay.addWidget(self.btn_crawl)
        root.addWidget(crawl_frame)

        # ── Log
        root.addWidget(mk_label("Лог", 13, bold=True))
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(160)
        self.log.setStyleSheet(f"""
            QTextEdit {{
                background: {PALETTE['surface']};
                border: 1px solid {PALETTE['border']};
                border-radius: 8px;
                color: {PALETTE['text_mid']};
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                padding: 8px;
            }}
        """)
        root.addWidget(self.log)
        root.addStretch()

    def _log(self, msg: str, ok: bool = True):
        color = PALETTE['success'] if ok else PALETTE['error']
        self.log.append(f'<span style="color:{color}">▶ {msg}</span>')

    def _do_index_url(self):
        url = self.inp_url.text().strip()
        if not url:
            return
        self.btn_index_url.setEnabled(False)
        self._log(f"Индексирую {url}…")
        w = WorkerThread(
            api.index_url, url,
            self.inp_topic.text() or "general",
            self.inp_subtopic.text(),
            self.inp_col_url.text() or "documents",
        )
        w.result.connect(lambda r: self._on_index_done(r, url))
        w.error.connect(lambda e: self._on_index_error(e))
        w.finished.connect(lambda: self.btn_index_url.setEnabled(True))
        w.start()
        self._worker = w

    def _on_index_done(self, r: dict, url: str):
        chunks = r.get("chunks_indexed", 0)
        self._log(f"✓ {url} → {chunks} чанков в «{r.get('collection_name')}»")

    def _on_index_error(self, err: str):
        self._log(f"✗ {err}", ok=False)

    def _do_crawl(self):
        q = self.inp_crawl_query.text().strip()
        if not q:
            return
        self.btn_crawl.setEnabled(False)
        pages = self.spn_pages.value()
        self._log(f"Краулинг: «{q}» ({pages} стр.)…")
        w = WorkerThread(
            api.crawl_and_index, q,
            self.inp_crawl_topic.text() or "general",
            self.inp_crawl_col.text() or "documents",
            pages,
        )
        w.result.connect(self._on_crawl_done)
        w.error.connect(lambda e: self._on_index_error(e))
        w.finished.connect(lambda: self.btn_crawl.setEnabled(True))
        w.start()
        self._worker = w

    def _on_crawl_done(self, results: list):
        ok = sum(1 for r in results if r.get("success"))
        total_chunks = sum(r.get("chunks_indexed", 0) for r in results)
        self._log(f"✓ Обработано {ok}/{len(results)} страниц, {total_chunks} чанков всего")


class StatusPage(QWidget):
    def __init__(self, status_bar):
        super().__init__()
        self._status_bar = status_bar
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 24, 32, 24)
        root.setSpacing(16)

        title = mk_label("Статус системы", 26, bold=True)
        root.addWidget(title)

        self.info_frame = QFrame()
        self.info_frame.setStyleSheet(f"""
            QFrame {{
                background: {PALETTE['surface']};
                border: 1px solid {PALETTE['border']};
                border-radius: 12px;
            }}
        """)
        self.info_lay = QVBoxLayout(self.info_frame)
        self.info_lay.setContentsMargins(20, 16, 20, 16)
        self.info_lay.setSpacing(8)
        root.addWidget(self.info_frame)

        self.btn_refresh = mk_button("Обновить статус", primary=False, height=40, icon="↻")
        self.btn_refresh.clicked.connect(self.refresh)
        root.addWidget(self.btn_refresh)
        root.addStretch()

        self.refresh()

    def refresh(self):
        self.btn_refresh.setEnabled(False)
        w = WorkerThread(api.status)
        w.result.connect(self._on_status)
        w.error.connect(lambda e: self._on_error(e))
        w.finished.connect(lambda: self.btn_refresh.setEnabled(True))
        w.start()

    def _on_status(self, data: dict):
        # Clear
        while self.info_lay.count():
            item = self.info_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        def row(label: str, value: str, ok: bool = True):
            h = QHBoxLayout()
            h.addWidget(mk_label(label, 13, PALETTE['text_dim']))
            color = PALETTE['success'] if ok else PALETTE['error']
            h.addWidget(mk_label(value, 13, color, bold=True))
            h.addStretch()
            w = QWidget()
            w.setStyleSheet("background: transparent;")
            w.setLayout(h)
            self.info_lay.addWidget(w)

        row("Backend:", "✓ Доступен", True)
        row("Qdrant:", "✓ OK" if data.get("qdrant_ok") else "✗ Недоступен", data.get("qdrant_ok", False))
        row("Модель (BGE-M3):", "✓ Загружена" if data.get("model_loaded") else "⏳ Ещё не загружена", data.get("model_loaded", False))

        cols = data.get("collections", [])
        self.info_lay.addWidget(Divider())
        self.info_lay.addWidget(mk_label(f"Коллекции ({len(cols)})", 13, PALETTE['text'], bold=True))
        for c in cols:
            row(f"  {c['name']}", f"{c['points_count']} точек", True)

        if not cols:
            self.info_lay.addWidget(mk_label("  Нет коллекций. Добавь документы во вкладке «Индекс».", 12, dim=True))

    def _on_error(self, err: str):
        while self.info_lay.count():
            item = self.info_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.info_lay.addWidget(mk_label(f"✗ Backend недоступен: {err}", 13, PALETTE['error']))
        self.info_lay.addWidget(mk_label("Убедись что docker-compose up запущен (localhost:8000)", 12, dim=True))


# ─────────────────────────── Status Bar ─────────────────────────────

class AppStatusBar(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(32)
        self.setStyleSheet(f"background: {PALETTE['surface']}; border-top: 1px solid {PALETTE['border']};")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 0, 16, 0)
        self._dot = StatusDot()
        self._msg = mk_label("Готов", 11, dim=True)
        lay.addWidget(self._dot)
        lay.addSpacing(6)
        lay.addWidget(self._msg)
        lay.addStretch()
        lay.addWidget(mk_label("Auto Search Agent v1.0", 11, dim=True))

    def show_ok(self, msg: str = "Готов"):
        self._dot.set_status("ok")
        self._msg.setText(msg)
        self._msg.setStyleSheet(f"color: {PALETTE['success']}; font-size: 11px; background: transparent;")

    def show_error(self, msg: str):
        self._dot.set_status("error")
        self._msg.setText(msg)
        self._msg.setStyleSheet(f"color: {PALETTE['error']}; font-size: 11px; background: transparent;")

    def show_info(self, msg: str):
        self._dot.set_status("unknown")
        self._msg.setText(msg)
        self._msg.setStyleSheet(f"color: {PALETTE['text_dim']}; font-size: 11px; background: transparent;")


# ─────────────────────────── Sidebar Nav ────────────────────────────

class NavButton(QPushButton):
    def __init__(self, icon: str, label: str, page_idx: int):
        super().__init__()
        self.page_idx = page_idx
        self._icon = icon
        self._label = label
        self.setCheckable(True)
        self.setMinimumHeight(52)
        self.setCursor(Qt.PointingHandCursor)
        self.setText(f"{icon}\n{label}")
        self._apply_style(False)

    def _apply_style(self, checked: bool):
        if checked:
            self.setStyleSheet(f"""
                QPushButton {{
                    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                        stop:0 rgba(79,142,247,0.18), stop:1 transparent);
                    border: none;
                    border-left: 3px solid {PALETTE['accent']};
                    color: {PALETTE['accent']};
                    font-size: 10px;
                    font-weight: 600;
                    padding: 6px 12px;
                    text-align: left;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    border: none;
                    border-left: 3px solid transparent;
                    color: {PALETTE['text_dim']};
                    font-size: 10px;
                    padding: 6px 12px;
                    text-align: left;
                }}
                QPushButton:hover {{
                    background: rgba(255,255,255,0.04);
                    color: {PALETTE['text']};
                    border-left-color: {PALETTE['border']};
                }}
            """)

    def setChecked(self, v: bool):
        super().setChecked(v)
        self._apply_style(v)


# ─────────────────────────── Main Window ────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Auto Search Agent")
        self.resize(1080, 720)
        self.setMinimumSize(800, 580)
        self.setStyleSheet(STYLE_MAIN)

        central = QWidget()
        self.setCentralWidget(central)
        main_lay = QVBoxLayout(central)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)

        # Header
        header = QWidget()
        header.setFixedHeight(52)
        header.setStyleSheet(f"background: {PALETTE['surface']}; border-bottom: 1px solid {PALETTE['border']};")
        hlay = QHBoxLayout(header)
        hlay.setContentsMargins(20, 0, 20, 0)
        logo = mk_label("⬡  AUTO SEARCH AGENT", 15, PALETTE['accent'], bold=True)
        hlay.addWidget(logo)
        hlay.addStretch()
        main_lay.addWidget(header)

        # Body
        body = QHBoxLayout()
        body.setSpacing(0)
        body.setContentsMargins(0, 0, 0, 0)

        # Sidebar
        sidebar = QWidget()
        sidebar.setFixedWidth(140)
        sidebar.setStyleSheet(f"background: {PALETTE['surface']}; border-right: 1px solid {PALETTE['border']};")
        side_lay = QVBoxLayout(sidebar)
        side_lay.setContentsMargins(0, 16, 0, 16)
        side_lay.setSpacing(4)

        self.status_bar = AppStatusBar()

        self.stack = QStackedWidget()
        pages = [
            SearchPage(self.status_bar),
            IndexPage(self.status_bar),
            StatusPage(self.status_bar),
        ]
        nav_defs = [("🔍", "Поиск"), ("📥", "Индекс"), ("⚙️", "Статус")]
        self._nav_btns = []

        for i, (ico, lbl) in enumerate(nav_defs):
            btn = NavButton(ico, lbl, i)
            btn.clicked.connect(lambda _, idx=i: self._switch(idx))
            side_lay.addWidget(btn)
            self._nav_btns.append(btn)
            self.stack.addWidget(pages[i])

        side_lay.addStretch()

        body.addWidget(sidebar)
        body.addWidget(self.stack)
        main_lay.addLayout(body, 1)
        main_lay.addWidget(self.status_bar)

        self._switch(0)

        # Background connection check
        QTimer.singleShot(800, self._check_connection)

    def _switch(self, idx: int):
        self.stack.setCurrentIndex(idx)
        for i, btn in enumerate(self._nav_btns):
            btn.setChecked(i == idx)

    def _check_connection(self):
        self.status_bar.show_info("Подключение к backend…")
        w = WorkerThread(api.status)
        w.result.connect(lambda _: self.status_bar.show_ok("Backend доступен"))
        w.error.connect(lambda _: self.status_bar.show_error("Backend недоступен — запусти docker-compose up"))
        w.start()


# ─────────────────────────── Entry Point ────────────────────────────

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Auto Search Agent")

    # Dark palette at OS level
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(PALETTE['bg']))
    palette.setColor(QPalette.WindowText, QColor(PALETTE['text']))
    palette.setColor(QPalette.Base, QColor(PALETTE['surface']))
    palette.setColor(QPalette.Text, QColor(PALETTE['text']))
    palette.setColor(QPalette.Button, QColor(PALETTE['surface2']))
    palette.setColor(QPalette.ButtonText, QColor(PALETTE['text']))
    palette.setColor(QPalette.Highlight, QColor(PALETTE['accent']))
    palette.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    app.setPalette(palette)

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()