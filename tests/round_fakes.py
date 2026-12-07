"""A RoundStage that only records what the round asked of it, in order."""


class RecordingStage:
    def __init__(self):
        self.calls = []

    def prepare_round(self):
        self.calls.append("prepare")

    def start_combat(self):
        self.calls.append("start")

    def stop_combat(self):
        self.calls.append("stop")
