from sc_telemetry import sample_frame
from sc_telemetry.models import ActionResult, TelemetryFrame, TriggerGameActionStatus


def test_from_dict_roundtrip():
    frame = sample_frame(4)
    back = TelemetryFrame.from_dict(frame.to_dict())
    assert back.to_dict() == frame.to_dict()


def test_action_result_ok():
    assert ActionResult(status=TriggerGameActionStatus.OK).ok
    assert not ActionResult(status=TriggerGameActionStatus.FAILED).ok
