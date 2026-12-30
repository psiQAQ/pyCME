"""Find a built-in experiment without loading or executing anything from a book."""
from unicodedata import normalize

from PySide6 import QtCore as Qt, QtWidgets as W

from . import messages
from .case_protocols import STUDIES
from .literature import TITLES, preset_title
from .messages import EN, tr


BASIC = {"soliton_sweep": "孤子形成与消失", "seven_modes": "七模短时验证", "fixed_power": "固定功率扫频"}
SWEEP_STUDIES = {"sweep-stability": "单孤子抗扰稳定性", "sweep-capture": "单孤子捕获鲁棒性"}
RESEARCH_PAGES = {"E03-study": "E03   多种子统计…", "E04-study": "E04   工作区间与复核…"}
# Open the same project as the example menu. The panel owns the protocol and its settings.
STUDY_PRESETS = {
    "yu": "E09-yu-v1", "lucas44": "E09-lucas44-v1", "lucas-fine": "E09-lucas44-v1",
    "lucas90": "E09-lucas90-v1", "bao": "E09-bao-v1",
    "selection": "E10-free-v1", "branch": "E10-train-v1", "instability": "E10-train-v1",
    "alternating": "E10-cw-v1",
    "shift": "E11-b-v1", "map-a": "E11-a-v1", "map-b": "E11-b-v1",
    "radiation": "E12-plus-v1", "detuning": "E12-plus-v1", "herr": "E12-herrplus-v1",
}


def study_key(name):
    return f"{STUDIES[name][0]}-study-{name}"


def lesson_titles():
    titles = {key: (title, EN[title]) for key, title in BASIC.items()}
    titles.update({key: (title, EN[title]) for key, title in SWEEP_STUDIES.items()})
    for key, title in TITLES.items():
        titles[key] = (title, preset_title(key, english=True))
    for key, title in RESEARCH_PAGES.items():
        titles[key] = (title, EN[title])
    for name, (group, zh, en) in STUDIES.items():
        titles[study_key(name)] = (f"{group}   {zh}", f"{group}   {en}")
    return titles


def search_text(value):
    return " ".join(normalize("NFKC", value).casefold().split())


class LessonFinder(W.QDialog):
    def __init__(self, workspace):
        super().__init__(workspace)
        self.setAttribute(Qt.Qt.WA_DeleteOnClose)
        self.setWindowTitle(tr("查找教材示例"))
        self.resize(660, 440)
        layout = W.QVBoxLayout(self)
        self.query = W.QLineEdit()
        self.query.setPlaceholderText(tr("输入教材编号、中文或英文名称"))
        layout.addWidget(self.query)
        self.results = W.QListWidget()
        self.results.setUniformItemSizes(True)
        layout.addWidget(self.results)
        self.note = W.QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        buttons = W.QDialogButtonBox(W.QDialogButtonBox.Open | W.QDialogButtonBox.Cancel)
        layout.addWidget(buttons)
        self.open_button = buttons.button(W.QDialogButtonBox.Open)
        self.open_button.setText(tr("打开示例"))
        self.open_button.setDefault(True)
        buttons.button(W.QDialogButtonBox.Cancel).setText(tr("取消"))
        self.titles = lesson_titles()
        self.query.textChanged.connect(self.search)
        self.results.itemActivated.connect(self.choose)
        self.results.currentRowChanged.connect(lambda row: self.open_button.setEnabled(row >= 0))
        buttons.accepted.connect(self.choose)
        buttons.rejected.connect(self.reject)
        self.search("")

    def search(self, query):
        self.results.clear()
        needle = search_text(query)
        for key, titles in self.titles.items():
            if needle and not any(needle in search_text(s) for s in (key, *titles)):
                continue
            name = titles[1 if messages.language == "en" else 0]
            if "-study" in key or key in SWEEP_STUDIES:
                name = tr("研究") + " · " + name
            item = W.QListWidgetItem(f"{key}    {name}")
            item.setData(Qt.Qt.UserRole, key)
            item.setToolTip("\n".join((key, *titles)))
            self.results.addItem(item)
        self.results.setCurrentRow(0 if self.results.count() == 1 else -1)
        self.open_button.setEnabled(self.results.currentRow() >= 0)
        self.note.setText(tr("选择示例后打开对应页面，保留已有工作。计算需另行启动。")
                          if self.results.count() else tr("未找到内置示例。请检查编号或换用名称。"))

    def choose(self):
        item = self.results.currentItem()
        if item is None:
            return
        key = item.data(Qt.Qt.UserRole)
        if self.parent().open_lesson(key) is None:
            self.note.setText(tr("已打开 10 个工程或案例页。请先关闭其中一页。"))
            return
        self.accept()
