import os
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QFileDialog, QMessageBox
from PyQt5.QtCore import Qt

from app.models.workspace import Workspace


class WorkspaceScreen(QWidget):
    def __init__(self, on_workspace_loaded):
        super().__init__()
        self.on_workspace_loaded = on_workspace_loaded
        layout = QVBoxLayout()
        layout.addStretch()
        label = QLabel("Journal Archive")
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("font-size: 32px; font-weight: bold; margin-bottom: 40px;")
        layout.addWidget(label)

        new_btn = QPushButton("New Workspace")
        new_btn.setFixedSize(250, 50)
        new_btn.clicked.connect(self.new_workspace)
        open_btn = QPushButton("Open Workspace")
        open_btn.setFixedSize(250, 50)
        open_btn.clicked.connect(self.open_workspace)

        btn_layout = QVBoxLayout()
        btn_layout.setAlignment(Qt.AlignCenter)
        btn_layout.addWidget(new_btn)
        btn_layout.addSpacing(15)
        btn_layout.addWidget(open_btn)
        layout.addLayout(btn_layout)
        layout.addStretch()
        self.setLayout(layout)

    def new_workspace(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Create Workspace", "", "Journal Workspace (*.jrnlwkspc)"
        )
        if not path:
            return
        if not path.endswith(".jrnlwkspc"):
            path += ".jrnlwkspc"
        source = QFileDialog.getExistingDirectory(self, "Select Folder with JPG Images")
        if not source:
            return
        for f in os.listdir(source):
            if os.path.isfile(os.path.join(source, f)):
                ext = os.path.splitext(f)[1].lower()
                if ext != ".jpg":
                    QMessageBox.critical(
                        self, "Error", "Source folder must contain only JPG images."
                    )
                    return
        ws = Workspace(path)
        ws.create(source)
        ws.pack()
        self.on_workspace_loaded(ws)

    def open_workspace(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Workspace", "", "Journal Workspace (*.jrnlwkspc)"
        )
        if not path:
            return
        ws = Workspace(path)
        ws.extract()
        self.on_workspace_loaded(ws)
