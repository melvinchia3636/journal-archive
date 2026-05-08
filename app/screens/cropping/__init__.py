import os
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QSplitter,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    QSizePolicy,
    QProgressDialog,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import qApp

from app.screens.cropping.quad_utils import (
    detect_quad,
    four_point_transform,
    POINT_RADIUS,
)


class CroppingTab(QWidget):
    def __init__(self, workspace):
        super().__init__()
        self.workspace = workspace
        layout = QVBoxLayout()

        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.file_list.currentItemChanged.connect(self._on_selection_changed)

        self.export_btn = QPushButton("Export All Cropped")
        self.export_btn.clicked.connect(self.export_all)

        file_layout = QVBoxLayout()
        file_layout.setContentsMargins(0, 0, 0, 0)
        file_layout.addWidget(self.file_list, 1)
        file_layout.addWidget(self.export_btn)

        file_container = QWidget()
        file_container.setLayout(file_layout)

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setAutoFillBackground(True)
        self.image_label.setMouseTracking(True)
        self.image_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.image_label.mousePressEvent = self._mouse_press
        self.image_label.mouseMoveEvent = self._mouse_move
        self.image_label.mouseReleaseEvent = self._mouse_release

        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setAutoFillBackground(True)
        self.preview_label.setFixedSize(180, 280)
        self.preview_label.setParent(self.image_label)
        pal = self.preview_label.palette()
        pal.setColor(
            self.preview_label.backgroundRole(),
            pal.color(self.preview_label.backgroundRole()).lighter(115),
        )
        self.preview_label.setPalette(pal)
        self.preview_label.setFrameShape(QLabel.StyledPanel)
        self.preview_label.setFrameShadow(QLabel.Sunken)
        self.preview_label.setLineWidth(1)
        self.preview_label.show()

        self.prev_btn = QPushButton("Previous Image")
        self.prev_btn.setEnabled(False)
        self.prev_btn.clicked.connect(self.prev_image)

        self.done_btn = QPushButton("Mark as Done and Next Image")
        self.done_btn.setEnabled(False)
        self.done_btn.clicked.connect(self.mark_done)

        self.rotate_cw_btn = QPushButton("Rotate CW")
        self.rotate_cw_btn.setEnabled(False)
        self.rotate_cw_btn.clicked.connect(lambda: self.rotate_image(-1))
        self.rotate_ccw_btn = QPushButton("Rotate CCW")
        self.rotate_ccw_btn.setEnabled(False)
        self.rotate_ccw_btn.clicked.connect(lambda: self.rotate_image(1))

        rotate_row = QHBoxLayout()
        rotate_row.addWidget(self.rotate_ccw_btn)
        rotate_row.addWidget(self.rotate_cw_btn)
        rotate_row.addStretch()

        btn_row = QHBoxLayout()
        btn_row.addWidget(self.prev_btn)
        btn_row.addWidget(self.done_btn)

        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addLayout(rotate_row)
        right_layout.addWidget(self.image_label, 1)
        right_layout.addLayout(btn_row)

        self.preview_panel = QWidget()
        self.preview_panel.setLayout(right_layout)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(file_container)
        splitter.addWidget(self.preview_panel)
        splitter.setSizes([200, 600])

        layout.addWidget(splitter, 1)
        self.setLayout(layout)

        self.original_image = None
        self.base_image = None
        self.quad_points = None
        self.dragging_index = None
        self.display_scale = 1.0
        self.display_offset = (0, 0)

        self.populate_file_list()

    def populate_file_list(self):
        self.file_list.blockSignals(True)
        self.file_list.clear()
        for f in self.workspace.image_list:
            item = QListWidgetItem(f)
            if self.workspace.is_done(f):
                item.setBackground(Qt.darkGreen)
            self.file_list.addItem(item)
        self.file_list.blockSignals(False)
        if self.file_list.count() > 0:
            self.file_list.setCurrentRow(0)
            self.load_image(0)
        self._update_nav_buttons()

    def load_image(self, index):
        filename = self.workspace.image_list[index]
        path = self.workspace.image_path(filename)
        img = cv2.imread(path)
        if img is None:
            return
        self.original_image = img
        self.base_image = img.copy()
        self.quad_points = self.workspace.get_quad(filename)
        if self.quad_points is None:
            self.quad_points = detect_quad(img)
            if self.quad_points is None:
                h, w = img.shape[:2]
                margin = int(min(h, w) * 0.1)
                self.quad_points = np.array(
                    [
                        [margin, margin],
                        [w - margin, margin],
                        [w - margin, h - margin],
                        [margin, h - margin],
                    ],
                    dtype=np.float32,
                )
            self.workspace.set_quad(filename, self.quad_points)
            self.workspace.flush()
        self._redraw()

    def _on_selection_changed(self, current, previous):
        if (
            previous is not None
            and self.quad_points is not None
            and self.original_image is not None
        ):
            filename = previous.text()
            self.workspace.set_quad(filename, self.quad_points)
            self.workspace.flush()
        if current is not None:
            idx = self.file_list.currentRow()
            self.load_image(idx)
            self.done_btn.setEnabled(True)
            self.rotate_cw_btn.setEnabled(True)
            self.rotate_ccw_btn.setEnabled(True)
            self._update_nav_buttons()

    def _redraw(self):
        if self.original_image is None or self.quad_points is None:
            return
        display = self.base_image.copy()
        pts = self.quad_points.astype(np.int32)
        cv2.polylines(display, [pts], True, (0, 0, 255), 4)
        labels = ["TL", "TR", "BR", "BL"]
        for i, (x, y) in enumerate(pts):
            cv2.circle(display, (x, y), POINT_RADIUS, (255, 0, 0), -1)
            cv2.putText(
                display,
                labels[i],
                (x + 20, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255, 0, 0),
                3,
            )
        self._show_cv_image(display, self.image_label)
        warped = four_point_transform(self.original_image, self.quad_points)
        self._show_cv_image(warped, self.preview_label)

    def _show_cv_image(self, cv_img, label):
        h, w, ch = cv_img.shape
        bytes_per_line = ch * w
        qt_img = QImage(
            cv_img.data, w, h, bytes_per_line, QImage.Format_RGB888
        ).rgbSwapped()
        pixmap = QPixmap.fromImage(qt_img)
        label_w = label.width()
        label_h = label.height()
        if label_w > 0 and label_h > 0:
            scaled = pixmap.scaled(
                label_w, label_h, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            if label is self.image_label:
                self.display_scale = scaled.width() / w
                self.display_offset = (
                    (label_w - scaled.width()) // 2,
                    (label_h - scaled.height()) // 2,
                )
            label.setPixmap(scaled)
        else:
            label.setPixmap(pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.preview_label.move(
            self.image_label.width() - self.preview_label.width() - 10, 10
        )
        self._redraw()

    def _img_to_label_coords(self, img_x, img_y):
        return (
            int(img_x * self.display_scale + self.display_offset[0]),
            int(img_y * self.display_scale + self.display_offset[1]),
        )

    def _label_to_img_coords(self, label_x, label_y):
        if self.display_scale == 0:
            return (0, 0)
        return (
            int((label_x - self.display_offset[0]) / self.display_scale),
            int((label_y - self.display_offset[1]) / self.display_scale),
        )

    def _mouse_press(self, event):
        if self.quad_points is None:
            return
        lx, ly = event.x(), event.y()
        for i in range(4):
            px, py = self._img_to_label_coords(
                int(self.quad_points[i][0]), int(self.quad_points[i][1])
            )
            if abs(lx - px) < POINT_RADIUS * 2 and abs(ly - py) < POINT_RADIUS * 2:
                self.dragging_index = i
                return

    def _mouse_move(self, event):
        if self.dragging_index is not None and self.quad_points is not None:
            ix, iy = self._label_to_img_coords(event.x(), event.y())
            self.quad_points[self.dragging_index] = [ix, iy]
            self._redraw()

    def _mouse_release(self, event):
        if self.dragging_index is not None:
            self.dragging_index = None
            filename = self.file_list.currentItem().text()
            self.workspace.set_quad(filename, self.quad_points)
            self.workspace.flush()

    def mark_done(self):
        item = self.file_list.currentItem()
        if item is not None:
            item.setBackground(Qt.darkGreen)
            self.workspace.set_done(item.text(), True)
            self.workspace.flush()
            self.next_image()

    def _update_nav_buttons(self):
        row = self.file_list.currentRow()
        count = self.file_list.count()
        self.prev_btn.setEnabled(count > 0 and row > 0)

    def prev_image(self):
        row = self.file_list.currentRow()
        if row > 0:
            self.file_list.setCurrentRow(row - 1)

    def next_image(self):
        row = self.file_list.currentRow()
        if row < self.file_list.count() - 1:
            self.file_list.setCurrentRow(row + 1)
        else:
            self.file_list.setCurrentRow(0)

    def rotate_image(self, direction):
        if self.original_image is None or self.quad_points is None:
            return
        angle = direction * 90
        h, w = self.original_image.shape[:2]
        matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        cos = abs(matrix[0, 0])
        sin = abs(matrix[0, 1])
        new_w = int(h * sin + w * cos)
        new_h = int(h * cos + w * sin)
        matrix[0, 2] += new_w / 2 - w / 2
        matrix[1, 2] += new_h / 2 - h / 2
        self.original_image = cv2.warpAffine(
            self.original_image, matrix, (new_w, new_h)
        )
        self.base_image = self.original_image.copy()
        ones = np.ones((4, 1), dtype=np.float32)
        pts_h = np.hstack([self.quad_points, ones])
        rotated = (matrix @ pts_h.T).T.astype(np.float32)
        self.quad_points = rotated
        filename = self.file_list.currentItem().text()
        self.workspace.set_quad(filename, self.quad_points)
        self.workspace.flush()
        self._redraw()

    def export_all(self):
        export_root = QFileDialog.getExistingDirectory(self, "Select Export Folder")
        if not export_root:
            return
        folder_name = f"journal_cropped_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        export_dir = os.path.join(export_root, folder_name)
        os.makedirs(export_dir, exist_ok=True)

        done_images = [
            f for f in self.workspace.image_list if self.workspace.is_done(f)
        ]
        total = len(done_images)
        if total == 0:
            QMessageBox.information(self, "Export", "No images marked as done.")
            return

        progress = QProgressDialog(
            "Exporting cropped images...", "Cancel", 0, total, self
        )
        progress.setWindowTitle("Export")
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)
        progress.show()

        for idx, filename in enumerate(done_images):
            if progress.wasCanceled():
                break
            img = cv2.imread(self.workspace.image_path(filename))
            if img is None:
                progress.setValue(idx + 1)
                continue
            quad = self.workspace.get_quad(filename)
            if quad is None:
                quad = detect_quad(img)
                if quad is None:
                    progress.setValue(idx + 1)
                    continue
            warped = four_point_transform(img, quad)
            stem = Path(filename).stem
            cv2.imwrite(os.path.join(export_dir, f"{stem}_warped.jpg"), warped)
            progress.setLabelText(f"Exported {filename}")
            progress.setValue(idx + 1)
            qApp.processEvents()

        progress.close()
        QMessageBox.information(
            self,
            "Export Complete",
            f"Exported {len(os.listdir(export_dir))} images to {export_dir}",
        )
