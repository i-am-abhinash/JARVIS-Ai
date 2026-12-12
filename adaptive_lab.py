"""Isolated adaptive desktop lab. Does not start legacy desktop services."""
import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPlainTextEdit, QPushButton, QInputDialog, QMessageBox)
from jarvis.core.adaptive_runtime import AdaptiveRuntime
from jarvis.core.adaptive_behaviour import OPTIONS, SITUATIONS
from jarvis.core.experimental_model import ExperimentalCodingModel
from jarvis.core.model_contract import ModelProfile


class AskWorker(QThread):
    completed = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self,runtime,text):
        super().__init__()
        self.runtime=runtime
        self.text=text

    def run(self):
        try:
            self.completed.emit(self.runtime.ask(self.text))
        except Exception as exc:
            self.failed.emit(type(exc).__name__)


class AdaptiveLab(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.last_turn=None
        self.worker=None
        self.shown_suggestions=set()
        self.setWindowTitle('JARVIS — isolated adaptive development lab')
        self.resize(720,600)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel('Development only — no autonomous desktop actions'))
        self.input=QPlainTextEdit()
        self.input.setPlaceholderText('Enter request. Coding test backend requires structured JSON.')
        self.input.setMaximumHeight(110)
        layout.addWidget(self.input)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(1000)
        layout.addWidget(self.output)
        self.buttons=[]
        for group in (
            (('Ask',self.ask),('Clear session',self.clear_session),('Report',self.report)),
            (('Remember',self.remember),('Recall',self.recall),('Forget',self.forget)),
            (('Accept reply',lambda:self.feedback(True)),('Reject reply',lambda:self.feedback(False)),('Text statistics',self.stats)),
            (('System health',self.health),('Create backup',self.backup),('Unresolved actions',self.unresolved)),
            (('Behaviour settings',self.behaviour_settings),('Behaviour profile',self.behaviour_profile),('Correct style',self.correct_style),('Situation',self.situation))
        ):
            row=QHBoxLayout()
            for label,fn in group:
                button=QPushButton(label)
                button.clicked.connect(fn)
                row.addWidget(button)
                self.buttons.append(button)
            layout.addLayout(row)
        self.show_output('Ready. Model: '+(runtime.slot.profile.version if runtime.slot.profile else 'not installed'))
        self.safe(self.show_suggestions)

    def show_output(self,text):
        self.output.appendPlainText(text)

    def safe(self,fn):
        try:
            return fn()
        except Exception as exc:
            self.show_output('Operation failed: '+type(exc).__name__)

    def ask(self):
        if self.worker is not None:
            return
        text=self.input.toPlainText()
        if not text.strip():
            return
        self.last_turn=None
        for button in self.buttons:
            button.setEnabled(False)
        self.worker=AskWorker(self.runtime,text)
        self.worker.completed.connect(self.on_turn)
        self.worker.failed.connect(lambda error:self.show_output('Request failed: '+error))
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    def on_turn(self,turn):
        self.last_turn=turn if turn.status=='answered' else None
        self.show_output(turn.status+': '+turn.text)
        self.safe(self.show_suggestions)

    def on_finished(self):
        self.worker.deleteLater()
        self.worker=None
        for button in self.buttons:
            button.setEnabled(True)

    def closeEvent(self,event):
        if self.worker is not None:
            event.ignore()
            return
        super().closeEvent(event)

    def clear_session(self):
        self.runtime.clear_session()
        self.shown_suggestions.clear()
        self.last_turn=None
        self.input.clear()
        self.output.clear()
        self.show_output('Session cleared; stored memory remains.')

    def remember(self):
        key,ok=QInputDialog.getText(self,'Remember','Memory key')
        if not ok:
            return
        value,ok=QInputDialog.getMultiLineText(self,'Remember','Value to store locally')
        if ok and QMessageBox.question(self,'Confirm storage','Save this value to the local test database?')==QMessageBox.StandardButton.Yes:
            self.safe(lambda:self.runtime.remember(key,value,consent=True))

    def recall(self):
        self.safe(lambda:self.show_output(json.dumps([asdict(m) for m in self.runtime.recall(self.input.toPlainText())],ensure_ascii=False)))

    def forget(self):
        key,ok=QInputDialog.getText(self,'Forget','Exact memory key')
        if ok and QMessageBox.question(self,'Confirm deletion','Remove this memory?')==QMessageBox.StandardButton.Yes:
            self.safe(lambda:self.show_output('Removed: '+str(self.runtime.forget(key))))

    def feedback(self,accepted):
        if self.last_turn is not None:
            self.safe(lambda:self.runtime.feedback(self.last_turn.id,accepted=accepted))

    def report(self):
        self.safe(lambda:self.show_output(json.dumps(asdict(self.runtime.report()),indent=2)))

    def health(self):
        self.safe(lambda:self.show_output(json.dumps(asdict(self.runtime.health()),indent=2)))

    def backup(self):
        if QMessageBox.question(self,'Create local backup','Copy the test database, including remembered values, into the local backup folder?')==QMessageBox.StandardButton.Yes:
            self.safe(lambda:self.show_output('Backup created: '+str(self.runtime.backup())))

    def unresolved(self):
        def inspect():
            tokens=self.runtime.unresolved_executions()
            if not tokens:
                self.show_output('No unresolved execution records.')
                return
            token,ok=QInputDialog.getItem(self,'Interrupted actions','Select a record to acknowledge after inspecting possible side effects.',list(tokens),0,False)
            if ok and QMessageBox.question(self,'Acknowledge interruption','Confirm you inspected the possible effects. This does not retry or undo the action.')==QMessageBox.StandardButton.Yes:
                self.runtime.acknowledge_execution(token,confirmed=True)
                self.show_output('Interruption acknowledged. No action replayed.')
        self.safe(inspect)

    def behaviour_settings(self):
        if self.runtime.behaviour.enabled:
            if QMessageBox.question(self,'Disable learning','Disable behaviour learning and delete its current profile, activity records and session history? Existing backups and ordinary memory are unchanged.')==QMessageBox.StandardButton.Yes:
                self.safe(lambda:self.runtime.configure_behaviour(False))
                self.shown_suggestions.clear()
                self.show_output('Behaviour learning disabled.')
        elif QMessageBox.question(self,'Enable behaviour learning','Store limited activity categories, local hour and explicit communication preferences for up to 30 days; keep up to six exchanges in RAM. No background monitoring. Compatible models receive this context. Enable?')==QMessageBox.StandardButton.Yes:
            self.safe(lambda:self.runtime.configure_behaviour(True,consent=True))
            self.show_output('Behaviour learning enabled.')

    def behaviour_profile(self):
        def show():
            profile=self.runtime.behaviour_profile()
            if profile is None:
                self.show_output('Behaviour learning is disabled.')
            else:
                data=asdict(profile)
                data.pop('history')
                self.show_output(json.dumps(data,indent=2,ensure_ascii=False))
        self.safe(show)

    def correct_style(self):
        if self.last_turn is None:
            self.show_output('An answered turn is required for style correction.')
            return
        if not self.runtime.behaviour.enabled:
            self.show_output('Enable behaviour learning first.')
            return
        name,ok=QInputDialog.getItem(self,'Style feedback','Preference dimension',list(OPTIONS),0,False)
        if not ok:
            return
        value,ok=QInputDialog.getItem(self,'Style feedback','Preferred style',list(OPTIONS[name]),0,False)
        if ok:
            def record():
                self.runtime.correct_style(self.last_turn.id,name,value,confirmed=True)
                self.show_output('Style-specific feedback recorded.')
            self.safe(record)

    def situation(self):
        value,ok=QInputDialog.getItem(self,'Situation','Current situation (session only)',list(SITUATIONS),0,False)
        if ok:
            self.safe(lambda:self.runtime.set_situation(value))

    def show_suggestions(self):
        profile=self.runtime.behaviour_profile()
        if profile is not None:
            for suggestion in profile.suggestions:
                if suggestion.activity not in self.shown_suggestions:
                    self.shown_suggestions.add(suggestion.activity)
                    self.show_output('Optional suggestion: '+suggestion.activity+' — '+suggestion.reason)

    def stats(self):
        text=self.input.toPlainText()
        def run():
            review=self.runtime.prepare_task('text_stats',(('text',text),))
            details=json.dumps([asdict(a) for a in review.actions],ensure_ascii=False)
            approved=QMessageBox.question(self,'Review text statistics',details)==QMessageBox.StandardButton.Yes
            result=self.runtime.execute(review,approved=approved)
            self.show_output(json.dumps(asdict(result),ensure_ascii=False))
        self.safe(run)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data-dir',default='data/adaptive_lab')
    p.add_argument('--model-entrypoint')
    p.add_argument('--model-python',default=sys.executable)
    p.add_argument('--model-version',default='experimental-local')
    args=p.parse_args()
    runtime=AdaptiveRuntime(Path(args.data_dir),test_only=True)
    if args.model_entrypoint:
        backend=ExperimentalCodingModel(args.model_python,args.model_entrypoint,args.model_version)
        runtime.install_test_model(ModelProfile(args.model_version,frozenset({'structured_coding'})),backend)
    app=QApplication([sys.argv[0]])
    window=AdaptiveLab(runtime)
    window.show()
    return app.exec()


if __name__=='__main__':
    raise SystemExit(main())
