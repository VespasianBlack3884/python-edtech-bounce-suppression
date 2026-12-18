from deadline_delivery import CourseDeadline, DeliveryDecision, DeliveryService


class FakeClient:
    def __init__(self) -> None:
        self.sent = False

    def suppression_check(self, email: str) -> bool:
        return False

    def send(self, to: str, subject: str, html: str) -> str:
        self.sent = True
        return "message-1"


def test_hard_bounce_skips_deadline_without_sending() -> None:
    client = FakeClient()
    service = DeliveryService(client, {"learner@example.com"})
    deadline = CourseDeadline("Algebra I", "Linear equations", "2026-11-02", "learner@example.com")

    result = service.deliver_deadline(deadline)

    assert result.decision is DeliveryDecision.SKIPPED
    assert client.sent is False
