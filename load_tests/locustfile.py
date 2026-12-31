"""Locust load test for SkillBridge AI API (run headless for benchmark reports)."""

from locust import HttpUser, between, task


class SkillBridgeLearner(HttpUser):
    wait_time = between(0.1, 0.4)

    @task(3)
    def health(self) -> None:
        self.client.get("/api/v1/health")

    @task(4)
    def skills_and_lessons(self) -> None:
        self.client.get("/api/v1/lessons/skills")
        self.client.get("/api/v1/lessons?page_size=15")

    @task(2)
    def jobs_board(self) -> None:
        self.client.get("/api/v1/jobs?page_size=10")

    @task(1)
    def scam_check(self) -> None:
        self.client.post(
            "/api/v1/tutor/scam-check",
            json={"message": "Enter UPI PIN urgently to receive cashback bit.ly/test"},
        )
