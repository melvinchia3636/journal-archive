import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout
from PyQt5.QtCore import Qt

from app.screens import WorkspaceScreen, CroppingTab, EnhancingTab, DateGroupingTab


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Journal Archive")
        self.setGeometry(100, 100, 800, 600)

        self.stack = QWidget()
        self.main_layout = QVBoxLayout(self.stack)
        self.setCentralWidget(self.stack)

        self.workspace_screen = WorkspaceScreen(self.on_workspace_loaded)
        self.main_layout.addWidget(self.workspace_screen)

    def on_workspace_loaded(self, workspace):
        self.main_layout.removeWidget(self.workspace_screen)
        self.workspace_screen.hide()

        tabs = QTabWidget()
        tabs.addTab(CroppingTab(workspace), "Cropping")
        tabs.addTab(EnhancingTab(workspace), "Enhancing")
        tabs.addTab(DateGroupingTab(workspace), "Date Grouping")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.addWidget(tabs)
        self.setCentralWidget(container)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.showFullScreen()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
