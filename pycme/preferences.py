"""User preferences live outside projects. Saved templates reuse the project reader."""

import json
from dataclasses import asdict
from pathlib import Path

from PySide6 import QtCore as Qt, QtWidgets as W

from .about import build_type
from .localization import system_language
from .messages import tr
from .project import CENTER_NOISE, Perturbation, Project


def index(settings, name, count, default=0):
    if settings is None:
        return default
    try:
        value = int(settings.value("view/" + name, default))
    except (TypeError, ValueError, OverflowError):
        return default
    return value if 0 <= value < count else default


def enabled(settings, key):
    return settings is not None and str(settings.value(key, "true")).lower() == "true"


def folder(settings, purpose):
    if enabled(settings, "files/remember"):
        value = settings.value("files/" + purpose)
        if isinstance(value, str) and value and Path(value).is_dir():
            return value
    return Qt.QStandardPaths.writableLocation(Qt.QStandardPaths.DocumentsLocation)


def remember_folder(settings, purpose, file):
    if enabled(settings, "files/remember"):
        settings.setValue("files/" + purpose, str(Path(file).resolve().parent))


def template_key(normalized):
    return "defaults/normalized" if normalized else "defaults/physical"


def load_template(settings, normalized):
    if settings is None or not settings.contains(template_key(normalized)):
        return None
    data = settings.value(template_key(normalized))
    if not isinstance(data, str):
        raise ValueError("Invalid template")
    project = Project.from_json(data)
    if project.normalized != normalized or project.preset is not None:
        raise ValueError("Incompatible template")
    if project.perturbation and project.perturbation.algorithm != CENTER_NOISE:
        old = project.perturbation
        noise = Perturbation(seed=old.seed, rms=old.rms, mu_min=old.mu_min, mu_max=old.mu_max)
        field = noise.field(project.initial_mu)
        data = project.to_dict()
        data["initial"].pop("origin", None)
        data["initial"].update(perturbation=asdict(noise), real=field.real.tolist(), imag=field.imag.tolist())
        project = Project.from_json(json.dumps(data)).with_analysis_eta(project.postprocess_eta)
    return project


def backend_key():
    return "backend/" + build_type()


def preferred_backend(settings):
    saved = settings.value(backend_key()) if settings else None
    return saved or "cpu"


def plot_layout(settings, normalized):
    fallback = [{"kind": "spectrum"}, {"kind": "wave"}, {"kind": "cavity"}]
    if settings is None:
        return fallback
    key = "plots/normalized" if normalized else "plots/device"
    if not settings.contains(key):
        fallback[0].update(frequency=("mode", "cold", "reference", "relative")[index(settings, "frequency", 4)])
        return fallback
    raw = settings.value(key)
    if not isinstance(raw, str) or len(raw) > 4096:
        return fallback
    try:
        panels = json.loads(raw)
    except (ValueError, RecursionError):
        return fallback
    if not isinstance(panels, list) or not 1 <= len(panels) <= 3:
        return fallback
    for i, panel in enumerate(panels):
        if not isinstance(panel, dict) or panel.get("kind") not in (
                "spectrum", "wave", "cavity", "port", "input", "dispersion"):
            panels[i] = fallback[i]
        elif panel.get("version") != 2:
            # The original layout saved the implicit linear scale on every exit.
            panel.pop("scale", None)
    return panels


def restore(window):
    settings = window.preferences
    if settings is None:
        return
    try:
        window.editor.restore_layout(json.loads(settings.value("view/sections", "[]")))
    except (ValueError, TypeError, RecursionError):
        window.editor.restore_layout()
    if enabled(settings, "view/geometry"):
        size, divider = settings.value("view/size"), settings.value("view/divider")
        if isinstance(size, Qt.QSize) and size.width() >= 640 and size.height() >= 400:
            window.resize(size.boundedTo(window.screen().availableGeometry().size()))
        if isinstance(divider, Qt.QByteArray):
            window.splitter.restoreState(divider)
    if window.configured_backend:
        return
    window.backend.setCurrentIndex(window.backend.findData(preferred_backend(settings)))
    if window.backend.currentData() == "cuda" and settings.contains("cuda/device"):
        window.select_device(settings.value("cuda/device", 0, type=int))
    if window.backend.currentIndex() < 0:
        window.backend.show()


