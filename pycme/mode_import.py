"""Review measured device data and create a pump-path project from the exact CSV."""

from PySide6 import QtCore as Qt, QtWidgets as W

from .editor import FIELDS
from .hints import bind
from .messages import diagnostic, tr, translate_error
from .model import CME
from .scan_editor import ScanDialog, sampling_text
from .project import MAX_JSON_BYTES, Perturbation, Project
from .solve import DEFAULT_ATOL, DEFAULT_RTOL
from .units import engineering_input, engineering_text


class ModeTable(Qt.QAbstractTableModel):
    columns = ("μ", "Dint · rad/s", "κ₀ · s⁻¹", "κₑₓ · s⁻¹",
               "Dint/2π · MHz", "κ₀/2π · MHz", "κₑₓ/2π · MHz")

    def __init__(self, model, parent):
        super().__init__(parent)
        self.raw = (model.mu, model.dint, model.kappa0, model.kappa_ex)

    def rowCount(self, parent=Qt.QModelIndex()):
        return 0 if parent.isValid() else len(self.raw[0])

    def columnCount(self, parent=Qt.QModelIndex()):
        return 0 if parent.isValid() else len(self.columns)

    def headerData(self, section, orientation, role=Qt.Qt.DisplayRole):
        if role == Qt.Qt.DisplayRole and orientation == Qt.Qt.Horizontal:
            return self.columns[section]
        return super().headerData(section, orientation, role)

    def data(self, index, role=Qt.Qt.DisplayRole):
        if not index.isValid() or role != Qt.Qt.DisplayRole:
            return None
        row, col = index.row(), index.column()
        if col < 4:
            return format(self.raw[col][row], ".15g")
        return engineering_text(("d2", "kappa0", "kappa_ex")[col-4], self.raw[col-3][row])


