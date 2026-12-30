"""Native desktop commands. Shortcuts and buttons follow the same enabled state."""

import sys
from PySide6 import QtCore as Qt, QtGui, QtWidgets as W

from . import about, messages
from .hints import bind
from .analysis_ui import analysis_menu


class ButtonAction(QtGui.QAction):
    """An alternate route to an existing operation, including its busy guard."""

    def __init__(self, menu, caption, button, shortcut=""):
        super().__init__(caption, menu)
        self.follow(button)
        if button.menu():
            self.setMenu(button.menu())
        else:
            self.triggered.connect(button.click)
        if shortcut:
            self.setShortcut(shortcut)
        button.installEventFilter(self)
        menu.addAction(self)

    def follow(self, button):
        self.setEnabled(button.isEnabled() and button.isVisibleTo(button.window()))

    def eventFilter(self, button, event):
        if event.type() in (Qt.QEvent.EnabledChange, Qt.QEvent.Show, Qt.QEvent.Hide):
            self.follow(button)
        return False


def command(menu, text, execute, shortcut="", *, topic=None):
    action = menu.addAction(text)
    if shortcut:
        action.setShortcut(shortcut)
    if topic:
        bind(action, topic)
    action.triggered.connect(lambda: execute())
    return action


def choices(menu, title, box):
    options = menu.addMenu(title)
    group = QtGui.QActionGroup(options)
    # A plot menu follows the selected spectrum, even after the original plot is removed.
    current = box if callable(box) else lambda: box

    def select(index):
        box = current()
        if (box is not None and box.isEnabled() and not box.isHidden()
                and box.model().index(index, 0).flags() & Qt.Qt.ItemIsEnabled):
            box.setCurrentIndex(index)

    def refresh():
        box = current()
        if box is None:
            return
        if not group.actions():
            for index in range(box.count()):
                action = command(options, box.itemText(index), lambda i=index: select(i))
                action.setCheckable(True)
                group.addAction(action)
        for i, action in enumerate(group.actions()):
            action.setChecked(i == box.currentIndex())
            action.setText(box.itemText(i))
            action.setEnabled(box.isEnabled() and box.model().index(i, 0).flags() & Qt.Qt.ItemIsEnabled
                              == Qt.Qt.ItemIsEnabled)

    options.aboutToShow.connect(refresh)
    refresh()
    return options


def language_menu(menu, window):
    submenu = menu.addMenu("语言")
    for code, title in (("en", "English"), ("zh-CN", "简体中文")):
        action = command(submenu, title, lambda value=code: window.set_language(value))
        action.setCheckable(True)
        action.setData(code)

    def refresh():
        for item in submenu.actions():
            item.setChecked(item.data() == messages.language)

    submenu.aboutToShow.connect(refresh)
    refresh()


def edit_menu(menu, window):
    items = []

    def execute(name):
        field = window.focusWidget()
        if isinstance(field, W.QLineEdit) and field.isEnabled():
            getattr(field, name)()

    for caption, name, key in (("撤销", "undo", "Ctrl+Z"), ("重做", "redo", "Ctrl+Y"),
                               ("剪切", "cut", "Ctrl+X"), ("复制", "copy", "Ctrl+C"),
                               ("粘贴", "paste", "Ctrl+V"), ("全选", "selectAll", "Ctrl+A")):
        # The focused editor processes its native shortcuts, including decimal input.
        item = command(menu, caption, lambda n=name: execute(n), key)
        items.append(item)

    def refresh():
        field = window.focusWidget()
        valid = isinstance(field, W.QLineEdit) and field.isEnabled()
        editable = valid and not field.isReadOnly()
        states = (editable and field.isUndoAvailable(), editable and field.isRedoAvailable(),
                  editable and field.hasSelectedText(), valid and field.hasSelectedText(),
                  editable and bool(W.QApplication.clipboard().text()), valid)
        for action, enabled in zip(items, states, strict=True):
            action.setEnabled(enabled)

    menu.aboutToShow.connect(refresh)
    menu.addSeparator()
    ButtonAction(menu, "恢复载入的参数与初态", window.editor.reset_button)