def persist(window):
    settings = window.preferences
    if settings is None:
        return
    if enabled(settings, "view/geometry"):
        settings.setValue("view/size", window.window().size())
        settings.setValue("view/divider", window.splitter.saveState())
    settings.setValue("view/sections", json.dumps(window.editor.layout_state()))
    window.remember_panels()
    for normalized, layout in window.layouts.items():
        key = "plots/normalized" if normalized else "plots/device"
        settings.setValue(key, json.dumps(layout))
    settings.sync()


def edit_preferences(window):
    host = getattr(window, "workspace", None) or window
    settings = window.preferences
    if settings is None:
        host.statusBar().showMessage(tr("缺少有效的用户配置目录。"), 8000)
        return
    dialog = W.QDialog(window)
    dialog.setWindowTitle(tr("全局偏好"))
    dialog.setMinimumWidth(490)
    form = W.QFormLayout(dialog)
    language = W.QComboBox()
    for key, title in (("", tr("跟随系统")), ("en", "English"), ("zh-CN", "简体中文")):
        language.addItem(title, key)
    language.setCurrentIndex(max(0, language.findData(settings.value("language", ""))))
    form.addRow(tr("语言"), language)
    backend = W.QComboBox()
    backend.addItem(tr("随发行包"), "")
    for i in range(window.backend.count()):
        backend.addItem(window.backend.itemText(i), window.backend.itemData(i))
    backend.setCurrentIndex(max(0, backend.findData(settings.value(backend_key(), ""))))
    form.addRow(tr("默认计算后端"), backend)
    form.addRow(W.QLabel(tr("重启时使用所选后端，不会改变当前任务。")))
    form.addRow(W.QLabel(tr("按屏幕 DPI 自动缩放")))
    geometry = W.QCheckBox(tr("记住窗口尺寸和面板位置"))
    geometry.setChecked(enabled(settings, "view/geometry"))
    form.addRow(geometry)
    remember = W.QCheckBox(tr("记住打开和导出目录"))
    remember.setChecked(enabled(settings, "files/remember"))
    form.addRow(remember)
    folders = {}
    for name, caption in (("open", "打开目录"), ("export", "导出目录")):
        row = W.QHBoxLayout()
        field = W.QLineEdit(folder(settings, name))
        field.setToolTip(field.text())
        field.textChanged.connect(field.setToolTip)
        field.setReadOnly(True)
        choose = W.QPushButton(tr("选取…"))

        def select(checked=False, line=field):
            chosen = W.QFileDialog.getExistingDirectory(dialog, tr("工作目录"), line.text())
            if chosen:
                line.setText(chosen)

        choose.clicked.connect(select)
        for control in (field, choose):
            control.setEnabled(remember.isChecked())
            remember.toggled.connect(control.setEnabled)
            row.addWidget(control)
        form.addRow(tr(caption), row)
        folders[name] = field
    buttons = W.QDialogButtonBox(W.QDialogButtonBox.Ok | W.QDialogButtonBox.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)
    accepted = dialog.exec()
    dialog.deleteLater()
    if not accepted:
        return
    settings.setValue(backend_key(), backend.currentData())
    settings.setValue("files/remember", remember.isChecked())
    settings.setValue("view/geometry", geometry.isChecked())
    if not geometry.isChecked():
        settings.remove("view/size")
        settings.remove("view/divider")
    for name, field in folders.items():
        if remember.isChecked():
            settings.setValue("files/" + name, field.text())
        else:
            settings.remove("files/" + name)
    code = language.currentData()
    host.set_language(code or system_language(), remember=bool(code))
    if not code:
        settings.remove("language")
    settings.sync()
    if settings.status() != Qt.QSettings.NoError:
        host.statusBar().showMessage(tr("设置未能写入，请检查配置目录。"), 8000)
