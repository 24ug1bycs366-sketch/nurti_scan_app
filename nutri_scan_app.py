# nutriscan_strongmint_refined_rightresults_proportional.py
"""
NutriScan — Refined Mint UI + Camera Capture
- Results panel on the right
- Results card is compact, not full-height column
"""

import sys, os
import cv2
import numpy as np
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QPixmap, QImage, QDesktopServices, QFont, QColor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QPushButton, QWidget,
    QHBoxLayout, QVBoxLayout, QFileDialog, QFrame, QProgressBar,
    QScrollArea, QMessageBox, QGraphicsDropShadowEffect, QDialog,
    QSizePolicy
)

PROJECT_PDF_PATH = "/mnt/data/DOC-20251104-WA0011..pdf"
PAGE_BG = "#CCF1E1"  # mint background


def cv_to_pixmap(img, max_size=320):
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    qimg = QImage(rgb.data, w, h, 3 * w, QImage.Format_RGB888)
    pix = QPixmap.fromImage(qimg)
    return pix.scaled(max_size, max_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


class CameraDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Capture from camera")
        self.resize(640, 480)

        self.captured_frame = None
        self.cap = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.preview = QLabel("Opening camera...")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet("""
            background:#111;
            color:#EEE;
            border-radius:8px;
        """)
        layout.addWidget(self.preview, stretch=1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_capture = QPushButton("Capture")
        self.btn_capture.setCursor(Qt.PointingHandCursor)
        self.btn_capture.setStyleSheet("""
            QPushButton {
                background:#16A34A;
                color:white;
                border-radius:18px;
                padding:8px 18px;
                font-weight:600;
                border:none;
            }
            QPushButton:hover {
                background:#15803D;
            }
        """)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background:#6B7280;
                color:white;
                border-radius:18px;
                padding:8px 18px;
                font-weight:500;
                border:none;
            }
            QPushButton:hover {
                background:#4B5563;
            }
        """)

        btn_row.addStretch()
        btn_row.addWidget(self.btn_capture)
        btn_row.addWidget(self.btn_cancel)
        layout.addLayout(btn_row)

        self.btn_capture.clicked.connect(self.on_capture)
        self.btn_cancel.clicked.connect(self.reject)

        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            self.preview.setText("Unable to open camera.")
        else:
            self.timer = QTimer(self)
            self.timer.timeout.connect(self.update_frame)
            self.timer.start(30)

    def update_frame(self):
        if not self.cap:
            return
        ret, frame = self.cap.read()
        if not ret:
            return
        self.current_frame = frame
        self.preview.setPixmap(cv_to_pixmap(frame, max_size=440))

    def on_capture(self):
        if hasattr(self, "current_frame"):
            self.captured_frame = self.current_frame.copy()
            self.accept()
        else:
            QMessageBox.information(self, "Camera", "No frame captured yet.")

    def closeEvent(self, event):
        if getattr(self, "cap", None) is not None:
            self.cap.release()
            self.cap = None
        if hasattr(self, "timer"):
            self.timer.stop()
        super().closeEvent(event)


class ResultCard(QFrame):
    def __init__(self, title: str, text: str):
        super().__init__()

        self.setObjectName("ResultCard")
        self.setMinimumHeight(80)
        self.setStyleSheet("""
            QFrame#ResultCard {
                background: #FFFFFF;
                border-radius: 14px;
                border: 1px solid rgba(15, 118, 110, 0.10);
            }
        """)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(15, 118, 110, 40))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 10, 16, 12)
        layout.setSpacing(3)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(
            "color:#065F46; font-size:15px; font-weight:600; background: transparent;"
        )

        text_lbl = QLabel(text)
        text_lbl.setWordWrap(True)
        text_lbl.setStyleSheet(
            "color:#374151; font-size:13px; background: transparent;"
        )

        layout.addWidget(title_lbl)
        layout.addWidget(text_lbl)


class NutriScan(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("NutriScan — Nutrition Screening")
        self.resize(1200, 800)
        self.loaded_img = None

        self.setStyleSheet(f"""
            QMainWindow {{
                background: {PAGE_BG};
            }}
            QScrollArea, QScrollArea QWidget {{
                background: {PAGE_BG};
                border: none;
            }}
            QLabel {{
                font-family: "Segoe UI", "Roboto", sans-serif;
                background: transparent;
            }}
            QPushButton {{
                font-family: "Segoe UI", "Roboto", sans-serif;
                font-size: 13px;
            }}
        """)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(24, 0, 24, 32)
        root_layout.setSpacing(24)

        navbar = self.build_navbar()
        root_layout.addWidget(navbar)

        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(24)
        page_layout.setAlignment(Qt.AlignTop)

        # TOP ROW: upload card (left) + results panel (right)
        upload_card = self.build_upload_card()
        results_panel = self.build_results_panel()   # compact panel

        top_row = QHBoxLayout()
        top_row.setSpacing(20)
        top_row.addWidget(upload_card, stretch=3)
        top_row.addWidget(results_panel, stretch=2)

        page_layout.addLayout(top_row)

        # Features row below
        features = self.build_features_row()
        page_layout.addWidget(features, alignment=Qt.AlignHCenter)

        root_layout.addWidget(page)
        scroll.setWidget(root)
        self.setCentralWidget(scroll)

    # ---------- UI BUILDERS ----------

    def build_navbar(self) -> QWidget:
        nav = QFrame()
        nav.setObjectName("Navbar")
        nav.setFixedHeight(72)
        nav.setStyleSheet("""
            QFrame#Navbar {
                background: #FFFFFF;
                border-bottom: 1px solid rgba(15, 118, 110, 0.10);
            }
        """)

        layout = QHBoxLayout(nav)
        layout.setContentsMargins(32, 12, 32, 12)
        layout.setSpacing(16)

        title_box = QVBoxLayout()
        title_box.setSpacing(0)

        brand = QLabel("NutriScan")
        brand.setFont(QFont("Segoe UI", 19, QFont.DemiBold))
        brand.setStyleSheet("color:#059669; background: transparent;")

        tagline = QLabel("Camera-based, zero-cost nutrition screening prototype.")
        tagline.setStyleSheet("color:#4B5563; font-size:12px; background: transparent;")
        title_box.addWidget(brand)
        title_box.addWidget(tagline)

        layout.addLayout(title_box)
        layout.addStretch()

        for name in ("Home", "Scan", "About"):
            btn = QPushButton(name)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFlat(True)
            btn.setStyleSheet("""
                QPushButton {
                    border:none;
                    background: transparent;
                    color:#374151;
                    padding:4px 10px;
                    font-weight:500;
                }
                QPushButton:hover {
                    color:#059669;
                }
            """)
            layout.addWidget(btn)

        pdf_btn = QPushButton("Help / Project PDF")
        pdf_btn.setCursor(Qt.PointingHandCursor)
        pdf_btn.setStyleSheet("""
            QPushButton {
                background:#D1FAE5;
                border-radius:18px;
                padding:7px 16px;
                color:#047857;
                border:1px solid #A7F3D0;
                font-weight:600;
            }
            QPushButton:hover {
                background:#A7F3D0;
            }
        """)
        pdf_btn.clicked.connect(self.open_pdf)
        layout.addWidget(pdf_btn)

        return nav

    def build_upload_card(self) -> QWidget:
        card = QFrame()
        card.setObjectName("UploadCard")
        card.setStyleSheet("""
            QFrame#UploadCard {
                background:#FFFFFF;
                border-radius:24px;
                border:1px solid rgba(15, 118, 110, 0.10);
            }
        """)

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(26)
        shadow.setOffset(0, 14)
        shadow.setColor(QColor(15, 118, 110, 40))
        card.setGraphicsEffect(shadow)

        layout = QHBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(26)

        # LEFT
        left_box = QVBoxLayout()
        left_box.setSpacing(10)

        header = QLabel("Upload a face image")
        header.setStyleSheet(
            "color:#065F46; font-size:17px; font-weight:600; background: transparent;"
        )

        sub = QLabel(
            "Use a clear, front-facing photo in natural or soft light. "
            "NutriScan estimates risk based only on visible cues."
        )
        sub.setWordWrap(True)
        sub.setStyleSheet(
            "color:#4B5563; font-size:12px; background: transparent;"
        )
        left_box.addWidget(header)
        left_box.addWidget(sub)

        self.preview = QLabel("No Image\nPreview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setFixedSize(340, 340)
        self.preview.setStyleSheet("""
            QLabel {
                background: #F3F4F6;
                border-radius:18px;
                border: 2px dashed #9CA3AF;
                color:#6B7280;
                font-size:13px;
            }
        """)
        left_box.addWidget(self.preview)

        # RIGHT
        right_box = QVBoxLayout()
        right_box.setSpacing(12)
        right_box.addStretch()

        self.btn_camera = QPushButton("Use camera")
        self.btn_camera.setCursor(Qt.PointingHandCursor)
        self.btn_camera.setFixedHeight(40)
        self.btn_camera.setStyleSheet("""
            QPushButton {
                background:#16A34A;
                color:white;
                border-radius:20px;
                border:none;
                font-weight:600;
            }
            QPushButton:hover {
                background:#15803D;
            }
        """)
        self.btn_camera.clicked.connect(self.capture_from_camera)
        right_box.addWidget(self.btn_camera)

        self.btn_choose = QPushButton("Choose image")
        self.btn_choose.setCursor(Qt.PointingHandCursor)
        self.btn_choose.setFixedHeight(44)
        self.btn_choose.setStyleSheet("""
            QPushButton {
                background:#16A34A;
                color:white;
                border-radius:22px;
                border:none;
                font-weight:600;
            }
            QPushButton:hover {
                background:#15803D;
            }
        """)
        self.btn_choose.clicked.connect(self.choose_image)

        self.btn_analyze = QPushButton("Run screening")
        self.btn_analyze.setCursor(Qt.PointingHandCursor)
        self.btn_analyze.setFixedHeight(44)
        self.btn_analyze.setEnabled(False)
        self.btn_analyze.setStyleSheet("""
            QPushButton {
                border-radius:22px;
                border:none;
                font-weight:600;
                color:white;
                background:#16A34A;
            }
            QPushButton:hover:enabled {
                background:#15803D;
            }
            QPushButton:disabled {
                background:#6EE7B7;
            }
        """)
        self.btn_analyze.clicked.connect(self.analyze)

        self.btn_remove = QPushButton("Remove image")
        self.btn_remove.setCursor(Qt.PointingHandCursor)
        self.btn_remove.setVisible(False)
        self.btn_remove.setFixedHeight(38)
        self.btn_remove.setStyleSheet("""
            QPushButton {
                background:#EF4444;
                color:white;
                border-radius:19px;
                border:none;
                font-weight:500;
            }
            QPushButton:hover {
                background:#DC2626;
            }
        """)
        self.btn_remove.clicked.connect(self.remove_image)

        right_box.addWidget(self.btn_choose)
        right_box.addWidget(self.btn_analyze)
        right_box.addWidget(self.btn_remove)

        self.loader = QProgressBar()
        self.loader.setVisible(False)
        self.loader.setFixedHeight(7)
        self.loader.setTextVisible(False)
        self.loader.setRange(0, 0)
        self.loader.setStyleSheet("""
            QProgressBar {
                background:#E5E7EB;
                border-radius:4px;
                border:1px solid #D1D5DB;
            }
            QProgressBar::chunk {
                border-radius:4px;
                background: #16A34A;
            }
        """)
        right_box.addWidget(self.loader)

        helper = QLabel(
            "Prototype only • Not a medical device. Use results for early triage, "
            "not for diagnosis."
        )
        helper.setWordWrap(True)
        helper.setStyleSheet(
            "color:#6B7280; font-size:11px; background: transparent;"
        )
        right_box.addSpacing(4)
        right_box.addWidget(helper)
        right_box.addStretch()

        layout.addLayout(left_box, stretch=3)
        layout.addLayout(right_box, stretch=2)

        return card

    def build_results_panel(self) -> QWidget:
        """
        Right side: small card at the top, mint background below.
        """
        panel = QWidget()
        v = QVBoxLayout(panel)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        card = QFrame()
        card.setObjectName("ResultsContainer")
        card.setMaximumWidth(430)
        card.setMinimumHeight(220)
        card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        card.setStyleSheet("""
            QFrame#ResultsContainer {
                background:#FFFFFF;
                border-radius:24px;
                border:1px solid rgba(15, 118, 110, 0.10);
            }
        """)

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(15, 118, 110, 35))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 16, 20, 18)
        layout.setSpacing(8)

        title = QLabel("Screening results")
        title.setStyleSheet(
            "color:#065F46; font-size:16px; font-weight:600; background: transparent;"
        )

        subtitle = QLabel(
            "Likelihood estimates based on the current photo. "
            "Values are approximate and not a diagnosis."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet(
            "color:#4B5563; font-size:11px; background: transparent;"
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.results_list = QVBoxLayout()
        self.results_list.setSpacing(10)

        placeholder = QLabel("No analysis yet. Upload a face image and click “Run screening”.")
        placeholder.setStyleSheet(
            "color:#9CA3AF; font-size:12px; background: transparent;"
        )
        self.results_list.addWidget(placeholder)

        layout.addSpacing(6)
        layout.addLayout(self.results_list)

        v.addWidget(card, alignment=Qt.AlignTop)
        v.addStretch()

        return panel

    def build_features_row(self) -> QWidget:
        wrap = QWidget()
        layout = QHBoxLayout(wrap)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        features = [
            ("🩺 Face cues",
             "Looks at pallor, dark circles and lip colour — visual signs "
             "often associated with common deficiencies."),
            ("🤖 Lightweight AI",
             "A small model turns those facial patterns into likelihood scores "
             "for each deficiency."),
            ("🏫 Designed for field use",
             "Runs on a basic laptop or phone for school and community screening "
             "before lab tests.")
        ]

        for title, text in features:
            card = QFrame()
            card.setObjectName("FeatureCard")
            card.setMinimumHeight(120)
            card.setStyleSheet("""
                QFrame#FeatureCard {
                    background:#FFFFFF;
                    border-radius:18px;
                    border:1px solid rgba(15, 118, 110, 0.10);
                }
            """)
            c_layout = QVBoxLayout(card)
            c_layout.setContentsMargins(18, 16, 18, 18)
            c_layout.setSpacing(6)

            t_lbl = QLabel(title)
            t_lbl.setStyleSheet(
                "color:#065F46; font-size:14px; font-weight:600; background: transparent;"
            )

            d_lbl = QLabel(text)
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet(
                "color:#374151; font-size:12px; background: transparent;"
            )

            c_layout.addWidget(t_lbl)
            c_layout.addWidget(d_lbl)

            layout.addWidget(card)

        return wrap

    # ---------- LOGIC ----------

    def open_pdf(self):
        if os.path.exists(PROJECT_PDF_PATH):
            QDesktopServices.openUrl(QUrl.fromLocalFile(PROJECT_PDF_PATH))
        else:
            QMessageBox.information(self, "Missing file", "Project PDF not found.")

    def capture_from_camera(self):
        dialog = CameraDialog(self)
        if dialog.exec() == QDialog.Accepted and dialog.captured_frame is not None:
            img = dialog.captured_frame
            self.loaded_img = img
            self.preview.setPixmap(cv_to_pixmap(img))
            self.preview.setText("")
            self.btn_analyze.setEnabled(True)
            self.btn_remove.setVisible(True)
            self.clear_results(keep_placeholder=False)

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select image", "", "Images (*.png *.jpg *.jpeg)"
        )
        if not path:
            return

        img = cv2.imread(path)
        if img is None:
            QMessageBox.warning(self, "Error", "Could not open the selected image.")
            return

        self.loaded_img = img
        self.preview.setPixmap(cv_to_pixmap(img))
        self.preview.setText("")
        self.btn_analyze.setEnabled(True)
        self.btn_remove.setVisible(True)
        self.clear_results(keep_placeholder=False)

    def remove_image(self):
        self.loaded_img = None
        self.preview.setPixmap(QPixmap())
        self.preview.setText("No Image\nPreview")
        self.btn_analyze.setEnabled(False)
        self.btn_remove.setVisible(False)
        self.clear_results(keep_placeholder=True)

    def analyze(self):
        if self.loaded_img is None:
            return

        self.loader.setVisible(True)
        self.btn_analyze.setEnabled(False)
        QTimer.singleShot(900, self.finish_analysis)

    def finish_analysis(self):
        self.loader.setVisible(False)
        self.btn_analyze.setEnabled(True)

        img = self.loaded_img.copy()
        h, w = img.shape[:2]
        cx, cy = w // 2, h // 2
        crop = img[max(0, cy - 80):cy + 80, max(0, cx - 80):cx + 80]

        if crop.size == 0:
            crop = cv2.resize(img, (220, 220))
        else:
            crop = cv2.resize(crop, (220, 220))

        lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB)
        hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)

        l_mean = np.mean(lab[:, :, 0])
        sat_mean = np.mean(hsv[:, :, 1])
        red_mean = np.mean(crop[:, :, 2])

        scores = {
            "Iron deficiency": max(0, (120 - l_mean) / 60),
            "Vitamin B / D": max(0, (60 - sat_mean) / 60),
            "Vitamin A / C": max(0, (110 - red_mean) / 80),
        }

        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        self.clear_results(keep_placeholder=False)
        for name, val in sorted_scores:
            pct = int(val * 100)
            level = "Low"
            if pct > 65:
                level = "High"
            elif pct > 35:
                level = "Moderate"

            desc = (
                f"Likelihood: {level} ({pct}%). "
                f"This is a rough camera-based estimate only."
            )
            self.results_list.addWidget(ResultCard(name, desc))

    def clear_results(self, keep_placeholder: bool):
        while self.results_list.count():
            item = self.results_list.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        if keep_placeholder:
            placeholder = QLabel("No analysis yet. Upload a face image and click “Run screening”.")
            placeholder.setStyleSheet(
                "color:#9CA3AF; font-size:12px; background: transparent;"
            )
            self.results_list.addWidget(placeholder)


def main():
    app = QApplication(sys.argv)
    app.setAttribute(Qt.AA_UseHighDpiPixmaps)
    window = NutriScan()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

