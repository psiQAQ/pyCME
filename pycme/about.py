"""Version details and user-initiated, asynchronous update checks."""

import json
from pathlib import Path
import platform
import subprocess
import sys

import numpy as np
import scipy
from PySide6 import QtCore as Qt, QtGui, QtNetwork, QtWidgets as W

from . import messages
from .messages import tr
from .updates import API, SITE, LATEST, release_status
from .version import __version__, host_info


def build_type():
    if not getattr(sys, "frozen", False):
        return "source"
    from .cuda_plan import ARCHITECTURES, image_name

    base = Path(__file__).resolve().parents[1]
    if any((base / image_name(arch)).is_file() for arch in ARCHITECTURES):
        return "universal"
    return "cpu"


def revision():
    try:
        if build_type() == "source":
            root = Path(__file__).resolve().parents[1]
            if (root / ".git").exists():
                return subprocess.check_output(
                    ["git", "rev-parse", "--short=12", "HEAD"], cwd=root, timeout=2, text=True,
                    stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
                ).strip()
        else:
            path = Path(sys.executable).parent / "BUILD.json"
            meta = json.loads(path.read_text(encoding="utf-8"))
            return str(meta["application_revision"])[:12]
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        pass
    return tr("未知")


def about(window):
    build = tr("源码") if build_type() == "source" else f"Windows x64 {build_type().upper()} · {tr('未签名')}"
    last = tr("尚未运行")
    if window.result is not None:
        runtime = window.result.runtime
        last = f"{runtime['backend'].upper()} · {runtime['device']} · {runtime['dtype']}"
    system, _, machine = host_info()
    details = [
        f"{tr('构建')}   {build}     {tr('提交')}   {revision()}",
        f"{system} · {machine} · Python {platform.python_version()}",
        f"NumPy {np.__version__} · SciPy {scipy.__version__} · Qt {Qt.qVersion()}",
        f"{tr('上次计算')}   {last}",
        f"{tr('许可证')}   MIT · {tr('第三方组件遵循各自许可。')}",
        SITE, "https://github.com/psiQAQ/pyCME",
    ]
    box = W.QMessageBox(window)
    box.setProperty("helpTopic", "关于 pyCME")
    box.setTextFormat(Qt.Qt.PlainText)
    box.setWindowTitle(tr("关于 pyCME"))
    box.setText(f"pyCME  {__version__}")
    box.setInformativeText("\n".join(details))
    box.exec()


def open_site(window):
    if not QtGui.QDesktopServices.openUrl(Qt.QUrl(SITE + ("zh/" if messages.language == "zh-CN" else ""))):
        window.statusBar().showMessage(tr("无法打开系统浏览器。"), 5000)


def check_update(window):
    if not window.update_action.isEnabled():
        return
    window.update_action.setEnabled(False)
    window.statusBar().showMessage(tr("正在查询 GitHub 正式版…"))
    network = QtNetwork.QNetworkAccessManager(window)
    request = QtNetwork.QNetworkRequest(Qt.QUrl(API))
    request.setRawHeader(b"Accept", b"application/vnd.github+json")
    request.setRawHeader(b"User-Agent", b"pyCME-update-check")
    request.setAttribute(QtNetwork.QNetworkRequest.RedirectPolicyAttribute,
                         QtNetwork.QNetworkRequest.ManualRedirectPolicy)
    reply = network.get(request)
    reply.setReadBufferSize(1024 * 1024 + 1)
    timeout = Qt.QTimer(reply)
    timeout.setSingleShot(True)
    timeout.timeout.connect(reply.abort)

    def finished():
        expired = not timeout.isActive()
        timeout.stop()
        window.update_action.setEnabled(True)
        window.statusBar().clearMessage()
        network.deleteLater()
        if not window.isVisible():
            return
        status = reply.attribute(QtNetwork.QNetworkRequest.HttpStatusCodeAttribute)
        version = None
        if expired:
            state = "timeout"
        elif status is None or (status == 200 and reply.error() != QtNetwork.QNetworkReply.NoError):
            state = "offline"
        else:
            try:
                state, version = release_status(status, bytes(reply.readAll()))
            except (ValueError, RecursionError):
                state = "invalid"
        show_release(window, state, version)

    reply.finished.connect(finished)
    timeout.start(10000)


def show_release(window, state, version):
    details = {
        "new": "有新版本可用。", "current": "已是最新正式版。", "ahead": "当前版本高于最新正式版。",
        "empty": "目前没有可查询的正式版。", "limit": "GitHub 暂时限制访问，请稍后手动重试。",
        "timeout": "检查更新超时，请稍后重试。", "offline": "无法连接 GitHub。请检查网络，离线计算仍可使用。",
        "invalid": "未能识别正式版信息，请直接查看 GitHub。",
    }
    box = W.QMessageBox(window)
    box.setProperty("helpTopic", "检查更新…")
    box.setWindowTitle("pyCME")
    box.setText(tr(details[state]))
    versions = f"{tr('当前版本')}   {__version__}"
    if version:
        versions += f"\n{tr('最新正式版')}   {version}"
    box.setInformativeText(versions)
    link = box.addButton(tr("打开发布说明与下载"), W.QMessageBox.ActionRole)
    box.addButton(W.QMessageBox.Close)
    box.exec()
    if box.clickedButton() == link:
        QtGui.QDesktopServices.openUrl(Qt.QUrl(LATEST))
