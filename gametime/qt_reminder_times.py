"""Editable clock times shared by the reminder editors."""
from PySide6.QtCore import Qt, QTime, Signal
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
from .qt_widgets import NoWheelTimeEdit, button, label


class ReminderTimes(QWidget):
    changed = Signal()

    def __init__(self, translate):
        super().__init__()
        self.t = translate
        self.rows = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.fields = QVBoxLayout()
        layout.addLayout(self.fields)
        self.add = button(self.t('Add time'), self.add_time, 'quiet')
        layout.addWidget(self.add, 0, Qt.AlignLeft)
        self.set_times([720])

    def times(self):
        return [edit.time().hour() * 60 + edit.time().minute() for _, edit, _ in self.rows]

    def set_times(self, values):
        while self.rows:
            row, _, _ = self.rows.pop()
            self.fields.removeWidget(row)
            row.hide()
            row.setParent(None)
            row.deleteLater()
        for minute in values:
            self.append(minute)
        self.update_buttons()

    def append(self, minute):
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        edit = NoWheelTimeEdit()
        edit.setAccessibleName(self.t('Time'))
        edit.setDisplayFormat('HH:mm')
        edit.setTime(QTime(minute // 60, minute % 60))
        edit.timeChanged.connect(lambda _: self.changed.emit())
        remove = button(self.t('Remove'), lambda: self.remove_time(row), 'quiet')
        remove.setAccessibleName(self.t('Remove time'))
        layout.addWidget(label(self.t('Time')))
        layout.addWidget(edit)
        layout.addWidget(remove)
        layout.addStretch()
        self.fields.addWidget(row)
        self.rows.append((row, edit, remove))
        return edit

    def add_time(self):
        times = self.times()
        used = set(times)
        minute = (times[-1] + 10) % 1440
        while minute in used:
            minute = (minute + 1) % 1440
        edit = self.append(minute)
        self.update_buttons()
        edit.setFocus()
        self.changed.emit()

    def remove_time(self, row):
        if len(self.rows) < 2:
            return
        self.rows = [entry for entry in self.rows if entry[0] is not row]
        self.fields.removeWidget(row)
        row.hide()
        row.setParent(None)
        row.deleteLater()
        self.update_buttons()
        self.changed.emit()

    def update_buttons(self):
        for _, _, remove in self.rows:
            remove.setVisible(len(self.rows) > 1)
        self.add.setEnabled(len(self.rows) < 100)