class ModeImport(W.QDialog):
    def __init__(self, parent, path):
        super().__init__(parent)
        from .desktop import EXAMPLES

        self.path, self.csv, self.project = path, None, None
        self.setWindowTitle(tr("模式表与工程设置"))
        self.resize(1050, 710)
        root = W.QVBoxLayout(self)
        intro = W.QLabel(tr("请用实测参考尺度替换示例值。四列依次为模式编号、积分色散、内损耗及外耦合，原始 SI 数据将随工程保存。"))
        intro.setWordWrap(True)
        bind(intro, "fit")
        root.addWidget(intro)
        body = W.QHBoxLayout()
        root.addLayout(body, 1)
        form_widget = W.QWidget()
        self.form = W.QFormLayout(form_widget)
        self.form.setFieldGrowthPolicy(W.QFormLayout.AllNonFixedFieldsGrow)
        scroll = W.QScrollArea()
        scroll.setWidget(form_widget)
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(335)
        body.addWidget(scroll, 2)
        self.table = W.QTableView()
        self.table.setProperty("helpHeaders", ["模号 μ", "dint", "intrinsic", "external",
                                               "dint.mhz", "kappa0", "kappa_ex"])
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setDefaultSectionSize(115)
        body.addWidget(self.table, 4)

        source = self.defaults = Project.load(EXAMPLES / "fixed_power.json")
        self.fields = {}
        self.pumps = source.pumps
        self.reference_mu = source.model.reference_mu
        for key in ("omega0", "d1", "g0"):
            self.field(key, FIELDS[key], getattr(source.model, key))
        self.scan = W.QPushButton(tr("输入光与扫频路径"))
        bind(self.scan, "pumps")
        self.scan.clicked.connect(self.edit_scan)
        self.form.addRow(self.scan)
        self.field("seed", "PCG64 种子", source.perturbation.seed)
        self.field("rms", "振幅 RMS   ·   √光子", source.perturbation.rms)
        self.method = W.QComboBox()
        self.method.addItems(["RK4", "DOP853"])
        self.form.addRow(tr("求解器"), self.method)
        self.field("step", "固定步长 · ps", source.solver["step"])
        self.field("sample_every", "每 K 步采样", source.sampling.every)
        self.field("output_interval", "输出间隔 / μs", source.sampling.interval)
        self.field("rtol", "相对容差", DEFAULT_RTOL)
        self.field("atol", "绝对容差", DEFAULT_ATOL)
        self.notice = W.QLabel()
        self.notice.setTextFormat(Qt.Qt.PlainText)
        self.notice.setWordWrap(True)
        root.addWidget(self.notice)
        actions = W.QDialogButtonBox(W.QDialogButtonBox.Cancel)
        check = actions.addButton(tr("重新检查并预览"), W.QDialogButtonBox.ActionRole)
        self.confirm = actions.addButton(tr("确认并新建工程"), W.QDialogButtonBox.AcceptRole)
        self.confirm.setObjectName("primary")
        check.clicked.connect(self.validate)
        actions.accepted.connect(self.accept)
        actions.rejected.connect(self.reject)
        root.addWidget(actions)
        for field in self.fields.values():
            field.textChanged.connect(self.changed)
        self.method.currentIndexChanged.connect(self.changed)
        self.changed()
        self.validate()

    def field(self, key, title, value):
        edit = W.QLineEdit(engineering_text(key, value))
        self.form.addRow(tr(title), edit)
        bind(edit, key)
        bind(self.form.labelForField(edit), key)
        self.fields[key] = edit

    def changed(self):
        self.project = None
        self.confirm.setEnabled(False)
        self.notice.setText(tr("参数已修改，请重新预览。"))
        fixed = self.method.currentText() == "RK4"
        for key in ("step", "sample_every", "output_interval", "rtol", "atol"):
            self.form.setRowVisible(self.fields[key], (key in ("step", "sample_every")) == fixed)

    def edit_scan(self):
        self.validate()
        if self.project is None:
            return
        dialog = ScanDialog(self, self.project)
        if dialog.exec() == W.QDialog.Accepted:
            updated = dialog.snapshot()
            self.pumps = updated.pumps
            self.reference_mu = updated.model.reference_mu
            for key, value in updated.path_options().items():
                self.fields[key].setText(engineering_text(key, value))
            if updated.sampling.step:
                self.fields["step"].setText(engineering_text("step", updated.sampling.step))
            self.validate()
        dialog.deleteLater()

    def validate(self):
        self.changed()
        try:
            project = self.make_project()
        except UnicodeDecodeError:
            self.notice.setText(tr("需要 UTF-8 编码的 CSV。"))
            return
        except (ValueError, ArithmeticError, OSError) as error:
            detail = diagnostic(error, self.defaults)
            self.notice.setText(tr("导入失败 · {0}", detail))
            return
        self.project = project
        self.confirm.setEnabled(True)
        mu, noise = project.model.mu, project.perturbation
        self.notice.setText(tr("已读取 {0} 模，μ = {1}…{2}。PCG64 微扰覆盖 {3}…{4}。请确认器件、泵浦、初场与积分设置。",
                               len(mu), mu[0], mu[-1], noise.mu_min, noise.mu_max)
                            + "\n" + sampling_text(project.sampling, 1e6, False))

    def make_project(self):
        def number(key):
            edit = self.fields[key]
            integer = key in ("seed", "sample_every")
            try:
                return int(edit.text()) if integer else engineering_input(key, float(edit.text()))
            except (ValueError, ArithmeticError) as error:
                edit.setFocus()
                edit.selectAll()
                caption = self.form.labelForField(edit).text()
                if integer:
                    raise ValueError(tr("{0} 需要整数。", caption)) from error
                raise ValueError(tr("{0} 输入无效 · {1}", caption, translate_error(error))) from error

        params = {k: number(k) for k in ("omega0", "d1", "g0")}
        params["reference_mu"] = self.reference_mu
        if self.csv is None:
            if self.path.stat().st_size > MAX_JSON_BYTES:
                raise ValueError(tr("模式表过大。请使用不超过 16 MiB 且不超过 32768 模的 CSV。"))
            model = CME.from_csv(self.path, **params)
            self.csv = model.mode_table_csv
        else:
            model = CME(mode_table_csv=self.csv, **params)
        mu = model.mu
        previous = self.table.model()
        if previous is None:
            self.table.setModel(ModeTable(model, self.table))
            self.table.scrollTo(self.table.model().index(model.pump_index, 0))
        noise = Perturbation(seed=number("seed"), rms=number("rms"), mu_min=max(-32, int(mu[0])),
                             mu_max=min(32, int(mu[-1])))
        method = self.method.currentText()
        keys = ("step", "sample_every") if method == "RK4" else ("rtol", "atol", "output_interval")
        project = Project(model, noise, pumps=self.pumps, method=method,
                          nonlinear="fft-split", **{key: number(key) for key in keys})
        if len(project.to_json().encode("utf-8")) > MAX_JSON_BYTES:
            raise ValueError(tr("模式表过大。请使用不超过 16 MiB 且不超过 32768 模的 CSV。"))
        return project
