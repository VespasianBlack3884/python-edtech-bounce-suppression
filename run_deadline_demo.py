import os

from deadline_delivery import CourseDeadline, service_from_environment


deadline = CourseDeadline(
    course_name="Algebra I",
    lesson_title="Linear equations",
    due_date="2026-11-02",
    learner_email=os.environ.get("LEARNER_EMAIL", "learner@example.com"),
)
result = service_from_environment().deliver_deadline(deadline)
print(result.decision.value, result.learner_email)
