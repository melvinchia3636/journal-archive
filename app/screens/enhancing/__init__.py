from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel


class EnhancingTab(QWidget):
    def __init__(self, workspace):
        super().__init__()
        self.workspace = workspace
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Enhancing"))
        self.setLayout(layout)
