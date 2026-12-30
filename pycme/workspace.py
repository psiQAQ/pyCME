"""Native tabs for independent documents and long-running studies."""

from pathlib import Path

from PySide6 import QtCore as Qt, QtWidgets as W

from . import preferences
from .desktop import DEFAULT_EXAMPLE, DesktopHost, EXAMPLES, STYLE, Window, button, diagnostic
from .grid_ui import GridDialog
from .hints import HoverHelp, bind
from .lesson_ui import BASIC, RESEARCH_PAGES, STUDY_PRESETS, SWEEP_STUDIES, LessonFinder, study_key
from .literature import TITLES, example, preset_title
from .localization import translate_widgets
from .menus import command, examples_menu, hover_action
from .messages import tr, translate_error
from .run_queue import RunQueue
from .study_ui import StudyDialog
from .sweep_study_ui import SweepStudyPage


LIMIT = 10
RESEARCH = {"grid": "二维扫描", "E03": "多种子统计", "E04": "工作区间与复核", **SWEEP_STUDIES}
TABS = """
QTabWidget::pane {border: none}
QTabBar::tab {background: #dde6ed; margin-right: 2px; padding: 5px 8px;
  border-top: 2px solid transparent; border-top-left-radius: 4px; border-top-right-radius: 4px}
QTabBar::tab:hover {background: #e3f5f1}
QTabBar::tab:selected {background: white; color: #075e57; border-top: 2px solid #087970}
QWidget#switcher QPushButton {padding: 4px 8px; font-size: 12px}
"""