def examples_menu(menu, open_file, open_case, open_study, workspace=None):
    """Documents and research tabs offer the same presets and study entry points."""
    from .literature import EXAMPLE_GROUPS, TITLES, preset_title
    from .lesson_ui import BASIC, RESEARCH_PAGES, SWEEP_STUDIES
    documents = {}
    for name, title in BASIC.items():
        documents[command(menu, title, lambda path=name: open_file(path + ".json"))] = title
    if workspace:
        for key, title in SWEEP_STUDIES.items():
            command(menu, title, lambda name=key: workspace.open_lesson(name))
        command(menu, "查找教材示例…", workspace.find_lesson)
    menu.addSeparator()
    groups = {}
    for case, name in EXAMPLE_GROUPS.items():
        group = groups[case] = menu.addMenu(f"{case} · {name}")
        bind(group.menuAction(), case)
    actions = {}
    for key in TITLES:
        case = key[:3]
        actions[key] = command(groups[case], preset_title(key), lambda preset=key: open_case(preset), topic=case)
        documents[actions[key]] = case
    command(groups["E03"], RESEARCH_PAGES["E03-study"], lambda: open_study(0), topic="E03")
    command(groups["E04"], RESEARCH_PAGES["E04-study"], lambda: open_study(2), topic="E04")
    return actions, documents


def main_menu(window, examples):
    host = window.workspace or window
    window.bar = bar = window.menuBar()
    file = bar.addMenu("文件")
    window.new_action = command(file, "新建工程", host.create_dialog, "Ctrl+N")
    window.open_action = command(file, "打开项目", host.open_dialog, "Ctrl+O")
    window.save_action = command(file, "另存项目", lambda: window.save_dialog("json"), "Ctrl+Shift+S")
    if window.workspace:
        duplicate = command(file, "复制标签页", host.duplicate, "Ctrl+Shift+D")
        command(file, "关闭标签页", host.close_current, "Ctrl+W")
    file.addSeparator()
    imports = file.addMenu("导入")
    exports = file.addMenu("导出")
    bind(exports.menuAction(), "project.export")
    window.import_action = command(imports, "模式表 CSV…", lambda: host.import_modes(), topic="导入模式表 CSV…")
    if window.workspace:
        window.document_actions.update({window.new_action: "新建工程", window.open_action: "打开项目",
                                        window.import_action: "导入模式表 CSV…", duplicate: "duplicate"})
    window.parameters_in = command(imports, "参数 JSON…", window.import_parameters, topic="导入参数 JSON…")
    window.curve_in = command(imports, "色散 JSON…", window.choose_curve)
    window.parameters_out = command(exports, "参数 JSON…", lambda: window.save_dialog("parameters"))
    window.curve_out = command(exports, "色散 JSON…", window.export_curve)
    window.h5_action = command(exports, "结果 HDF5…", lambda: window.save_dialog("h5"), topic="导出 HDF5")
    window.csv_action = command(exports, "当前帧频谱 CSV…", lambda: window.save_dialog("csv"), topic="导出频谱")
    file.addSeparator()
    command(file, "退出", host.close, "Ctrl+Q")
    edit_menu(bar.addMenu("编辑"), window)
    view = bar.addMenu("视图")
    systems = QtGui.QActionGroup(view)
    for normalized, caption in ((False, "工程参数"), (True, "归一化参数")):
        button = window.system.buttons[normalized]
        action = ButtonAction(view, caption, button)
        action.setCheckable(True)
        systems.addAction(action)
        action.setChecked(button.isChecked())
        button.toggled.connect(action.setChecked)
    window.frequency_menu = choices(view, "光谱横轴", lambda: window.frequency)
    window.scale_menu = choices(view, "光谱纵轴", lambda: window.scale)
    command(view, "恢复布局", window.restore_layout)
    simulation = bar.addMenu("仿真")
    ButtonAction(simulation, "运行仿真", window.run_button, "F5")
    ButtonAction(simulation, "取消", window.cancel_button, "Shift+F5")
    if window.backend.count() > 1:
        window.backend_menu = choices(simulation, "计算后端", window.backend)
    window.grid_action = command(simulation, "二维扫描", window.open_grid)
    if window.workspace:
        window.refresh_grid_action = command(simulation, "用本页参数更新二维扫描…",
                                             lambda: host.open_grid(window, refresh=True))
    window.hold_action = command(simulation, "固定失谐续算…", window.open_hold)
    analysis_menu(window, bar, "project")
    examples.setTitle("示例")
    examples.addSeparator()
    window.compare_action = command(examples, "读数对照", window.compare_example)
    window.restore_action = command(examples, "恢复文献预设", window.restore_preset)
    window.examples_button = bar.addMenu(examples)
    settings = bar.addMenu("设置")
    language_menu(settings, window)
    window.hover_action = host.hover_action if window.workspace else hover_action(window)
    settings.addAction(window.hover_action)
    command(settings, "全局偏好…", lambda: window.show_preferences(), "Ctrl+,")
    window.default_action = command(settings, "将当前参数设为新建工程默认值…", lambda: window.save_defaults())
    command(settings, "恢复默认设置…", lambda: window.reset_preferences())
    help_menu = bar.addMenu("帮助")
    window.help_action = command(help_menu, "离线教程", window.open_guide, "F1")
    if not getattr(sys, "frozen", False):
        command(help_menu, "构建并打开离线教程", lambda: window.open_guide(rebuild=True))
    window.gpu_guide_action = command(
        help_menu, "GPU 模式数与 FFT", lambda: window.open_guide(section="gpuWindows"))
    help_menu.addSeparator()
    command(help_menu, "项目官网", lambda: about.open_site(window))
    command(help_menu, "GitHub", lambda: QtGui.QDesktopServices.openUrl(
        Qt.QUrl("https://github.com/psiQAQ/pyCME")))
    window.update_action = command(help_menu, "检查更新…", lambda: about.check_update(window))
    command(help_menu, "关于 pyCME", lambda: about.about(window))


