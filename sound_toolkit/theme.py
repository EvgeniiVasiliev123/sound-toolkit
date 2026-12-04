"""Светлая тема приложения."""
from PyQt5 import QtGui
from PyQt5.QtCore import Qt

ACCENT = "#2563eb"

STYLESHEET = """
* { font-family: "Segoe UI", "Noto Sans", "DejaVu Sans", Arial; font-size: 10pt; color: #1e293b; }
QMainWindow, QDialog { background: #f1f5f9; }
#panel { background: #f1f5f9; }
QScrollArea { background: transparent; border: none; }
QMenuBar { background: white; border-bottom: 1px solid #e2e8f0; }
QMenuBar::item:selected { background: #e2e8f0; }
QMenu { background: white; border: 1px solid #cbd5e1; padding: 4px; }
QMenu::item { padding: 6px 22px; border-radius: 4px; }
QMenu::item:selected { background: #dbeafe; color: #1e293b; }
QStatusBar { background: white; border-top: 1px solid #e2e8f0; }
QGroupBox { background: white; border: 1px solid #e2e8f0; border-radius: 10px;
            margin-top: 16px; padding: 14px 10px 10px 10px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 14px; padding: 0 6px; color: #334155; }
QLabel#hint { color: #64748b; }
QLabel#warn { color: #b91c1c; font-weight: 600; }
QLabel#ok { color: #15803d; }
QLabel#estimate { color: #334155; background: #eff6ff; border: 1px solid #bfdbfe;
                  border-radius: 6px; padding: 6px 8px; }
QPushButton { background: white; border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px 12px; }
QPushButton:hover { background: #f8fafc; border-color: #94a3b8; }
QPushButton:pressed { background: #e2e8f0; }
QPushButton:disabled { color: #94a3b8; background: #f1f5f9; border-color: #e2e8f0; }
QPushButton:checked { background: #dbeafe; border-color: #60a5fa; }
QPushButton#primary { background: #2563eb; color: white; border: none; font-weight: 600; padding: 10px 18px; }
QPushButton#primary:hover { background: #1d4ed8; }
QPushButton#primary:disabled { background: #bfdbfe; color: white; }
QPushButton#danger { background: #dc2626; color: white; border: none; font-weight: 600; padding: 10px 18px; }
QPushButton#danger:hover { background: #b91c1c; }
QPushButton#danger:disabled { background: #fecaca; color: white; }
QLineEdit { background: white; border: 1px solid #cbd5e1; border-radius: 6px; padding: 4px 6px; min-height: 22px; }
QLineEdit:focus { border: 1px solid #2563eb; }
QLineEdit:read-only { background: #f8fafc; color: #475569; }
QComboBox QAbstractItemView { background: white; border: 1px solid #cbd5e1;
                              selection-background-color: #dbeafe; selection-color: #1e293b; }
QProgressBar { border: 1px solid #cbd5e1; border-radius: 7px; background: #e2e8f0;
               text-align: center; min-height: 18px; }
QProgressBar::chunk { background: #2563eb; border-radius: 6px; }
QTabWidget::pane { border: none; }
QTabBar::tab { padding: 9px 22px; min-width: 210px; margin-right: 4px; background: transparent; color: #64748b;
               font-weight: 600; border-bottom: 3px solid transparent; }
QTabBar::tab:selected { color: #2563eb; border-bottom: 3px solid #2563eb; }
QTabBar::tab:hover:!selected { color: #334155; }
QListWidget { background: white; border: 1px solid #cbd5e1; border-radius: 6px; padding: 2px; }
QListWidget::item { padding: 4px; border-radius: 4px; }
QListWidget::item:selected { background: #dbeafe; color: #1e293b; }
QCheckBox { spacing: 8px; }
QToolTip { background: #1e293b; color: white; border: none; padding: 6px 8px; }
QToolBar { background: transparent; border: none; spacing: 4px; }
QToolButton { border: 1px solid transparent; border-radius: 6px; padding: 4px; }
QToolButton:hover { background: #e2e8f0; }
QToolButton:checked { background: #dbeafe; border-color: #60a5fa; }
QSplitter::handle { background: transparent; }
"""


def light_palette() -> QtGui.QPalette:
    pal = QtGui.QPalette()
    c = QtGui.QColor
    pal.setColor(QtGui.QPalette.Window, c("#f1f5f9"))
    pal.setColor(QtGui.QPalette.WindowText, c("#1e293b"))
    pal.setColor(QtGui.QPalette.Base, c("white"))
    pal.setColor(QtGui.QPalette.AlternateBase, c("#f8fafc"))
    pal.setColor(QtGui.QPalette.Text, c("#1e293b"))
    pal.setColor(QtGui.QPalette.Button, c("white"))
    pal.setColor(QtGui.QPalette.ButtonText, c("#1e293b"))
    pal.setColor(QtGui.QPalette.Highlight, c(ACCENT))
    pal.setColor(QtGui.QPalette.HighlightedText, c("white"))
    pal.setColor(QtGui.QPalette.ToolTipBase, c("#1e293b"))
    pal.setColor(QtGui.QPalette.ToolTipText, c("white"))
    pal.setColor(QtGui.QPalette.Disabled, QtGui.QPalette.Text, c("#94a3b8"))
    pal.setColor(QtGui.QPalette.Disabled, QtGui.QPalette.ButtonText, c("#94a3b8"))
    return pal