class Workspace(DesktopHost):
    def __init__(self, path=None, *, config_path=None, language=None):
        super().__init__()
        self.init_settings(config_path, language)
        self.setWindowTitle("pyCME")
        self.setStyleSheet(STYLE + TABS)
        self.hints = HoverHelp(self)
        self.hover_action = hover_action(self)
        self.queue = RunQueue(self)
        self.queue.changed.connect(self.update_tabs)
        self.queue.settled.connect(self.settled)
        self.research = {}
        self.last_document = None
        self.closing_pages = set()
        self.exiting = False
        self.sequence = 0
        self.tabs = W.QTabWidget()
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.tabCloseRequested.connect(lambda index: self.close_page(self.tabs.widget(index)))
        self.tabs.currentChanged.connect(self.activate)
        self.setCentralWidget(self.tabs)
        self.switcher = W.QWidget()
        self.switcher.setObjectName("switcher")
        controls = W.QHBoxLayout(self.switcher)
        controls.setContentsMargins(4, 2, 8, 2)
        controls.setSpacing(4)
        self.new_button = button("＋ 新建", self.create_dialog)
        self.copy_button = button("复制页", self.duplicate)
        bind(self.copy_button, "duplicate")
        for control in (self.new_button, self.copy_button):
            controls.addWidget(control)
        self.tabs.setCornerWidget(self.switcher)
        self.statusBar().setSizeGripEnabled(False)
        self.statusBar().hide()
        self.statusBar().messageChanged.connect(lambda text: self.statusBar().setVisible(bool(text)))
        self.translate_controls()
        first = self.add_document(path or DEFAULT_EXAMPLE)
        self.resize(first.initial_size)

    @property
    def current(self):
        return self.tabs.currentWidget()

    @property
    def pages(self):
        return [self.tabs.widget(i) for i in range(self.tabs.count())]

    @property
    def documents(self):
        return [p for p in self.pages if isinstance(p, Window)]

    def showEvent(self, event):
        super().showEvent(event)
        W.QApplication.instance().installEventFilter(self.hints)

    def hideEvent(self, event):
        self.hints.hide()
        W.QApplication.instance().removeEventFilter(self.hints)
        super().hideEvent(event)

    def translate_controls(self):
        translate_widgets(self.switcher)
        self.hover_action.setText(tr("显示悬停说明"))

    def set_language(self, language, *, remember=True):
        super().set_language(language, remember=remember)
        self.translate_controls()
        for page in self.pages:
            if isinstance(page, Window):
                page.translate_page()
            else:
                translate_widgets(page)
                page.translate_results()
                for key, action in page.case_actions.items():
                    action.setText(preset_title(key))
        self.update_tabs()

    def show_preferences(self):
        if self.last_document:
            self.last_document.show_preferences()
        else:
            preferences.edit_preferences(self.current)

    def add_research_menu(self, page, simulation):
        menu = page.bar.addMenu("示例")
        page.case_actions, page.document_actions = examples_menu(
            menu, lambda name: self.open_path(EXAMPLES / name),
            lambda key: self.add_document(example(key), title=key), self.open_study, self)
        if isinstance(page, StudyDialog):
            page.grid_action = command(simulation, "二维扫描", lambda: self.open_grid(self.last_document))

    def guide_section(self):
        if isinstance(self.current, (Window, StudyDialog, SweepStudyPage)):
            return self.current.guide_section()
        return self.current.section

    def find_lesson(self):
        LessonFinder(self).open()

    def open_lesson(self, key):
        """Only dispatch known entries. A search string is never a path."""
        if key in SWEEP_STUDIES:
            if key in self.research:
                page = self.research[key]
                self.tabs.setCurrentWidget(page)
                return page
            page = SweepStudyPage(self, key)
            self.research[key] = page
            return self.attach(page)
        if key in RESEARCH_PAGES:
            page = self.open_study(0 if key == "E03-study" else 2)
            if self.queue.busy(page):
                self.statusBar().showMessage(tr("已切回 {0}，原任务仍在运行或排队。", page.section), 7000)
            return page
        if key in BASIC:
            return self.open_path(EXAMPLES / (key + ".json"))
        if key in TITLES:
            return self.add_document(example(key), title=key)
        name = key.partition("-study-")[2]
        if name not in STUDY_PRESETS or study_key(name) != key:
            raise ValueError("Unknown study or example")
        from .case_ui import open_study
        preset = STUDY_PRESETS[name]
        page = self.add_document(example(preset), title=preset)
        if page is not None:
            panel = open_study(page)
            panel.study.setCurrentIndex(panel.study.findData(name))
            panel.study.setFocus()
        return page

    def activate(self):
        self.hints.hide()
        self.menuBar().clear()
        page = self.current
        if page is None:
            return
        if isinstance(page, Window):
            self.last_document = page
        elif isinstance(page, SweepStudyPage):
            page.refresh_sources()
        self.update_commands()
        self.menuBar().addActions(page.bar.actions())
        self.label_page(page)

    def update_commands(self):
        page = self.current
        if page is None:
            return
        if isinstance(page, Window):
            page.update_grid_actions()
        elif isinstance(page, StudyDialog):
            available = "grid" in self.research or (
                self.last_document is not None and self.last_document.grid_action.isEnabled())
            page.grid_action.setEnabled(available)
            bind(page.grid_action, "二维扫描" if available else "grid.source")
        room = len(self.documents) < LIMIT
        self.new_button.setEnabled(room)
        self.copy_button.setEnabled(room and isinstance(page, Window) and page not in self.closing_pages)
        bind(self.new_button, "新建工程" if room else "tabs.full")
        bind(self.copy_button, "duplicate" if room else "tabs.full")
        for action, topic in page.document_actions.items():
            action.setEnabled(room)
            bind(action, topic if room else "tabs.full")

    def attach(self, page):
        self.sequence += 1
        page.serial = self.sequence
        page.bar.hide()
        page.setParent(self.tabs, Qt.Qt.Widget)
        index = self.tabs.addTab(page, "")
        self.tabs.setCurrentIndex(index)
        if isinstance(page, Window) and not (
            self.preferences and preferences.enabled(self.preferences, "view/geometry")
            and self.preferences.contains("view/divider")
        ):
            page.splitter.setSizes([374, max(self.width() - 405, 400)])
        self.label_page(page)
        return page

    def label_page(self, page):
        index = self.tabs.indexOf(page)
        if index < 0:
            return
        if isinstance(page, Window):
            name = page.filename.caption
            key = page.editor.base.preset
            if key in TITLES:
                if page.project_title == "工程转换 · 固定 X":
                    name = key[:3] + " · " + tr("工程转换 · 固定 X")
                elif key.startswith("E02") and page.project_title in TITLES:
                    name = "E02 · " + page.editor.base.solver["method"]
            dirty = page.dirty or page.eta_changed or any(state.unsaved for state in page.drafts.values())
            detail = page.title_path
            status = getattr(page, "status", "ready")
        else:
            name = tr(RESEARCH[page.section])
            dirty = bool(getattr(page, "unsaved", False))
            detail = page.status.text()
            status = getattr(page, "last_status", "ready")
        name = self.fontMetrics().elidedText(name, Qt.Qt.ElideMiddle, 154)
        text = f"{page.serial}  {name}" + (" *" if dirty else "")
        if isinstance(page, GridDialog) and page.io_queue.busy(page):
            suffix = tr(page.action)
        elif page is self.queue.active:
            suffix = tr("正在取消") if self.queue.current.cancelling else tr("运行中")
        elif page in self.queue.waiting:
            suffix = tr("等待 {0}", self.queue.waiting.index(page) + 1)
        else:
            labels = {"failed": "失败", "cancelled": "已取消", "completed": "完成",
                      "withdrawn": "已撤回"}
            suffix = tr(labels[status]) if status in labels else ""
        if suffix:
            text += " · " + suffix
        self.tabs.setTabText(index, text.replace("&", "&&"))
        self.tabs.setTabToolTip(index, detail)
        if self.current is page:
            self.setWindowTitle(text + " — pyCME")

    def update_tabs(self):
        for page in self.pages:
            self.label_page(page)
        if isinstance(self.current, Window):
            self.current.update_grid_actions()

    def available(self):
        if len(self.documents) < LIMIT:
            return True
        self.statusBar().showMessage(tr("已打开 10 个工程或案例页。请先关闭其中一页。"), 7000)
        return False

    def add_document(self, source, *, title=None, path=None):
        if not self.available():
            return None
        page = Window(source, workspace=self)
        page.initial_size = page.size()
        if title:
            page.project_title = title
        elif path:
            page.title_path = str(path)
        page.update_exploration()
        return self.attach(page)

    def open_path(self, path):
        try:
            return self.add_document(path)
        except (OSError, ValueError, ArithmeticError, RecursionError) as error:
            self.statusBar().showMessage(tr("读取失败    {0}", translate_error(str(error))), 8000)
            return None

    def receive_project(self, project, path=None, *, title=None):
        page = self.add_document(project, title=title, path=path)
        if page:
            page.saved_project = None
            page.dirty = True
            self.label_page(page)
        return page

    def duplicate(self):
        source = self.current
        if not isinstance(source, Window) or source in self.closing_pages or not self.available():
            return None
        state = source.capture_state().duplicate()
        page = self.add_document(state.editor["base"])
        page.drafts = {k: draft.duplicate() for k, draft in source.drafts.items()}
        page.layouts = source.layouts.copy()
        page.restore_state(state)
        page.splitter.setSizes(source.splitter.sizes())
        self.label_page(page)
        return page

    def open_grid(self, source, *, refresh=False, hold=False):
        old = self.research.get("grid")
        if old and not refresh:
            self.tabs.setCurrentWidget(old)
            return old
        if not source:
            self.statusBar().showMessage(tr("请先打开一个工程或案例。"), 6000)
            return None
        if old and old.busy:
            self.statusBar().showMessage(tr("扫描仍在运行或排队，请先完成或撤回。"), 6000)
            return None
        try:
            project = source.editor.snapshot()
            if project.protocol is not None:
                raise ValueError(tr("分段工程不适用于二维扫描或停扫验证。"))
            backend = source.backend.currentData()
            if backend is None:
                raise ValueError(tr("请明确选择可用的计算后端。"))
        except (ValueError, ArithmeticError, RecursionError, OSError) as error:
            self.statusBar().showMessage(tr("检查扫描输入 · {0}", diagnostic(str(error), source.editor.base)), 8000)
            return None
        if old:
            box = W.QMessageBox
            if box.question(self, tr("二维扫描"), tr("用本页替换扫描输入并清除旧网格、停扫结果与未保存的复核？"),
                            box.Yes | box.Cancel, box.Cancel) != box.Yes:
                return old
        origin = (source.serial, source.project_title, Path(source.title_path).name, source.exploring)
        page = GridDialog(project, backend, self, workspace=self, origin=origin)
        if old:
            self.remove_page(old)
        if hold:
            page.mode.setCurrentIndex(page.mode.findData("scan"))
            page.status.report("选择连续扫频，运行后在图上选择工作点，点击停扫续算。")
        page.section = "grid"
        self.research["grid"] = page
        return self.attach(page)

    def open_study(self, mode):
        section = "E03" if mode < 2 else "E04"
        if section in self.research:
            page = self.research[section]
            self.tabs.setCurrentWidget(page)
            return page
        page = StudyDialog(self, mode, workspace=self)
        if self.last_document:
            page.backend.setCurrentIndex(page.backend.findData(self.last_document.backend.currentData()))
        page.section = section
        self.research[section] = page
        return self.attach(page)

    def settled(self, page):
        if page in self.closing_pages:
            self.remove_page(page)
        if self.exiting and not self.queue.active and not self.queue.waiting:
            Qt.QTimer.singleShot(0, self.close)

    def remove_page(self, page):
        from .analysis_ui import release_analysis
        release_analysis(page)
        self.closing_pages.discard(page)
        if isinstance(page, Window):
            if page.case_panel is not None:
                page.case_panel.playback.pause()
            page.cancel_hold_reader()
            preferences.persist(page)
            if page is self.last_document:
                self.last_document = next((p for p in self.documents if p is not page), None)
        else:
            self.research.pop(page.section, None)
            if isinstance(page, GridDialog):
                page.release()
            else:
                page.release_results()
        self.tabs.removeTab(self.tabs.indexOf(page))
        self.update_commands()
        page.deleteLater()

    def confirm_page(self, page):
        if page in self.closing_pages:
            return True
        if isinstance(page, Window):
            if page.dirty or page.eta_changed or page.drafts:
                self.tabs.setCurrentWidget(page)
            return page.confirm_changes()
        if isinstance(page, GridDialog) and page.unsaved:
            self.tabs.setCurrentWidget(page)
            box = W.QMessageBox
            return box.question(self, tr("二维扫描"), tr("放弃未另存的网格、停扫结果和复核记录？"),
                                box.Discard | box.Cancel, box.Cancel) == box.Discard
        if isinstance(page, SweepStudyPage) and page.unsaved:
            self.tabs.setCurrentWidget(page)
            return page.confirm_discard()
        return True

    def confirm_stop(self):
        box = W.QMessageBox
        return box.question(self, tr("停止任务"), tr("撤回所选页面的排队任务，停止正在运行的任务并关闭？"),
                            box.Yes | box.Cancel, box.Cancel) == box.Yes

    def allow_close(self, pages):
        grid = self.research.get("grid")
        if grid not in pages:
            grid = None
        if grid and grid.io_queue.busy(grid):
            # A save must succeed or return to the page before any discard prompt.
            loop = Qt.QEventLoop()
            connection = grid.io_queue.settled.connect(loop.quit)
            grid.status.report("等待当前操作结束后关闭…")
            loop.exec(Qt.QEventLoop.ExcludeUserInputEvents)
            Qt.QObject.disconnect(connection)
            if grid.last_status == "failed":
                self.tabs.setCurrentWidget(grid)
                return False
        for page in pages:
            if isinstance(page, Window) and not self.confirm_page(page):
                return False
        studies = {p: p.study for p in pages if isinstance(p, SweepStudyPage)}
        for page in studies:
            if not self.confirm_page(page):
                return False
        reviewed = {}
        if grid:
            reviewed = {kind: grid.maps[kind] for kind in grid.unsaved}
            if not self.confirm_page(grid):
                return False
        if any(self.queue.busy(page) for page in pages) and not self.confirm_stop():
            return False
        # Modal prompts process queued completion signals. A newly finished map
        # was never part of the user's previous discard decision.
        if grid and any(reviewed.get(k) is not grid.maps[k] for k in grid.unsaved):
            if not self.confirm_page(grid):
                return False
        return all(page.study is before or self.confirm_page(page) for page, before in studies.items())

    def close_current(self):
        self.close_page(self.current)

    def close_page(self, page):
        if page is None or page in self.closing_pages or self.exiting:
            return
        if self.tabs.count() == 1:
            self.close()
            return
        self.queue.paused = True
        try:
            if not self.allow_close([page]):
                return
            if not self.queue.busy(page):
                self.remove_page(page)
            else:
                self.closing_pages.add(page)
                page.setEnabled(False)
                page.stop()
        finally:
            self.queue.paused = False
            self.queue.dispatch()

    def closeEvent(self, event):
        if not self.exiting:
            current = self.current
            self.queue.paused = True
            if not self.allow_close(self.pages):
                self.tabs.setCurrentWidget(current)
                self.queue.paused = False
                self.queue.dispatch()
                event.ignore()
                return
            self.exiting = True
            self.setEnabled(False)
            for page in self.queue.waiting:
                page.stop()
            if self.queue.active:
                self.queue.active.stop()
            self.stop_guide()
        if self.queue.active or self.guide_job is not None:
            event.ignore()
            return
        from .analysis_ui import release_analysis
        for page in self.pages:
            release_analysis(page)
        for page in self.documents:
            page.cancel_hold_reader()
        if self.last_document:
            preferences.persist(self.last_document)
        event.accept()