def hover_action(host):
    action = QtGui.QAction("显示悬停说明", host)
    action.setCheckable(True)
    saved = host.preferences.value("help/hover", True) if host.preferences else True
    action.setChecked(str(saved).lower() != "false")
    action.toggled.connect(host.hints.toggle)
    return action


def research_menu(dialog, *, scan):
    """Keep the archive operations in the window that owns their data."""
    host = dialog.parentWidget()
    workspace = dialog.workspace
    dialog.bar = bar = W.QMenuBar(dialog)
    dialog.layout().setMenuBar(bar)
    file = bar.addMenu("文件")
    if workspace:
        new = command(file, "新建工程", workspace.create_dialog, "Ctrl+N")
        open_project = command(file, "打开项目", workspace.open_dialog)
    ButtonAction(file, "打开结果" if scan else "重开批次", dialog.open_button, "Ctrl+O")
    if scan:
        ButtonAction(file, "另存结果", dialog.save_button, "Ctrl+Shift+S")
    else:
        ButtonAction(file, "导出", dialog.export_button)
    file.addSeparator()
    if workspace:
        command(file, "关闭标签页", workspace.close_current, "Ctrl+W")
        command(file, "退出", workspace.close, "Ctrl+Q")
    else:
        command(file, "关闭窗口", dialog.close, "Ctrl+W")
    run = bar.addMenu("仿真")
    ButtonAction(run, "运行扫描" if scan else "新建批次并运行", dialog.run_button, "F5")
    ButtonAction(run, "取消", dialog.stop_button, "Shift+F5")
    if scan:
        ButtonAction(run, "停扫续算", dialog.hold_button)
        ButtonAction(run, "按存档复算", dialog.replay_button)
        ButtonAction(run, "记录人工复核", dialog.review_button)
    else:
        ButtonAction(run, "复算选中", dialog.replay_one)
        ButtonAction(run, "整批复算", dialog.replay_all)
        ButtonAction(run, "保存人工复核", dialog.review_button)
    analysis_menu(dialog, bar, "grid" if scan else "batch")
    if hasattr(host, "set_language"):
        if workspace:
            workspace.add_research_menu(dialog, run)
            dialog.document_actions.update({new: "新建工程", open_project: "打开项目"})
        settings = bar.addMenu("设置")
        language_menu(settings if workspace else bar, host)
        settings.addAction(host.hover_action)
        if workspace:
            command(settings, "全局偏好…", workspace.show_preferences, "Ctrl+,")
        help_menu = bar.addMenu("帮助")
        if scan:
            command(help_menu, "离线教程", lambda: host.open_guide(section="grid"), "F1")
        else:
            command(help_menu, "离线教程", dialog.open_guide, "F1")
        if workspace and not getattr(sys, "frozen", False):
            command(help_menu, "构建并打开离线教程", lambda: host.open_guide(rebuild=True))
